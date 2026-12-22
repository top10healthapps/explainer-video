"""Calibrate per machine and voice. Render in bounded chunks, without stretching audio."""

import os
import re
import sys
import json
from pathlib import Path
from settings import ROOT, voice, pacing
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
import onnxruntime as rt


def stamp(seconds):
    s, ms = divmod(round(seconds * 1000), 1000)
    return f"{s//3600:02}:{s//60%60:02}:{s%60:02},{ms:03}"


def render(script, dest):
    from dna import require

    require(dest)
    import review
    key = review.require(dest,script)
    (dest/"voice-digest").unlink(missing_ok=True)
    dest.mkdir(parents=True, exist_ok=True)
    options = rt.SessionOptions()
    options.intra_op_num_threads = 3
    options.enable_cpu_mem_arena = False
    session = rt.InferenceSession(
        os.getenv("KOKORO_MODEL", str(ROOT / ".venv/model.onnx")),
        options,
        providers=["CPUExecutionProvider"],
    )
    model = Kokoro.from_session(
        session, os.getenv("KOKORO_VOICES", str(ROOT / ".venv/voices.bin"))
    )
    speaker = os.getenv("KOKORO_VOICE", voice["voice"])

    def synth(text, speed):
        return model.create(text, voice=speaker, lang=voice["lang"], speed=float(speed))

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
    sample = []
    for _, text in sections:
        sample.append(text)
        if sum(len(chunk.split()) for chunk in sample) >= voice["calibrationWords"]:
            break
    if not sample:
        raise ValueError("Empty narration")
    speed = 1
    measurements = []
    for trial in range(3):
        elapsed = 0
        for chunk in sample:
            audio, sr = synth(chunk, speed)
            elapsed += len(audio) / sr
        wpm = sum(len(chunk.split()) for chunk in sample) * 60 / elapsed
        measurements.append(dict(wpm=wpm, speed=speed))
        if voice["range"][0] <= wpm <= voice["range"][1] or trial == 2:
            break
        speed = min(1.5, max(0.65, speed * voice["targetWpm"] / wpm))
    word_times = []
    timeline = []
    cues = []
    t = 0
    with sf.SoundFile(str(dest / "narration.wav"), "w", sr, 1, subtype="PCM_16") as wav:
        for tag, text in sections:
            rate = voice["targetWpm"] if tag == "normal" else sum(pacing[tag]) / 2
            a, r = synth(text, speed * rate / voice["targetWpm"])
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
    result = dict(
        voice=speaker,
        calibration=measurements,
        seconds=t,
        wpm=60 * sum(len(x.split()) for _, x in sections) / t,
        captionTiming="estimated within spoken segments",
    )
    (dest / "voice-profile.json").write_text(json.dumps(result, indent=2))
    (dest/"voice-digest").write_text(key)
    print(json.dumps(result))


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
