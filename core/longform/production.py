"""Plan against measured narration, collect candidates and assemble reviewed shots."""

import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave
from settings import ROOT, production, voice, pacing, footage, routes, read

sys.path.insert(0, str(ROOT / "core/footage"))
import evidence
import native
import visual
import dna
from library import Library, rights, write, probe, DEFAULT


def route(text):
    for kind, pattern, seconds, _ in routes:
        if re.search(r"\b(?:" + pattern + r")\b", text, re.I):
            return kind, seconds
    return "footage", 6


def query(text):
    stop = set(
        "the how that then more there from have were after their before only what with they which these into would over through than because this about when those".split()
    )
    terms = re.findall(r"[a-zA-Z]{4,}", text)
    return " ".join(dict.fromkeys(w.lower() for w in terms if w.lower() not in stop))[
        :100
    ].split()[:4]


def plan(timeline):
    shots = []
    for seg in timeline:
        kind, sec = route(seg["text"])
        kind = evidence.choose(seg, kind)
        if seg.get("geoPoints") and not seg.get("preferred_media"):
            kind = "map" if len(seg["geoPoints"]) == 1 else "route"
        if not seg.get("preferred_media") and not seg.get("map_required") and kind in ("footage","satellite","diagram"):
            if visual.model(seg["text"]) and not re.search(r"\b(worker|driver|passenger|customer|resident)s?\b",seg["text"],re.I):
                kind="simulation"
        sec = next((r[2] for r in routes if r[0] == kind), sec)
        duration = seg["end"] - seg["start"]
        if duration <= 0:
            raise ValueError("Invalid timeline")
        count = 1 if seg.get("geoPoints") or seg.get("routePoints") else max(1, round(duration / sec))
        for i in range(count):
            a = seg["start"] + duration * i / count
            b = seg["start"] + duration * (i + 1) / count
            shots.append(
                dict(
                    id=len(shots) + 1,
                    start=a,
                    end=b,
                    text=seg["text"],
                    kind=kind,
                    **{
                        k: seg.get(k, "")
                        for k in evidence.FIELDS
                        if k != "preferred_media"
                    },
                    preferred_media=kind,
                    map_required=kind in evidence.MAP,
                    query=seg.get("query") or " ".join(query(seg["text"])),
                    category="Historical" if kind == "archive" else "Others",
                    claims=list(seg.get("claims", [])),
                    file="",
                    approved=False,
                )
            )
            visual.design(shots[-1], seg, len(shots)-1)
    return shots


def collect(path, limit):
    items = read(path)
    if not any(row["kind"] in ("footage", "archive") for row in items):
        return
    lib = Library(os.getenv("FOOTAGE_ROOT", footage.get("root", DEFAULT)))
    seen = set(x["asset"] for x in items if x.get("asset"))
    for row in items:
        if limit <= 0:
            break
        if (
            row["kind"] not in ("footage", "archive")
            or row.get("file")
            or row.get("asset")
            or (
                row.get("status") == "needs-search"
                and row.get("attempts") == evidence.searches(row)
            )
            or not evidence.searches(row)
        ):
            continue
        limit -= 1
        row["attempts"] = []
        for term in evidence.searches(row):
            row["attempts"].append(term)
            result = lib.pick(
                term,
                row["category"],
                footage["providers"],
                5,
                True,
                0 if row["kind"] == "archive" else footage["minimumHeight"],
                seen,
                row["end"] - row["start"],
            )
            for x in result:
                if (
                    x["id"] in seen
                    or x["duration"] < row["end"] - row["start"]
                    or x["similar"]
                ):
                    continue
                if x["height"] < footage["minimumHeight"] and row["kind"] != "archive":
                    continue
                row.update(
                    asset=x["id"],
                    preview=str(lib.root / x["preview"]),
                    source=x["source"],
                    offset=0,
                )
                seen.add(x["id"])
                break
            if row.get("asset"):
                break
        row["status"] = "review" if row.get("asset") else "needs-search"
        write(path, items)


def check(project, preview=False):
    errors = []
    try:
        if (project/'doc.json').exists():
            import doc_voice
            doc_voice.verify(project)
        dna.require(project)
    except (OSError, ValueError) as exc:
        errors.append(str(exc))
    rows = read(project / "storyboard.json")
    v = read(project / "voice-profile.json")
    cfg = production["duration"]
    if (
        not preview
        and not cfg["minimumSeconds"] <= v["seconds"] <= cfg["maximumSeconds"]
    ):
        errors.append("Narration outside 27–33 minutes")
    import doc_voice as _dv
    if not preview and not (voice["range"][0] <= v["wpm"] <= voice["range"][1]
                            or _dv.wpm_allowed(project, v)):
        errors.append("Recalibrate narration")
    with wave.open(str(project / "narration.wav")) as audio:
        if abs(audio.getnframes() / audio.getframerate() - v["seconds"]) > 0.05:
            errors.append("Audio changed after timing")
    claims = {x["id"]: x for x in read(project / "claims.json")}
    if not preview and not claims:
        errors.append("Missing evidence")
    for cid, x in claims.items():
        if x.get("verified") is not True or not x.get("source"):
            errors.append(f"Unverified claim {cid}")
    if not preview:
        review = read(project / "review.json")
        weights = {
            "research": 15,
            "structure": 15,
            "writing": 10,
            "retention": 10,
            "evidence": 10,
            "voice": 10,
            "alignment": 10,
            "variety": 8,
            "editing": 5,
            "audio": 4,
            "technical": 3,
        }
        scores = review["scores"]
        if (
            any(not 0 <= scores[k] <= cap for k, cap in weights.items())
            or sum(scores[k] for k in weights) < production["quality"]["minimumScore"]
        ):
            errors.append("Editorial QA below threshold or invalid")
        for key in [
            "rights",
            "captions",
            "factualAccuracy",
            "visualMatch",
            "dualAspect",
            "approvedQuestionAnswered",
            "visualFidelity",
            "repetitionReviewed",
        ]:
            if review.get(key) is not True:
                errors.append("Review " + key)
        if not set(claims).issubset({c for row in rows for c in row["claims"]}):
            errors.append("Unlinked evidence")
    previous = 0
    seen = set()
    for row in rows:
        tag = "Shot " + str(row["id"])
        if abs(previous - row["start"]) > 0.01 or row["end"] <= row["start"]:
            errors.append(tag + " timing")
        previous = row["end"]
        if row.get("approved") is not True or any(
            k not in claims for k in row["claims"]
        ):
            errors.append(tag + " approval or evidence")
        ref = row.get("asset") or row["file"]
        if not ref or (not row.get("asset") and not (project / ref).is_file()):
            errors.append(tag + " missing media")
        if ref in seen and not row.get("reuseReason"):
            errors.append(tag + " repeated media needs a reason")
        seen.add(ref)
    if abs(previous - v["seconds"]) > 0.05:
        errors.append("Incomplete timeline")
    if not (project / "captions.srt").is_file():
        errors.append("Missing subtitles")
    assets = {}
    root = Path(os.getenv("FOOTAGE_ROOT", footage["root"]))
    if any(r.get("asset") for r in rows):
        lib = Library(root)
        try:
            assets = {a["id"]: dict(a, rightsOK=rights(a)) for a in lib.assets()}
        finally:
            lib.db.close()
    if not preview:
        errors.extend(native.direction(rows, production))
    report = evidence.audit(rows, claims, assets, root, preview)
    errors.extend(report.pop("errors"))
    write(
        project / "quality-report.json",
        dict(preview=preview, errors=errors, shots=len(rows), **report),
    )
    return errors


def assemble(project, preview=False, portrait=False):
    errors = check(project, preview)
    if errors:
        raise ValueError(errors[:5])
    dest = project / "outputs"
    dest.mkdir(exist_ok=True)
    final = dest / ("preview.mp4" if preview else "documentary.mp4")
    if final.exists():
        raise FileExistsError(final)
    rows = read(project / "storyboard.json")
    lib = (
        Library(os.getenv("FOOTAGE_ROOT", footage["root"]))
        if any(r.get("asset") for r in rows)
        else None
    )
    fps = production["fps"]
    width, height = (1080, 1920) if portrait else (1920, 1080)

    def ff(*args):
        subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-n", *map(str, args)], check=True
        )

    encoder = (
        ["h264_videotoolbox", "-b:v", "16M"]
        if os.getenv("EXPLAINER_VIDEOTOOLBOX") == "1"
        else ["libx264", "-preset", "veryfast", "-crf", 18]
    )
    with tempfile.TemporaryDirectory(dir=project) as td:
        td = Path(td)
        playlist = []
        project_id = str(project.resolve())
        for i, r in enumerate(rows):
            src = project / r["file"]
            offset = float(r.get("offset", 0))
            dur = r["end"] - r["start"]
            if r.get("asset"):
                src = lib.interval(r["asset"], offset, offset + dur)
            if offset < 0 or probe(src)["duration"] + 0.05 < offset + dur:
                raise ValueError("Short clip " + str(src))
            if r["kind"] in {"simulation", "illustration", "map", "route", "globe"}:
                native.raster(probe(src), width, height, fps)
                if r["kind"] == "simulation": native.cadence(src, offset + max(0, dur / 2 - 1))
            frames = round(r["end"] * fps) - round(r["start"] * fps)
            clip = td / f"s{i}.mp4"
            vf = f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height},setsar=1,tpad=stop_mode=clone:stop_duration=0.1"
            ff(
                "-ss",
                offset,
                "-i",
                src,
                "-vf",
                vf,
                "-frames:v",
                frames,
                "-an",
                "-c:v",
                *encoder,
                "-pix_fmt",
                "yuv420p",
                clip,
            )
            playlist.append("file " + clip.name)
        (td / "list").write_text("\n".join(playlist))
        sound = project / "underscore.wav"
        music = ["-stream_loop", "-1", "-i", sound] if sound.exists() else []
        mix = (
            "[1:a]asplit=2[sc][speech];[3:a]volume=0.13[bed];[bed][sc]sidechaincompress=threshold=0.02:ratio=5:release=450[duck];[speech][duck]amix=inputs=2:duration=first:normalize=0,"
            if music
            else "[1:a]"
        )
        mix += "loudnorm=I=-14:TP=-1.5:LRA=8,aresample=48000[out]"
        tmp = td / "film.mp4"
        ff(
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            td / "list",
            "-i",
            project / "narration.wav",
            "-i",
            project / "captions.srt",
            *music,
            "-filter_complex",
            mix,
            "-map",
            "0:v",
            "-map",
            "[out]",
            "-map",
            "2:s",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-c:s",
            "mov_text",
            "-metadata:s:s:0",
            "language=eng",
            "-movflags",
            "+faststart",
            tmp,
        )
        info = probe(tmp)
        if abs(info["duration"] - rows[-1]["end"]) > 0.15 or (
            info["width"],
            info["height"],
        ) != (width, height):
            raise ValueError("Output duration or frame size failed")
        audit = evidence.decoded(tmp, rows)
        write(project / "frame-audit.json", audit)
        if audit["duplicatePairs"] or audit["blackShots"]:
            raise ValueError(audit)
        if lib:
            for r in rows:
                if r.get("asset"):
                    offset = float(r.get("offset", 0))
                    lib.record_usage(
                        r["asset"], offset, offset + (r["end"] - r["start"]), project_id
                    )
            lib.credits(project_id, dest)
        import shutil

        shutil.copyfile(project / "captions.srt", dest / "captions.srt")
        (dest / "sources.md").write_text(
            "\n".join("- " + x["source"] for x in read(project / "claims.json"))
        )
        (dest / "chapters.txt").write_text(
            "\n".join(
                f"{int(x['start'])//60:02}:{int(x['start'])%60:02} {x['chapter']}"
                for x in rows
                if x.get("chapter")
            )
        )
        write(
            dest / "quality-report.json",
            dict(**read(project / "quality-report.json"), media=info, frames=audit),
        )
        dna.record(project, preview)
        import versions
        versions.record(project,"preview" if preview else "export")
        tmp.rename(final)
    print(final)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["plan", "collect", "visuals", "qa", "assemble"])
    p.add_argument("project", type=Path)
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--preview", action="store_true")
    p.add_argument("--portrait", action="store_true")
    a = p.parse_args()
    folder = a.project
    if a.action in ("plan", "collect", "visuals", "qa", "assemble"):
        dna.require(folder)
        import review
        review.require(folder)
        import doc_voice
        doc_voice.verify(folder)
        if a.action == "plan" and not (folder/"storyboard.json").exists():
            import versions
            versions.record(folder,"voice-verified")
    board = folder / "storyboard.json"
    if a.action != "plan":
        visual.render(folder, a.portrait)
    if a.action == "visuals":
        sys.exit(0)
    if a.action == "plan":
        if board.exists():
            raise FileExistsError("Preserve reviewed storyboard. Use a new project.")
        shots = plan(read(folder / "timeline.json"))
        write(board, shots)
        with (folder / "shot-list.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for shot in shots for k in shot)))
            writer.writeheader()
            writer.writerows(shots)
    elif a.action == "collect":
        collect(board, a.limit)
    elif a.action == "qa":
        errors = check(folder, a.preview)
        print(json.dumps(errors))
        sys.exit(int(bool(errors)))
    else:
        assemble(folder, a.preview, a.portrait)
