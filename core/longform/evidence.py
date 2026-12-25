"""Channel DNA v2 gates shared by preview and full production."""

from collections import Counter
from datetime import date
from hashlib import sha256
from urllib.parse import urlsplit
from settings import production, routes, MAP_STYLES
from math import cos, pi
import re
from statistics import median
from functools import lru_cache

LIVE = {"footage", "archive"}
MAP = {"route", "map", "globe"}
FIELDS = (
    "subject",
    "action",
    "location",
    "concept",
    "required_visual",
    "preferred_media",
    "fallback",
    "layout",
    "visible",
)


def choose(beat, default):
    """Route a reviewed beat by purpose before applying the lexical draft."""
    if beat.get("map_required"):
        return "route"
    if beat.get("preferred_media"):
        return beat["preferred_media"]
    if beat.get("map_required") is False and default in MAP:
        return "diagram"
    if beat.get("action") and beat.get("subject"):
        return "footage"
    # A physical action outranks incidental geography in unannotated narration.
    if default in MAP | {"satellite"} and re.search(
        r"\b(?:drivers?|workers?|trucks?|crews?|customers?)\b.{0,48}\b(?:load|unload|carry|deliver|buy|pick|pack|lift)(?:s|ing|ed)?\b",
        beat.get("text", ""),
        re.I,
    ):
        return "footage"
    return default


def searches(row):
    values = [
        row["query"],
        " ".join(row.get(k, "") for k in ("location", "subject", "action")),
        " ".join(row.get(k, "") for k in ("subject", "action")),
        row.get("required_visual", ""),
    ]
    return list(dict.fromkeys(x.strip() for x in values if x.strip()))


def audit(rows, claims, assets, root, preview, today=None):
    today = today or date.today()
    policy = production["quality"]
    errors = []
    warnings = []
    mix = Counter()
    sources = set()
    publishers = Counter()
    for cid, c in claims.items():
        try:
            url = urlsplit(c["source"])
            if url.scheme not in ("http", "https") or not url.hostname:
                raise ValueError
            checked = date.fromisoformat(c["checked"])
            published = (
                date.fromisoformat(c["published"])
                if c["published"] != "undated"
                else None
            )
            if not all(
                isinstance(c[k], str) and c[k].strip()
                for k in ("publisher", "period", "claim", "locator", "type")
            ):
                raise ValueError
            if not 0 <= (today - checked).days <= policy["maxCheckAgeDays"] or (
                published and published > checked
            ):
                raise ValueError
            period_years = [
                int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b", c["period"])
            ]
            old_period = (
                period_years
                and (today.year - max(period_years)) * 12 > policy["freshMonths"]
            )
            if (
                old_period
                or not published
                or (today.year - published.year) * 12 + today.month - published.month
                > policy["freshMonths"]
            ):
                if not c.get("freshnessReason", "").strip():
                    raise ValueError
                warnings.append(cid + " older or undated evidence")
            sources.add(url._replace(fragment="").geturl())
            publishers[c["publisher"].strip().casefold()] += 1
        except (ValueError, KeyError, TypeError):
            errors.append(cid + " check source, publication, period and freshness")
    if len(sources) < (2 if preview else policy["minimumSources"]):
        errors.append("Insufficient distinct sources")
    if publishers:
        name, n = publishers.most_common(1)[0]
        share = n / len(claims)
        if share > 0.4:
            warnings.append(f"{name} supplies {share:.0%} of claims")
        if share > 0.6 and not all(
            c.get("concentrationReview", "").strip()
            for c in claims.values()
            if c["publisher"].strip().casefold() == name
        ):
            errors.append("Review dominant publisher")
    if set(claims) - {k for r in rows for k in r["claims"]}:
        errors.append("Unlinked evidence")
    seen = set()
    last = None
    slide = False
    for r in rows:
        tag = f"Shot {r['id']} "
        kind = r.get("kind")
        layout = r.get("layout")
        if (
            kind not in {x[0] for x in routes} | MAP
            or not all(isinstance(r.get(k), str) and r[k].strip() for k in FIELDS)
            or not r.get("text", "").strip()
        ):
            errors.append(tag + "incomplete visual brief")
        if layout and layout == last:
            errors.append(tag + "consecutive layout")
        last = layout
        card = (
            kind in {"type", "chart", "document", "diagram"} or r.get("slide") is True
        )
        if card and slide:
            errors.append(tag + "consecutive slides")
        slide = card
        if kind == "illustration" and not (r.get("prompt") and r.get("generatedBy")):
            errors.append(tag + "missing illustration provenance")
        if kind in MAP and not (r.get("terrainSource") and r.get("spotlightTarget")):
            errors.append(tag + "missing relief or spotlight brief")
        if kind in MAP and r.get("mapEngine") != "5.0" and not (
            r.get("mapStyle") in MAP_STYLES and r.get("sceneSource")
        ):
            errors.append(tag + "map shot needs a repo mapStyle and sceneSource")
        if kind == "simulation" and not r.get("sceneSource"):
            errors.append(tag + "missing scene source")
        if r.get("map_required") is not (kind in MAP):
            errors.append(tag + "map justification mismatch")
        if r.get("preferred_media") != kind and not r.get("changeReason"):
            errors.append(tag + "explain media change")
        if r.get("asset") or kind in LIVE:
            key = r.get("asset")
            a = assets.get(key)
            if not a or kind not in LIVE or key in seen or not a.get("rightsOK"):
                errors.append(tag + "missing, repeated or unlicensed footage")
                continue
            seen.add(key)
            path = root / a["path"]
            digest = sha256()
            if path.is_file():
                with path.open("rb") as f:
                    for block in iter(lambda: f.read(1048576), b""):
                        digest.update(block)
            if digest.hexdigest() != key:
                errors.append(tag + "asset checksum")
        mix[kind] += r["end"] - r["start"]
    total = max(0.001, sum(r["end"] - r["start"] for r in rows))
    real = mix["footage"] / total
    maps = sum(mix[k] for k in MAP) / total
    if mix["type"] / total > production["visual"]["maxType"]:
        errors.append("Typography over budget")
    if real < production["visual"]["minFootage"]:
        errors.append("Insufficient live footage")
    if maps > production["visual"]["maxMap"] + 1e-8:
        errors.append("Map overuse")
    if not preview:
        for group, (low, high) in production["visual"]["ranges"].items():
            share = maps if group == "map" else mix[group] / total
            if not low - 1e-8 <= share <= high + 1e-8:
                errors.append(f"{group} outside duration range")
    return dict(
        errors=errors,
        warnings=warnings,
        seconds=dict(mix),
        liveShare=real,
        mapShare=maps,
        sources=len(sources),
    )


_COS = [[cos((2 * x + 1) * u * pi / 64) for x in range(32)] for u in range(8)]


@lru_cache(maxsize=2048)
def signature(frame):
    """Low-frequency DCT and horizontal differences on a 32x32 crop."""

    def transform(row):
        return [sum(v * w for v, w in zip(row, weights)) for weights in _COS]

    horizontal = [transform(frame[i : i + 32]) for i in range(0, 1024, 32)]
    coeff = [v for column in zip(*horizontal) for v in transform(column)][1:]
    mid = median(coeff)
    ph = sum(1 << i for i, v in enumerate(coeff) if v > mid)
    dh = sum(1 << i for i in range(1023) if i % 32 != 31 and frame[i] > frame[i + 1])
    return ph, dh


def compare(a, b):
    # Center crop excludes lower thirds, titles and corner bugs.
    pa, da = signature(a)
    pb, db = signature(b)
    d = bin(da ^ db).count("1") / 992
    if bin(pa ^ pb).count("1") > 10 or d >= 0.09:
        return d, 0
    n = len(a)
    u = sum(a) / n
    v = sum(b) / n
    va = sum((x - u) ** 2 for x in a) / n
    vb = sum((x - v) ** 2 for x in b) / n
    cov = sum((x - u) * (y - v) for x, y in zip(a, b)) / n
    ssim = ((2 * u * v + 6.5025) * (2 * cov + 58.5225)) / (
        (u * u + v * v + 6.5025) * (va + vb + 58.5225)
    )
    return d, ssim


def decoded(path, rows):
    import subprocess

    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-vf",
            "fps=4,crop=iw*0.86:ih*0.64,scale=32:32:flags=area,format=gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frames = [raw[i : i + 1024] for i in range(0, len(raw), 1024)]
    if not frames:
        raise ValueError("No decoded frames")
    samples = []
    pairs = []
    blacks = []
    for r in rows:
        trio = [
            frames[
                min(
                    len(frames) - 1, int(4 * (r["start"] + f * (r["end"] - r["start"])))
                )
            ]
            for f in (0.25, 0.5, 0.75)
        ]
        if any(max(a) < 10 for a in trio):
            blacks.append(r["id"])
        for key, prior in samples:
            matches = 0
            for a, b in zip(trio, prior):
                if abs(sum(a) - sum(b)) > 1024 * 15:
                    continue
                d, s = compare(a, b)
                if d < 0.09 and s > 0.95:
                    matches += 1
            if matches >= 2:
                pairs.append([key, r["id"]])
        samples.append((r["id"], trio))
    return dict(sampleCount=len(rows) * 3, duplicatePairs=pairs, blackShots=blacks)
