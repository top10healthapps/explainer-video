"""Full-film delivery checks. Coordinates are normalized to the safe canvas."""
from fractions import Fraction
from math import isfinite


def raster(info, width, height, fps):
    if info["width"] < width or info["height"] < height:
        raise ValueError("Render at delivery size or larger, no upscale")
    if Fraction(str(info["avg_frame_rate"])) < fps:
        raise ValueError("Render every frame at delivery rate")


def direction(rows, profile):
    errors = []
    seen = {}
    for row in rows:
        tag = f"Shot {row['id']} "
        kind = row.get("kind")
        if kind in ("route", "map", "globe"):
            if row.get("mapPurpose") == "location" and kind != "route":
                continue
            path = row.get("routePoints")
            if not (isinstance(path, list) and len(path) >= 2
                    and all(isinstance(p, list) and len(p) == 2 and
                            all(type(x) in (int, float) and isfinite(x) and
                                .04 <= x <= .96 for x in p) for p in path)
                    and path[0] != path[-1] and row.get("origin")
                    and row.get("destination") and row.get("routeVisible") is True):
                errors.append(tag + "missing visible course or unsafe endpoints")
        if kind in ("simulation", "illustration", "route", "map", "globe"):
            if row.get("nativeFps", 0) < profile["fps"]:
                errors.append(tag + "missing native motion")
        if kind == "simulation":
            if row.get("supersample", 0) < profile["visual"]["supersample"]:
                errors.append(tag + "missing supersampling")
            key = tuple(str(row.get(k, "")).strip().casefold()
                        for k in ("setting", "action", "camera"))
            if not all(key) or key in seen:
                errors.append(tag + "missing or repeated staging")
            seen[key] = row["id"]
    return errors


def cadence(path, offset=0):
    """Detect low-rate animation duplicated into a 30 fps container."""
    import subprocess
    data = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-ss", str(offset), "-i", str(path),
        "-frames:v", "60", "-vf", "scale=160:90:flags=area,format=gray",
        "-an", "-f", "rawvideo", "-"
    ])
    size = 160 * 90
    frames = [data[i:i + size] for i in range(0, len(data), size)]
    if len(frames) < 12:
        return
    changes = [sum(abs(a-b) for a, b in zip(left, right))
               for left, right in zip(frames, frames[1:])]
    for phase in (0, 1):
        pairs = list(zip(changes[phase::2], changes[phase+1::2]))
        if sum(b > 500 and a < b * .12 for a, b in pairs) > .80 * len(pairs):
            raise ValueError(f"Alternating duplicate frames in {path}")
