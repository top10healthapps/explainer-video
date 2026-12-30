"""Offline integration checks, with a generated clip and isolated library."""

from pathlib import Path
import tempfile
import sys
import json
import subprocess
import unittest
import wave
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/longform"))
import production as prod
import library as lib
import providers
from settings import STYLE, production


class TestDocumentary(unittest.TestCase):
    def test_native_motion(self):
        for width, rate in [(1280, "30/1"), (1920, "15/1")]:
            with self.assertRaises(ValueError):
                prod.native.raster(dict(width=width, height=1080, avg_frame_rate=rate), 1920, 1080, 30)
        route = dict(id=1, kind="route", nativeFps=30)
        self.assertTrue(prod.native.direction([route], production))
        route.update(routePoints=[[.1,.2],[.8,.6]], origin="A", destination="B", routeVisible=True)
        self.assertFalse(prod.native.direction([route], production))
        shot = dict(id=2, kind="simulation", action="lift", camera="wide", setting="dock", nativeFps=30, supersample=1.5)
        self.assertTrue(prod.native.direction([shot, dict(shot, id=3)], production))

    def test_catalog(self):
        style = json.loads((ROOT / "styles" / STYLE / "style.json").read_text())
        self.assertEqual(style["baseStyle"], "spotlight-map-flyover")
        self.assertEqual(style["duration"], 24)
        self.assertEqual(production["duration"]["targetSeconds"], 1800)
        self.assertEqual(sum(row[3] for row in prod.routes), 100)

    def test_routes(self):
        for text, kind in [
            ("treaty", "document"),
            ("passenger train", "footage"),
            ("coast", "satellite"),
            ("revenue", "chart"),
            ("route", "route"),
        ]:
            self.assertEqual(prod.route(text)[0], kind)
        shots = prod.plan([dict(start=0, end=27, text="route")])
        self.assertEqual(len(shots), 3)
        self.assertEqual(shots[-1]["end"], 27)

    def test_rights(self):
        sample = dict(
            title="ocean",
            creator="creator",
            source="source",
            provider="wikimedia",
            license="CC BY 4.0",
            license_url="https://creativecommons.org/licenses/by/4.0/",
        )
        self.assertTrue(lib.rights(sample))
        self.assertFalse(lib.rights(dict(sample, creator="")))
        for label in ["CC BY-NC", "CC BY-SA", "CC BY-ND", "Unknown", "NASA review"]:
            self.assertFalse(lib.rights(dict(sample, license=label)))
        self.assertFalse(
            lib.rights(
                dict(
                    sample,
                    license_url="https://creativecommons.org/licenses/by-nc/4.0/",
                )
            )
        )
        self.assertFalse(
            providers.public_media("https://archive.org.other.invalid/download")
        )
        self.assertFalse(providers.public_media("http://example.com"))

    def test_cached_selection(self):
        import providers

        source = dict(
            title="ocean waves",
            creator="Author",
            source="item",
            license="CC0",
            license_url="https://creativecommons.org/publicdomain/zero/1.0/",
            height=1080,
        )
        self.assertTrue(lib.rights(source))
        self.assertFalse(lib.rights(dict(source, license="CC BY 4.0")))
        with tempfile.TemporaryDirectory() as td:
            with patch.dict(providers.providers, fixture=lambda q, n: [source]):
                self.assertEqual(len(lib.search("waves", 1, ["fixture"], Path(td))), 1)
            with patch.dict(providers.providers, fixture=lambda q, n: []):
                self.assertEqual(len(lib.search("waves", 1, ["fixture"], Path(td))), 1)

    def test_store(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "video.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=size=320x240:duration=2",
                    "-c:v",
                    "libx264",
                    str(src),
                ],
                check=True,
            )
            library = lib.Library(root / "footage")
            x = dict(
                title="port cranes",
                creator="Test",
                source="fixture",
                provider="local",
                license="owned",
                reviewed=True,
                license_url="test provenance",
            )
            a = library.acquire(x, "Maritime", src)
            self.assertEqual(
                a["id"], library.acquire(dict(x, source="copy"), "Others", src)["id"]
            )
            self.assertEqual(len(library.assets()), 1)
            with patch.object(
                lib, "search", side_effect=AssertionError("Unexpected network")
            ):
                self.assertEqual(
                    library.pick("port cranes", "Others", [], 1, True)[0]["id"], a["id"]
                )
            with self.assertRaises(ValueError):
                library.extract(a["id"], 0, 3, str(root / "too-long.mp4"), "demo")
            library.extract(a["id"], 0, 1, str(root / "shot.mp4"), "demo")
            library.credits("demo", root / "out")
            self.assertIn("port cranes", (root / "out/attribution.txt").read_text())
            self.assertEqual(
                len(lib.json.loads((library.dbdir / "usage-history.json").read_text())),
                1,
            )
            library.db.close()

    def test_selection(self):
        dna = prod.dna
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            with self.assertRaises(ValueError):
                dna.require(p)
            data = {k: {f: f + k for f in dna.FIELDS} for k in "ABC"}
            lib.write(p / "concepts.json", data)
            dna.main("select", p, "C", "Chọn C")
            self.assertEqual(dna.require(p), data["C"])
            data["C"]["angle"] = "changed"
            lib.write(p / "concepts.json", data)
            with self.assertRaises(ValueError):
                dna.require(p)
            data["B"]["question"] = data["A"]["question"]
            lib.write(p / "concepts.json", data)
            with self.assertRaises(ValueError):
                dna.options(p)

    def test_history(self):
        dna = prod.dna
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            data = {k: {f: f + k for f in dna.FIELDS} for k in "ABC"}
            lib.write(p / "concepts.json", data)
            dna.main("select", p, "B", "B")
            with patch.object(dna, "history", return_value=p / "history"):
                dna.record(p, True)
                self.assertFalse((p / "history").exists())
                self.assertFalse(list(p.glob("video-dna-*.json")))
                dna.record(p, False)
                self.assertFalse((p / "history").exists())
                self.assertEqual(
                    json.loads(next(p.glob("video-dna-*.json")).read_text()),
                    data["B"],
                )

    def test_slide_and_generated_media(self):
        rows = []
        for i, k in enumerate(["chart", "document", "illustration", "type"]):
            r = dict.fromkeys(prod.evidence.FIELDS, "description")
            r.update(
                id=i,
                kind=k,
                layout=k,
                start=i,
                end=i + 1,
                map_required=False,
                preferred_media=k,
                text="narration",
                claims=[],
            )
            rows.append(r)
        errors = prod.evidence.audit(rows, {}, {}, Path("."), True)["errors"]
        self.assertIn("Shot 1 consecutive slides", errors)
        self.assertIn("Shot 2 missing illustration provenance", errors)
        self.assertIn("Typography over budget", errors)

    def test_map_style_rule(self):
        base = dict.fromkeys(prod.evidence.FIELDS, "description")
        base.update(kind="map", layout="m", map_required=True, preferred_media="map",
                    text="narration", claims=[], terrainSource="source", spotlightTarget="Port")
        rows = [
            dict(base, id=0, start=0, end=1),
            dict(base, id=1, start=1, end=2, layout="n", mapStyle="unknown", sceneSource="scene.js"),
            dict(base, id=2, start=2, end=3, layout="o", mapStyle="spotlight-map-flyover", sceneSource="scene.js"),
            dict(base, id=3, start=3, end=4, layout="p", mapEngine="5.0"),
        ]
        errors = prod.evidence.audit(rows, {}, {}, Path("."), True)["errors"]
        need = " map shot needs a repo mapStyle and sceneSource"
        self.assertIn("Shot 0" + need, errors)
        self.assertIn("Shot 1" + need, errors)
        self.assertNotIn("Shot 2" + need, errors)
        self.assertNotIn("Shot 3" + need, errors)

    def test_program_gate(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "captions.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n")
            lib.write(
                p / "claims.json", [dict(id="C01", source="document", verified=True)]
            )
            lib.write(
                p / "review.json",
                dict(
                    scores=dict(
                        research=15,
                        structure=15,
                        writing=10,
                        retention=10,
                        evidence=10,
                        voice=10,
                        alignment=10,
                        variety=8,
                        editing=5,
                        audio=4,
                        technical=3,
                    ),
                    rights=True,
                    captions=True,
                    visualMatch=True,
                    factualAccuracy=True,
                    dualAspect=True,
                ),
            )
            for duration in [1619, 1620, 1800, 1980, 1981]:
                with wave.open(str(p / "narration.wav"), "wb") as f:
                    f.setparams((1, 1, 10, 0, "NONE", "NONE"))
                    f.writeframes(bytes(duration * 10))
                lib.write(p / "voice-profile.json", dict(seconds=duration, wpm=177))
                lib.write(
                    p / "storyboard.json",
                    [
                        dict(
                            id=1,
                            start=0,
                            end=duration,
                            approved=True,
                            claims=["C01"],
                            file="fixture.mp4",
                        )
                    ],
                )
                (p / "fixture.mp4").touch()
                errors = prod.check(p)
                self.assertEqual(
                    "Narration outside 27–33 minutes" in errors,
                    duration in (1619, 1981),
                )
                self.assertIn("Insufficient live footage", errors)
            self.assertIn("Insufficient live footage", prod.check(p, preview=True))

    def test_semantic_priority(self):
        shot = prod.plan(
            [
                dict(
                    start=0,
                    end=6,
                    text="City route",
                    subject="worker",
                    action="unloads",
                )
            ]
        )[0]
        self.assertEqual(shot["kind"], "footage")
        self.assertIn("worker unloads", prod.evidence.searches(shot))
        self.assertEqual(
            prod.plan(
                [dict(start=0, end=5, text="At the city harbor workers unload fruit")]
            )[0]["kind"],
            "footage",
        )

    def test_frame_reuse(self):
        with patch("subprocess.check_output", return_value=bytes(range(256)) * 32):
            r = prod.evidence.decoded(
                "film", [dict(id=1, start=0, end=1), dict(id=2, start=1, end=2)]
            )
            self.assertEqual(r["duplicatePairs"], [[1, 2]])

    def test_evidence_and_duration_mix(self):
        from datetime import date
        from hashlib import sha256

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "asset").write_bytes(b"verified")
            key = sha256(b"verified").hexdigest()
            assets = {key: dict(path="asset", rightsOK=True)}
            claims = {
                str(i): dict(
                    claim="claim",
                    source=f"https://example.org/{i}",
                    publisher=str(i),
                    published="2026-01-01",
                    checked="2026-01-02",
                    period="2025",
                    locator="p.1",
                    type="estimate",
                )
                for i in range(10)
            }
            rows = []
            for i, (start, end, kind) in enumerate(
                [(0, 40, "footage"), (40, 60, "route"), (60, 80, "simulation"), (80, 100, "illustration")]
            ):
                r = dict.fromkeys(prod.evidence.FIELDS, "example")
                r.update(
                    start=start,
                    end=end,
                    kind=kind,
                    preferred_media=kind,
                    layout=kind,
                    map_required=kind == "route",
                    id=i,
                    text="caption",
                    claims=list(claims),
                )
                rows.append(r)
            rows[1].update(terrainSource="DEM", spotlightTarget="terminal",
                           mapStyle="spotlight-map-flyover", sceneSource="scene.js")
            rows[2]["sceneSource"] = "scene.js"
            rows[3].update(generatedBy="ImageGen", prompt="yard")
            rows[0]["asset"] = key

            def check():
                return prod.evidence.audit(
                    rows, claims, assets, root, False, date(2026, 1, 3)
                )["errors"]

            self.assertEqual(check(), [])
            rows[0]["end"] = rows[1]["start"] = 39
            self.assertIn("Map overuse", check())
            self.assertIn("Insufficient live footage", check())
            (root / "asset").write_bytes(b"changed")
            self.assertIn("Shot 0 asset checksum", check())
            claims["0"]["published"] = "2016-01-01"
            self.assertTrue(any("freshness" in e for e in check()))
            claims["0"]["freshnessReason"] = "historical context"
            self.assertFalse(any("freshness" in e for e in check()))
            for c in claims.values():
                c["publisher"] = "agency"
            self.assertIn("Review dominant publisher", check())

    def test_search_retries(self):
        with tempfile.TemporaryDirectory() as td, patch.object(
            prod, "Library"
        ) as library:
            path = Path(td) / "board.json"
            lib.write(
                path,
                prod.plan(
                    [
                        dict(
                            start=0,
                            end=5,
                            text="driver",
                            subject="truck",
                            action="unloads",
                            location="Bronx",
                        )
                    ]
                ),
            )
            library.return_value.pick.return_value = []
            prod.collect(path, 1)
            shot = json.loads(path.read_text())[0]
            self.assertEqual(shot["status"], "needs-search")
            self.assertIn("Bronx truck unloads", shot["attempts"])
            self.assertGreaterEqual(library.return_value.pick.call_count, 3)


if __name__ == "__main__":
    unittest.main()
