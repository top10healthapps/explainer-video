"""Use approved DOC voice. Render in bounded chunks, without stretching audio."""

import prosody
import sys
import json
from pathlib import Path
import numpy as np
import soundfile as sf


def stamp(seconds):
    s, ms = divmod(round(seconds * 1000), 1000)
    return f"{s//3600:02}:{s//60%60:02}:{s%60:02},{ms:03}"


def generate(script, dest, audition=False):
    import doc_voice as doc
    synth = doc.synthesizer()
    rows = []
    sr = doc.CFG['sampleRate']
    dry = dest/('dry.wav' if audition else 'narration-dry.wav')
    with sf.SoundFile(dry, "w", sr, 1, subtype="PCM_16") as wav:
        for row in prosody.parse(script):
            a, r = synth(row['text'], row['pace'])
            if r != sr or len(a) == 0 or np.max(np.abs(a)) < 0.001:
                raise ValueError("Invalid voice output")
            # Reserve room for the pauses prosody.apply inserts (about 60% of the targets is new silence), so a faster base speed still fits in 60 s.
            if audition and wav.tell()+len(a)+sum(r['pause'] for r in rows)*sr*6//10000>60*sr:
                break
            wav.write(a)
            row['endFrame']=wav.tell()
            rows.append(row)
        if audition:
            wav.write(np.zeros(60*sr-wav.tell(),dtype='float32'))
    if not rows:
        raise ValueError('No narration')
    edits=prosody.plan(rows,dry)
    pre=dest/'before-pauses.wav'
    doc.master(dry,pre)
    target=dest/('reference.wav' if audition else 'narration.wav')
    size=prosody.apply(pre,target,edits,rows,60*sr if audition else None)
    (dest/'pauses.json').write_text(json.dumps(edits))
    pre.unlink()
    return rows


def render(script, dest):
    from dna import require

    require(dest)
    import review
    key = review.require(dest,script)
    import doc_voice as doc
    record = doc.require()
    speaker = doc.CFG['voice']
    (dest/"voice-digest").unlink(missing_ok=True)
    sections = generate(script,dest)
    sr = doc.CFG['sampleRate']
    word_times = []
    timeline = []
    cues = []
    t = 0
    for row in sections:
        tag,text,end = row['pace'],row['text'],row['endFrame']/sr
        timeline.append(dict(start=t, end=end, text=text, pace=tag))
        words = text.split()
        for j, word in enumerate(words):
            word_times.append(
                dict(
                    word=word,
                    start=t + (end - t) * j / len(words),
                    end=t + (end - t) * (j + 1) / len(words),
                )
            )
        count = (len(words) + 8) // 9
        for i in range(count):
            snippet = " ".join(
                words[i * len(words) // count : (i + 1) * len(words) // count]
            )
            cues.append(
                f"{len(cues)+1}\n{stamp(t+(end-t)*i/count)} --> {stamp(t+(end-t)*(i+1)/count)}\n{snippet}\n"
            )
        t = end
    (dest / "captions.srt").write_text("\n".join(cues) + "\n")
    (dest / "word-timings.json").write_text(
        json.dumps(dict(estimated=True, words=word_times))
    )
    (dest / "timeline.json").write_text(json.dumps(timeline, indent=2))
    result = dict(
        docVoice=record, scriptSHA=key, wavSHA=doc.digest(dest/'narration.wav'),
        speeds={tag:doc.speed(tag) for tag in {r['pace'] for r in sections}},
        voice=speaker,
        seconds=t,
        wpm=60 * sum(len(row['text'].split()) for row in sections) / t,
        captionTiming="estimated within spoken segments",
    )
    (dest / "voice-profile.json").write_text(json.dumps(result, indent=2))
    if not doc.CFG["range"][0] <= result["wpm"] <= doc.CFG["range"][1]:
        raise ValueError("DOC timing outside range. Review script without changing voice.")
    (dest/"voice-digest").write_text(key)
    print(json.dumps(result))


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
