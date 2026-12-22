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
                self.assertEqual(bool(prod.check(p)), duration in (1619, 1981))
            self.assertFalse(prod.check(p, preview=True))


if __name__ == "__main__":
    unittest.main()
