"""Validate three editorial proposals and bind production to a user's choice."""

from pathlib import Path
from hashlib import sha256
import json, os, re, sys
from settings import read, footage

FIELDS = "title premise question pov secondaryPOV angle hook opening narration architecture anchor tension questions discoveries progression turns ending takeaway research visuals duration".split()
DISTINCT = (
    "question pov angle hook opening architecture progression ending visuals".split()
)


def digest(data):
    return sha256(
        json.dumps(data, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def options(folder):
    data = read(folder / "concepts.json")
    if not isinstance(data, dict) or set(data) != set("ABC"):
        raise ValueError("Present exactly A, B and C")
    for key, c in data.items():
        if not isinstance(c, dict):
            raise ValueError("Each option must be an object")
        for field in FIELDS:
            if not isinstance(c.get(field), str) or not re.search(r"[^\W_]", c[field]):
                raise ValueError(f"Missing {key}.{field}")
    for field in DISTINCT:
        if (
            len({re.sub(r"[\W_]+", "", c[field].casefold()) for c in data.values()})
            != 3
        ):
            raise ValueError("Differentiate " + field)
    return data


def history():
    return Path(os.getenv("VIDEO_DNA_HISTORY", "/Volumes/Extreme SSD/YOUTUBE/HP CHANNELS/DOC"))


def require(folder):
    path = folder / "selection.json"
    if not path.exists():
        raise ValueError(
            "Show A/B/C and wait for explicit user selection before production"
        )
    s = read(path)
    data = options(folder)
    if (
        s.get("choice") not in data
        or s.get("digest") != digest(data)
        or not s.get("confirmation", "").strip()
    ):
        raise ValueError("Selection missing or proposals changed. Present again.")
    return data[s["choice"]]


def record(folder, preview):
    c = require(folder)
    if preview:
        return
    # Keep the render and its DNA together through final delivery.
    root = Path(folder)
    custom = os.getenv("VIDEO_DNA_HISTORY")
    if custom and history().resolve() != Path("/Volumes/Extreme SSD/YOUTUBE/HP CHANNELS/DOC").resolve():
        root = history()
    if str(root).startswith("/Volumes/") and not Path(*root.parts[:3]).is_mount():
        raise ValueError("History volume unavailable")
    root.mkdir(parents=True, exist_ok=True)
    target = root / ("video-dna-" + digest(c) + ".json")
    temp = target.with_suffix(f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(c, indent=2, ensure_ascii=False))
    temp.replace(target)


def main(action, folder, *args):
    if action == "propose":
        data = options(folder)
        root = history()
        paths = list(root.glob("video-dna-*.json"))
        paths.extend(root.glob("_rendered_source/DOC*/video-dna-*.json"))
        past = [read(p) for p in {p.name: p for p in paths}.values()]
        print(
            json.dumps(
                {
                    "choices": data,
                    "recentMatches": {
                        k: [
                            p["title"]
                            for p in past
                            if any(
                                c[f].casefold() == p[f].casefold()
                                for f in ("hook", "pov", "architecture")
                            )
                        ]
                        for k, c in data.items()
                    },
                    "status": "WAIT_FOR_USER",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    elif action == "select":
        data = options(folder)
        if len(args) != 2 or args[0] not in data or not args[1].strip():
            raise ValueError("select PROJECT A|B|C 'user confirmation'")
        with (folder / "selection.json").open("x") as out:
            json.dump(
                dict(choice=args[0], digest=digest(data), confirmation=args[1]),
                out,
                ensure_ascii=False,
            )
        import versions
        versions.record(folder,"concept-selected")
    elif action == "selected":
        print(json.dumps(require(folder), ensure_ascii=False))
    else:
        raise ValueError(action)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), *sys.argv[3:])
