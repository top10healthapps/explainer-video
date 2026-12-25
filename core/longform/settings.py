import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "channels/doc"


def read(p):
    return json.loads(Path(p).read_text())


RELEASE = read(DOC / "VERSION.json")
STYLE = RELEASE["defaultStyle"]
production = read(ROOT / "styles" / STYLE / "production-profile.json")
style = read(ROOT / "styles" / STYLE / "style.json")
if not (style["channelProfile"] == production["channel"] == RELEASE["channel"] == "doc"
        and style["version"] == production["version"] and style["id"] == STYLE):
    raise ValueError("DOC style profile mismatch")
folder = DOC / "profiles"
voice = read(ROOT / "channels/doc/voice-v2.json")
if (voice["version"],voice["referenceVersion"]) != (RELEASE["voiceDNA"],RELEASE["voiceReference"]):
    raise ValueError("DOC voice version mismatch")
MAP_STYLES = {s["id"] for s in read(DOC / "visual/map-styles.json")["styles"]}
if RELEASE["mapEngine"]!="5.0" or RELEASE["mapStyles"]!="1.0" or RELEASE["visualEngine"]!="4.0":
    raise ValueError("Unsupported DOC renderer versions")
pacing = read(folder / "pacing-profile.json")
routes = read(folder / "visual-routing.json")
footage = read(folder / "footage-profile.json")
