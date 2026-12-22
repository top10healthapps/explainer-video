"""Shared, local-first footage cache. Only selected media enters the index."""

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from providers import providers, request, resolve

DEFAULT = "/Volumes/Extreme SSD/YOUTUBE/HP CHANNELS/video-js/explainer-video/FOOTAGE-LIBRARY"
CATEGORIES = "Aviation Maritime Railway Infrastructure Military Geography Cities Economy Industry Agriculture Nature Historical People Satellite Energy Disasters Science Technology Government Others".split()
FOLDERS = {c: f"{i:02d}-{c}" for i, c in enumerate(CATEGORIES, 1)}


def now():
    return datetime.now(timezone.utc).isoformat()


def write(path, data):
    path = Path(path)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
        json.dump(data, tmp, ensure_ascii=False, indent=2)
    os.replace(tmp.name, path)


def rights(x):
    label = str(x.get("license", "")).lower().strip()
    url = str(x.get("license_url", "")).lower().replace("http://", "https://").strip()
    if not x.get("title") or not x.get("source") or not x.get("creator") or not url:
        return False
    if re.search(
        r"\b(nc|nd|sa)\b|noncommercial|no derivatives|sharealike", label + " " + url
    ):
        return False
    if x.get("provider") in ("pexels", "pixabay"):
        stock = {
            "pexels": ("pexels license", "https://www.pexels.com/license/"),
            "pixabay": (
                "pixabay content license",
                "https://pixabay.com/service/license-summary/",
            ),
        }
        return (label, url) == stock[x["provider"]]
    cc = re.fullmatch(
        r"https://creativecommons.org/(licenses/by|publicdomain/zero)/([1-4]\.0)/?", url
    )
    if cc:
        if label.startswith(("https://", "http://")):
            return label.replace("http://", "https://").rstrip("/") == url.rstrip("/")
        if cc[1] == "publicdomain/zero":
            return label in ("cc0", "cc0 1.0", "cc zero") and cc[2] == "1.0"
        return label in ("cc by " + cc[2], "creative commons attribution " + cc[2])
    return (
        x.get("reviewed") is True
        and label in ("public domain", "licensed", "owned")
        and bool(url)
    )


def tokens(s):
    return set(re.findall(r"[a-z0-9]{3,}", s.lower())) - {
        "the",
        "and",
        "with",
        "file",
        "webm",
        "mp4",
        "from",
        "for",
    }


def rank(q, x):
    terms = tokens(q)
    overlap = terms & tokens(x["title"] + " " + str(x.get("keywords", "")))
    return round(80 * len(overlap) / max(1, len(terms))) + min(
        20, int((x.get("height") or 0) / 108)
    )


def search(q, n, names, cache=None):
    def fetch(name):
        try:
            if name not in providers:
                raise ValueError("unsupported provider")
            if cache:
                key = hashlib.sha256(json.dumps([name, q, n]).encode()).hexdigest()
                file = cache / (key + ".json")
                if file.exists() and time.time() - file.stat().st_mtime < 86400:
                    return json.loads(file.read_text())
            result = [dict(x, provider=name) for x in providers[name](q, n)]
            if cache:
                cache.mkdir(parents=True, exist_ok=True)
                write(file, result)
            return result
        except KeyError as e:
            print(name, "missing key or field", e, file=sys.stderr)
        except Exception as e:
            print(name, type(e).__name__, file=sys.stderr)
        return []

    with ThreadPoolExecutor(max_workers=4) as pool:
        return [x for group in pool.map(fetch, names) for x in group]


def probe(path):
    data = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file,pipe",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=height,width,avg_frame_rate:format=duration",
            "-of",
            "json",
            str(path),
        ],
        timeout=25,
    )
    obj = json.loads(data)
    return dict(obj["streams"][0], duration=float(obj["format"]["duration"]))


def frame(path, t, out):
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-protocol_whitelist",
            "file,pipe",
            "-ss",
            str(t),
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-vf",
            "scale=400:-2",
            str(out),
        ],
        check=True,
        timeout=45,
    )
    if not out.is_file():
        raise ValueError("No preview frame")


class Library:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        if self.root.parts[1:2] == ("Volumes",) and (
            len(self.root.parts) < 4 or not Path(*self.root.parts[:3]).is_mount()
        ):
            raise RuntimeError("Connect the footage volume first")
        self.dbdir = self.root / "database"
        self.thumbs = self.dbdir / "thumbnails"
        self.thumbs.mkdir(parents=True, exist_ok=True)
        for d in FOLDERS.values():
            (self.root / d).mkdir(exist_ok=True)
        for d in (
            "01-Aviation/Airports",
            "01-Aviation/Aircraft",
            "01-Aviation/Airlines",
            "02-Maritime/Container-Ships",
            "02-Maritime/Ports",
            "02-Maritime/Tugboats",
        ):
            (self.root / d).mkdir(exist_ok=True)
        self.db = sqlite3.connect(self.dbdir / "footage-index.sqlite", timeout=30)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS assets(id TEXT PRIMARY KEY, source TEXT UNIQUE, payload TEXT);
            CREATE TABLE IF NOT EXISTS usage(id TEXT, project TEXT, start REAL, end REAL, used TEXT);
        """)

    def assets(self):
        return [
            json.loads(p)
            for p, in self.db.execute("SELECT payload FROM assets ORDER BY id")
        ]

    def sync(self):
        write(self.dbdir / "licenses.json", self.assets())
        write(
            self.dbdir / "usage-history.json",
            [
                dict(zip(("id", "project", "start", "end", "used"), row))
                for row in self.db.execute("SELECT * FROM usage")
            ],
        )

    def find(self, q):
        return sorted(
            [
                dict(x, score=rank(q, x))
                for x in self.assets()
                if (self.root / x["path"]).is_file() and rights(x) and rank(q, x) >= 60
            ],
            key=lambda x: -x["score"],
        )

    def acquire(self, x, category, local=None):
        if not rights(x):
            raise ValueError("Insufficient rights evidence")
        existing = self.db.execute(
            "SELECT payload FROM assets WHERE source=?", (x["source"],)
        ).fetchone()
        if existing and (self.root / json.loads(existing[0])["path"]).exists():
            return json.loads(existing[0])
        with tempfile.TemporaryDirectory(dir=self.dbdir) as d:
            path = Path(d) / "candidate"
            if local:
                shutil.copyfile(local, path)
            else:
                request(resolve(x), path, limit=512 * 1024 * 1024)
            info = probe(path)
            if info["duration"] <= 0 or not info["height"]:
                raise ValueError("No usable video")
            digest = hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda: f.read(1024 * 1024), b""):
                    digest.update(block)
            key = digest.hexdigest()
            old = self.db.execute(
                "SELECT payload FROM assets WHERE id=?", (key,)
            ).fetchone()
            if old and (self.root / json.loads(old[0])["path"]).exists():
                return json.loads(old[0])
            thumb = self.thumbs / (key + ".jpg")
            frame(path, info["duration"] * 0.45, thumb)
            # A perceptual signature flags similar shots without deleting alternate edits.
            pixels = subprocess.check_output(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-i",
                    str(thumb),
                    "-vf",
                    "scale=9:8",
                    "-pix_fmt",
                    "gray",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )
            dh = sum(
                (pixels[k] > pixels[k + 1]) << i
                for i, k in enumerate(j for j in range(72) if j % 9 < 8)
            )
            near = [
                a["id"]
                for a in self.assets()
                if bin(dh ^ int(a["dhash"], 16)).count("1") <= 4
            ]
            suffix = subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=format_name",
                    "-of",
                    "csv=p=0",
                    str(path),
                ],
                text=True,
            )
            dst = Path(FOLDERS[category]) / (
                key
                + (
                    ".mp4"
                    if "mp4" in suffix
                    else ".webm" if "webm" in suffix else ".video"
                )
            )
            x = {
                k: v
                for k, v in x.items()
                if k
                in (
                    "provider",
                    "source",
                    "creator",
                    "title",
                    "license",
                    "license_url",
                    "reviewed",
                    "keywords",
                )
            }
            x.update(
                info,
                id=key,
                path=str(dst),
                dhash=hex(dh),
                similar=near,
                checked=now(),
                preview=str(thumb.relative_to(self.root)),
            )
            os.replace(path, self.root / dst)
            with self.db:
                self.db.execute(
                    "INSERT OR REPLACE INTO assets VALUES(?,?,?)",
                    (key, x["source"], json.dumps(x)),
                )
            self.sync()
            return x

    def pick(
        self, q, category, names, n, download, min_height=0, exclude=(), duration=0
    ):
        def usable(x):
            return (
                x["id"] not in exclude
                and x["duration"] >= duration
                and x["height"] >= min_height
            )

        local = [x for x in self.find(q) if usable(x)]
        if local:
            return local[:n]
        candidates = search(q, n, names, self.dbdir / "search-cache")
        for x in candidates:
            x.update(score=rank(q, x), eligible=rights(x))
        candidates.sort(key=lambda x: -x["score"])
        if download:
            for x in candidates:
                if x["eligible"] and x["score"] >= 60:
                    try:
                        if x.get("height") and x["height"] < min_height:
                            continue
                        asset = self.acquire(x, category)
                        if usable(asset):
                            return [asset]
                    except Exception as e:
                        print(x["provider"], type(e).__name__, file=sys.stderr)
            return []
        return candidates

    def interval(self, key, start, end):
        x = next(a for a in self.assets() if a["id"] == key)
        if not rights(x) or not 0 <= start < end <= x["duration"]:
            raise ValueError("Invalid rights or clip interval")
        return self.root / x["path"]

    def extract(self, key, start, end, out, project):
        path = self.interval(key, start, end)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-n",
                "-ss",
                str(start),
                "-i",
                str(path),
                "-t",
                str(end - start),
                "-an",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                out,
            ],
            check=True,
        )
        self.record_usage(key, start, end, project)

    def record_usage(self, key, start, end, project):
        with self.db:
            self.db.execute(
                "INSERT INTO usage VALUES(?,?,?,?,?)", (key, project, start, end, now())
            )
        self.sync()

    def credits(self, project, dest):
        ids = {
            r[0]
            for r in self.db.execute("SELECT id FROM usage WHERE project=?", (project,))
        }
        assets = [x for x in self.assets() if x["id"] in ids]
        dest = Path(dest)
        dest.mkdir(parents=True, exist_ok=True)
        write(dest / "asset-licenses.json", assets)
        with (dest / "footage-sources.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["title", "creator", "source", "license", "license_url"])
            for x in assets:
                w.writerow(
                    [
                        ("'" if str(v).startswith(("=", "+", "-", "@")) else "")
                        + str(v)
                        for v in (
                            x["title"],
                            x["creator"],
                            x["source"],
                            x["license"],
                            x["license_url"],
                        )
                    ]
                )
        for name in ("attribution.txt", "youtube-credits.txt"):
            (dest / name).write_text(
                "\n".join(
                    " · ".join(
                        str(x.get(k, ""))
                        for k in (
                            "title",
                            "creator",
                            "source",
                            "license",
                            "license_url",
                        )
                    )
                    + " · excerpt edited"
                    for x in assets
                )
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "action",
        choices=[
            "cleared",
            "init",
            "search",
            "fetch",
            "import",
            "extract",
            "credits",
            "list",
        ],
    )
    p.add_argument("query", nargs="?", default="")
    p.add_argument("--root", default=os.getenv("FOOTAGE_ROOT", DEFAULT))
    p.add_argument("--providers", default=",".join(providers))
    p.add_argument("--category", choices=CATEGORIES, default="Others")
    p.add_argument("--limit", type=int, default=5, choices=range(1, 21))
    p.add_argument("--project", default="default")
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float)
    p.add_argument("--out")
    p.add_argument("--metadata")
    p.add_argument("--min-height", type=int, default=0)
    a = p.parse_args()
    lib = Library(a.root)
    result = None
    if a.action == "cleared":
        data = json.loads(Path(a.metadata).read_text())
        if data["provider"] not in providers or data.get("reviewed") is not True:
            p.error("Use a reviewed candidate from a known source")
        result = lib.acquire(data, a.category)
    elif a.action == "init":
        lib.sync()
        result = str(lib.root)
    elif a.action == "list":
        result = lib.assets()
    elif a.action in ("search", "fetch"):
        if not tokens(a.query):
            p.error("Supply specific English keywords")
        result = lib.pick(
            a.query,
            a.category,
            a.providers.split(","),
            a.limit,
            a.action == "fetch",
            a.min_height,
        )
        if a.action == "fetch" and not result:
            print(
                "No eligible match. Route to an original illustration.", file=sys.stderr
            )
            sys.exit(2)
    elif a.action == "import":
        data = json.loads(Path(a.metadata).read_text())
        data["provider"] = "local"
        result = lib.acquire(data, a.category, a.query)
    elif a.action == "extract":
        lib.extract(a.query, a.start, a.end, a.out, a.project)
    else:
        lib.credits(a.project, a.out)
    print(json.dumps(result, indent=2, ensure_ascii=False))
