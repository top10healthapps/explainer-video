"""Second gate. Approval records are operator attestations, not signatures."""
import hashlib, json, sys
from pathlib import Path
import dna

FIELDS = "idea analyzed gaps structure pov value improvements evidence originality recommendation".split()
FILES = ["concepts.json","selection.json","brief.md","sources.md","script.txt","review.md","map-audit.md","doc.json"]

def digest(p):
    dna.require(p)
    h = hashlib.sha256()
    for name in FILES:
        data = (p/name).read_bytes()
        if not data.strip():
            raise ValueError("Empty "+name)
        h.update(hashlib.sha256(data).digest())
    report = (p/"review.md").read_text()
    for key in FIELDS:
        if "## "+key+" " not in report:
            raise ValueError("Missing review: "+key)
    return h.hexdigest()

def synced(p):
    key = digest(p)
    if json.loads((p/"sync.json").read_text())["digest"] != key:
        raise ValueError("Sync revised script and review first")
    return key

def approve(p, key, reply):
    if key != synced(p) or not reply.strip():
        raise ValueError("Explicit approval of current digest required")
    with (p/("approved-"+key+".json")).open("x") as f:
        json.dump(dict(digest=key,reply=reply),f,ensure_ascii=False)
    import versions
    versions.record(p,"script-approved")


def require(p,script=None):
    key = synced(p)
    record = p/("approved-"+key+".json")
    if not record.exists():
        raise ValueError("WAIT_FOR_SCRIPT_APPROVAL")
    a = json.loads(record.read_text())
    if a["digest"] != key or not a["reply"].strip():
        raise ValueError("Invalid approval")
    if script and script.read_bytes() != (p/"script.txt").read_bytes():
        raise ValueError("Unapproved voice text")
    if not script and (p/"voice-digest").read_text().strip() != key:
        raise ValueError("Regenerate voice for revised script")
    return key

if __name__ == "__main__":
    action, folder, *args = sys.argv[1:]
    p = Path(folder)
    if action == "review":
        print("WAIT_FOR_SCRIPT_APPROVAL", digest(p))
    elif action == "sync":
        from doc_sync import sync
        sync(p,digest(p))
    elif action == "approve-script":
        approve(p,*args)
