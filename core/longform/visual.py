"""Visual Engine v4. Shared profiles are data, never executable SSD code."""
from pathlib import Path
import json
import hashlib
import os
import re
import subprocess
import tempfile
import terrain
import map_v5

from settings import ROOT, STYLE, read, footage, RELEASE

LOCAL_NODE = ROOT/'.venv/bin/node'
NODE = os.getenv('EXPLAINER_NODE',str(LOCAL_NODE) if LOCAL_NODE.is_file() else 'node')
ENGINE = ROOT / 'core/visual'
CAT = read(ENGINE/'catalog.json')
LIB = Path(footage['root']).parent/'3D-LIBRARY'
KINDS = {'simulation', 'route', 'map', 'globe'}
CAMERAS = ['orbit', 'approach', 'overhead', 'track']
LIGHTS = ['day', 'dawn', 'sunset', 'night']


def model(text):
    for name, (_, pattern, _) in CAT.items():
        if re.search(r'\b(?:'+pattern+r')(?:s|es)?\b', text, re.I):
            return name


def design(row, beat, index):
    for key in ('mapMode','boundary','alternative','sites','sections','imagery','routeType','routeSource','model','lighting','camera','setting','origin','destination','routePoints',
                'routeTimes','mapPurpose','terrainSource','terrainFile','spotlightTarget',
                'locationPoint','geoPoints','weather','environmentFile','visualMode','visualReference','cameraLocked','reuseReason'):
        if key in beat:
            row[key] = beat[key]
    if row['kind'] not in KINDS:
        return
    text = ' '.join(str(row.get(k,'')) for k in ('subject','action','text'))
    if row['kind']=='simulation':
        name = row.get('model') or model(str(row.get('subject',''))) or model(text)
        if name not in CAT:
            row['visualStatus'] = 'needs-specific-model'
            return
        row.update(model=name, styleReference=CAT[name][0])
        row.setdefault('setting',name)
        row.setdefault('camera',CAMERAS[index % len(CAMERAS)])
        row.setdefault('lighting',next((s for s in LIGHTS[1:] if s in text.lower()),'day'))
    elif row['kind']=='map':
        row.setdefault('mapPurpose','location')
    else:
        row.setdefault('mapPurpose','journey')
    row.setdefault('visualMode','auto')
    row['engineVersion']=RELEASE['visualEngine']


def install():
    root=Path(os.getenv('EXPLAINER_3D_ROOT',str(LIB))).expanduser().resolve()
    if root.parts[1:2]==('Volumes',) and (len(root.parts)<4 or not Path(*root.parts[:3]).is_mount()):
        raise ValueError('Connect the 3D library volume')
    root.mkdir(parents=True,exist_ok=True)
    # Install portable parameterized geometry once. Never overwrite customized assets.
    subprocess.run([NODE,str(ENGINE/'seed.mjs'),str(root)],check=True)
    return root


def validate_map(r):
    if not r.get('terrainSource') or not r.get('terrainFile'):
        raise ValueError('Provide a sourced terrainFile and terrainSource')
    if r['kind']=='map' and r.get('mapPurpose')=='location':
        pts=[r.get('locationPoint')]
        if not r.get('spotlightTarget'):
            raise ValueError('Missing location label')
    else:
        pts=r.get('routePoints',[])
        if len(pts)<2 or pts[0]==pts[-1] or not all(r.get(k) for k in ('origin','destination')):
            raise ValueError('Need distinct projected endpoints and names')
        times=r.get('routeTimes')
        if times is not None and (len(times)!=len(pts) or times[0]<0 or
                times[-1]>r['end']-r['start'] or any(a>=b for a,b in zip(times,times[1:]))):
            raise ValueError('Route cues must increase inside the narration interval')
    if not all(isinstance(p,list) and len(p)==2 and all(isinstance(x,(float,int)) and .04<=x<=.96 for x in p) for p in pts):
        raise ValueError('Reproject points within safe margins')


def local_file(folder, value):
    f=(folder/value).resolve()
    if folder.resolve() not in f.parents or not f.is_file():
        raise ValueError('Missing project asset: '+str(value))
    return f


def save(path, doc):
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:
        json.dump(doc,f,indent=2,ensure_ascii=False)
    os.replace(f.name,path)


def render(folder, portrait=False):
    board=folder/'storyboard.json'
    rows=read(board)
    root=None
    out=folder/'visual-v4'
    dependencies=[ENGINE/'map-v5.mjs',ENGINE/'scenes.mjs', ENGINE/'render.mjs',
                  ROOT/'styles/spotlight-map-flyover/demo/index.html',
                  ROOT/'styles'/STYLE/'templates/reference-scene.mjs',
                  ROOT/'styles'/STYLE/'templates/course.mjs']
    build=hashlib.sha256(b''.join(p.read_bytes() for p in dependencies)).hexdigest()
    seen=set()
    errors=[]
    for ix,r in enumerate(rows):
        if r.get('kind') not in KINDS or r.get('visualMode')=='manual':
            continue
        if r.get('file') and not r.get('visualKey'):
            continue  # Preserve hand-authored footage.
        design(r,dict(r),ix)
        try:
            if r['kind'] in ('map','globe','route') and not (r.get('mapEngine')=='5.0' and r.get('visualKey')):
                raise ValueError('Map Engine v5 is retired. Author this shot from a repo map style: '
                                 'set mapStyle, sceneSource and visualMode manual')
            if r['kind'] in ('map','globe','route') and r.get('geoPoints'):
                root=root or install()
                map_v5.prepare(r,folder,root,portrait)
            spec={k:r[k] for k in ('kind','model','subject','action','setting','camera','lighting','text',
                'origin','destination','routePoints','routeTimes','locationPoint','spotlightTarget',
                'mapMode','overlays','sections','routeType','routeSource','weather','start','end','terrainSource','mapPurpose') if k in r}
            spec.update(portrait=portrait,version=4,build=build)
            if r['kind']=='simulation':
                if r.get('model') not in CAT:
                    raise ValueError('No supported model for this subject. Select a model or author a custom scene')
                if not root:
                    root=install()
                name=r['model']
                refdir=root/'References'
                refdir.mkdir(exist_ok=True)
                reference=refdir/('portrait.png' if portrait else 'landscape.png')
                if not reference.exists():
                    subprocess.run([NODE,str(ENGINE/'benchmark.mjs'),str(reference),
                                    '9:16' if portrait else '16:9'],check=True)
                spec['demoFrame']=str(reference)
                spec['demoSHA']=hashlib.sha256(reference.read_bytes()).hexdigest()
                spec['asset']=read(root/name/'model-v4.json')
                spec['materials']=read(root/'Materials'/'presets-v4.json')
                spec['lights']=read(root/'Lighting'/'presets-v4.json')
                ref=ROOT/'styles'/CAT[name][0]/'demo/index.html'
                spec['referenceSHA']=hashlib.sha256(ref.read_bytes()).hexdigest()
                if r['camera'] not in CAMERAS or r['lighting'] not in LIGHTS:
                    raise ValueError('Unknown camera or lighting preset')
                key=(name,r['camera'],r['lighting'])
                if key in seen and not r.get('reuseReason'):
                    options=[c for c in CAMERAS if (name,c,r['lighting']) not in seen]
                    if not options or r.get('approved') or r.get('cameraLocked'):
                        raise ValueError('Repeated staging. Change the shot or document the callback')
                    r['camera']=spec['camera']=options[0]
                    key=(name,options[0],r['lighting'])
                seen.add(key)
            else:
                if not r.get('geoPoints'):
                    raise ValueError('Map v5 requires WGS84 geoPoints')
                spec.update(version=5)
                r['mapEngine']=RELEASE['mapEngine']
                validate_map(r)
            for k in ('terrainFile','environmentFile','visualReference'):
                if r.get(k):
                    f=local_file(folder,r[k])
                    spec[k]=str(f)
                    spec[k+'SHA']=hashlib.sha256(f.read_bytes()).hexdigest()
            digest=hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:20]
            base=out/digest
            target=base.with_suffix('.mp4')
            if (r.get('visualKey')==digest and target.is_file()
                    and r.get('file')==str(target.relative_to(folder))
                    and r.get('renderSHA')==hashlib.sha256(target.read_bytes()).hexdigest()):
                continue
            out.mkdir(exist_ok=True)
            save(base.with_suffix('.json'),spec)
            subprocess.run([NODE,str(ENGINE/'render.mjs'),str(base)],check=True)
            report=read(base.with_suffix('.qa.json'))
            r.update(file=str(target.relative_to(folder)),visualKey=digest,visualStatus='review',
                     visualQA=report,renderSHA=hashlib.sha256(target.read_bytes()).hexdigest(),approved=False,nativeFps=30,offset=0)
            if r['kind']=='simulation':
                r.update(supersample=1.5,sceneSource=str(base.relative_to(folder))+'.html')
            else:
                r.update(routeVisible=report['course'])
            save(board,rows)
        except (KeyError, ValueError, TypeError, OSError, subprocess.CalledProcessError) as exc:
            r.update(visualStatus='needs-review',approved=False)
            save(board,rows)
            errors.append(f"Shot {r['id']}: {exc}")
    if errors:
        raise ValueError(errors)
