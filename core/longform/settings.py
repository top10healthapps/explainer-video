import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STYLE = "spotlight-map-flyover-wendover-productions-30min"


def read(p):
    return json.loads(Path(p).read_text())


production = read(ROOT / "styles" / STYLE / "production-profile.json")
folder = ROOT / "channels" / production["channel"] / "profiles"
voice = read(ROOT / "channels/doc/voice-v2.json")
pacing = read(folder / "pacing-profile.json")
routes = read(folder / "visual-routing.json")
footage = read(folder / "footage-profile.json")
