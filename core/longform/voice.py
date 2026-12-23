"""Use approved DOC voice. Render in bounded chunks, without stretching audio."""

import re
import sys
import json
from pathlib import Path
from settings import pacing
import numpy as np
import soundfile as sf


def stamp(seconds):
    s, ms = divmod(round(seconds * 1000), 1000)
    return f"{s//3600:02}:{s//60%60:02}:{s%60:02},{ms:03}"


def split_script(script):
    sections = []
    for line in script.read_text().splitlines():
        if not line.strip():
            continue
        m = re.match(r"^\[(\w+)\]\s+", line)
        tag = m[1] if m else "normal"
        text = line[m.end() :] if m else line
        if tag not in pacing:
            raise ValueError("Unknown pacing tag " + tag)
        for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
            words = sentence.split()
            for i in range(0, len(words), 42):
                sections.append((tag, " ".join(words[i : i + 42])))
    if not sections:
        raise ValueError("Empty narration")
    return sections


def render(script, dest):
    from dna import require

    require(dest)
    import review
    key = review.require(dest,script)
    import doc_voice as doc
    record = doc.require()
    speaker = doc.CFG['voice']
    synth = doc.synthesizer()
    (dest/"voice-digest").unlink(missing_ok=True)
    sections = split_script(script)
    sr = doc.CFG['sampleRate']
    word_times = []
    timeline = []
    cues = []
    t = 0
    with sf.SoundFile(str(dest / "narration-dry.wav"), "w", sr, 1, subtype="PCM_16") as wav:
        for tag, text in sections:
            a, r = synth(text,tag)
            if r != sr or len(a) == 0 or np.max(np.abs(a)) < 0.001:
                raise ValueError("Invalid voice output")
            wav.write(a)
            end = t + len(a) / sr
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
    doc.master(dest/'narration-dry.wav',dest/'narration.wav')
    result = dict(
        docVoice=record, scriptSHA=key, wavSHA=doc.digest(dest/'narration.wav'),
        speeds={tag:doc.speed(tag) for tag,_ in sections},
        voice=speaker,
        seconds=t,
        wpm=60 * sum(len(x.split()) for _, x in sections) / t,
        captionTiming="estimated within spoken segments",
    )
    (dest / "voice-profile.json").write_text(json.dumps(result, indent=2))
    if not doc.CFG["range"][0] <= result["wpm"] <= doc.CFG["range"][1]:
        raise ValueError("DOC timing outside range. Review script without changing voice.")
    (dest/"voice-digest").write_text(key)
    print(json.dumps(result))


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
