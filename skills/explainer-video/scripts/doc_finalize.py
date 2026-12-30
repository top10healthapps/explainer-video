"""Local DOC delivery after editorial QA. Run without --apply for a dry run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

CHANNEL = Path("/Volumes/Extreme SSD/YOUTUBE/HP CHANNELS/DOC")


def check(ok, message):
    if not ok:
        raise ValueError(str(message))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(4194304), b""):
            h.update(block)
    return h.hexdigest()


def child(base, name):
    rel = Path(name)
    check(not rel.is_absolute() and '..' not in rel.parts and rel.parts, name)
    p = base / rel
    check(p.resolve() == p, f"Indirect path: {p}")
    return p


def loose_sources(channel, root, dst, target, title, manifest):
    """Plan only files attributable to this episode, including older renderers."""
    declared = manifest.get('channel_sources', {})
    check(isinstance(declared, dict), 'Expected channel_sources object')
    plans = {}
    unknown = []
    prefixes = (target.stem.casefold(), dst.name.casefold())
    selected = None
    if (root/'selection.json').is_file() and (root/'concepts.json').is_file():
        choice = json.loads((root/'selection.json').read_text()).get('choice')
        selected = json.loads((root/'concepts.json').read_text()).get(choice)
    for name in declared:
        p = child(channel, name)
        check(p.parent == channel and not name.startswith('.') and p.suffix.lower() != '.mp4', name)
        check(p.is_file() or (dst/name).is_file(), name)
        check(digest(p if p.is_file() else child(dst,name)) == declared[name], name)
    for p in sorted(channel.iterdir()):
        if p.name.startswith('.') or p.is_dir() or p == target:
            continue
        if p.is_symlink() or not p.is_file():
            unknown.append(p.name)
            continue
        if p.suffix.lower() == '.mp4':
            if not re.fullmatch(r'[0-9]+_[a-z0-9-]+\.mp4', p.name):
                unknown.append(p.name)
            continue
        name = p.name.casefold()
        owned = p.name in declared or any(name.startswith(prefix + sep) for prefix in prefixes for sep in ('.','_','-source.'))
        if name.startswith('video-dna-') and name.endswith('.json') and not owned:
            try:
                concept = json.loads(p.read_text())
                raw = json.dumps(concept, sort_keys=True, ensure_ascii=False).encode()
                owned = (isinstance(concept,dict) and (concept.get('title') == title or concept == selected)
                         and p.stem == 'video-dna-' + hashlib.sha256(raw).hexdigest())
            except (ValueError, UnicodeError):
                owned = False
        if not owned:
            unknown.append(p.name)
            continue
        sha = digest(p)
        for base in {root,dst}:
            q = child(base,p.name)
            check(not q.exists() or (q.is_file() and digest(q)==sha), f'Source conflict: {q}')
        plans[p.name] = sha
    return plans, unknown


def archive_sources(channel, dst, plans):
    for name, sha in plans.items():
        p, q = child(channel,name), child(dst,name)
        check(p.is_file() and digest(p)==sha, f'Source changed: {p}')
        if not q.exists():
            with p.open('rb') as src, q.open('xb') as out:
                shutil.copyfileobj(src,out)
            shutil.copystat(p,q)
        check(digest(q)==sha and digest(p)==sha, f'Copy failed: {q}')
        p.unlink()
        check(q.is_file() and not p.exists(), q)


def finalize(project, number, title, master, manifest, apply=False, channel=CHANNEL):
    root = Path(project).resolve(strict=True)
    check(channel.is_dir() and channel.resolve() == channel, channel)
    slug = re.sub('[^a-z0-9]+', '-', title.lower()).strip('-')[:90].strip('-')
    check(number > 0 and slug, "Missing DOC number or slug")
    doc = json.loads((root/'doc.json').read_text())
    expected = doc.get('properties', {}).get('Tiêu đề Video') or doc['title']
    expected = re.sub(r'^DOC\s*\d+\b[\s:–—-]*', '', expected, flags=re.I)
    check(expected.strip() == title.strip(), 'Title does not match doc.json')
    match = re.match(r'^DOC\s*(\d+)\b', doc.get('title',''), re.I)
    if match:
        check(int(match[1]) == number, 'Wrong episode')
    dst = child(channel, f'_rendered_source/DOC{number}-{slug}')
    target = child(channel, f'{number}_{slug}.mp4')
    check(root == dst or (not dst.exists() and root not in dst.parents and dst not in root.parents), dst)
    check(root != channel and (root/'storyboard.json').is_file(), 'Use the episode folder')
    src = child(root, master)
    check(src.suffix.lower()=='.mp4' and 'preview' not in src.name.lower(), src)
    plans, unknown = loose_sources(channel,root,dst,target,title,manifest)
    if not src.exists() and root == dst and target.is_file():
        receipt = json.loads((root/'_doc_delivery.json').read_text())
        check(receipt['sha256']==digest(target), 'Changed master')
        print(json.dumps(dict(already_archived=str(target),channel_sources=plans,unassigned=unknown)))
        if apply and plans:
            archive_sources(channel,dst,plans)
            receipt.setdefault('channel_sources',{}).update(plans)
            receipt['unassigned'] = unknown
            (root/'_doc_delivery.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False))
        return
    streams = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',src]))['streams']
    check({'video','audio'} <= {s['codec_type'] for s in streams}, 'Incomplete master')
    sha = digest(src)
    for other in channel.glob(f'{number}_*.mp4'):
        check(other == target, f'Conflicting title: {other}')
    prior = child(root, '_doc_delivery.json')
    if target.exists() and digest(target)!=sha:
        check(root==dst and prior.exists() and json.loads(prior.read_text())['sha256']==digest(target),
              'Unverified previous master')
    check(isinstance(manifest['keep'], list) and manifest['keep'], 'Missing inventory')
    keep = {child(root,n) for n in manifest['keep']}
    # Also protect direct dependencies of every declared ffconcat timeline.
    import shlex
    for listing in list(keep):
        if listing.suffix.lower() not in ('.txt','.ffconcat'): continue
        for line in listing.read_text().splitlines():
            if not line.strip().startswith('file '): continue
            args=shlex.split(line)
            if len(args)!=2: continue
            segment=(listing.parent/args[1]).resolve()
            check(segment.is_file(), segment)
            if root in segment.parents: keep.add(segment)
    for name in ('narration.wav','narration-dry.wav'):
        if (root/name).is_file(): keep.add(root/name)
    check(keep and all(p.is_file() for p in keep) and src not in keep,'Check active source inventory')
    remove = {}
    for name, kind in manifest['generated'].items():
        p = child(root,name)
        check(kind in ('cache','render','old-master') and p.suffix.lower() in
              ('.mp4','.mov','.pyc','.tmp','.jpg','.png','.webp','.wav'),p)
        check(p.is_file() and p not in keep and p!=src,p)
        check(not set(p.relative_to(root).parts[:-1]).intersection(
            {'raw','originals','photos','sheets','depth','media','titles','assets','maps'}), p)
        remove[p]=kind
    downloads = []
    for name, original in manifest.get('downloads',{}).items():
        p = child(Path.home()/'Downloads', name)
        q = child(root,original)
        check(p.parent==Path.home()/'Downloads' and p.suffix.lower()=='.mp4' and
              q in keep and p!=q and digest(p)==digest(q),p)
        downloads.append((p,q))
    for p in root.rglob('*'):
        if p.is_symlink():
            check(p.resolve() not in remove and p.resolve()!=src, f'Repoint link first: {p}')
        elif p.is_file() and p!=src and p.suffix.lower()=='.mp4' and p.stat().st_size==src.stat().st_size and digest(p)==sha:
            check(p not in keep,p)
            remove[p]='duplicate-master'
        elif p.is_file() and '__pycache__' in p.parts and p.suffix=='.pyc' and p not in keep:
            remove[p]='cache'
    check(not set(plans).intersection(str(p.relative_to(root)) for p in remove), 'Source marked for cleanup')
    report = dict(channel_sources=plans, unassigned=unknown, mp4=str(target), project=str(dst), sha256=sha,
                  removed={str(p.relative_to(root)):k for p,k in remove.items()},
                  downloads=[p.name for p,q in downloads])
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if not apply:
        return
    dst.parent.mkdir(exist_ok=True)
    if root!=dst:
        if root.stat().st_dev == channel.stat().st_dev:
            root.rename(dst)
        else:
            # Keep the original on the other volume. Never prune an unverified copy.
            shutil.copytree(root,dst,symlinks=True)
            for p in root.rglob('*'):
                if p.is_file() and not p.is_symlink():
                    check(digest(p)==digest(dst/p.relative_to(root)),p)
    master_path = dst/src.relative_to(root)
    check(digest(master_path)==sha,'Master changed')
    if not target.exists() or digest(target)!=sha:
        with tempfile.NamedTemporaryFile(dir=channel,delete=False) as f:
            tmp=Path(f.name)
        try:
            shutil.copyfile(master_path,tmp)
            check(digest(tmp)==sha,'Copy failed')
            os.replace(tmp,target)
        finally:
            tmp.unlink(missing_ok=True)
    check(digest(target)==sha,target)
    for p in keep:
        check(child(dst,p.relative_to(root)).is_file(),p)
    archive_sources(channel,dst,plans)
    (dst/'_doc_delivery.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
    for p in remove:
        child(dst,p.relative_to(root)).unlink()
    for p,q in downloads:
        check(digest(p)==digest(child(dst,q.relative_to(root))),p)
        p.unlink()
    master_path.unlink()
    check(all((dst/p.relative_to(root)).is_file() for p in keep), 'Broken dependency after cleanup')
    check(target.is_file() and not master_path.exists(), 'Verify canonical master')
    print('Verified', target, dst)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('project')
    ap.add_argument('number',type=int)
    ap.add_argument('title')
    ap.add_argument('inventory',type=Path)
    ap.add_argument('--master',default='outputs/documentary.mp4')
    ap.add_argument('--apply',action='store_true')
    args=ap.parse_args()
    check(os.path.ismount('/Volumes/Extreme SSD'),'Mount Extreme SSD first')
    finalize(args.project,args.number,args.title,args.master,json.loads(args.inventory.read_text()),args.apply)
