"""Project every layer in a single Mercator window. No inferred routes."""
import hashlib
from pathlib import Path
import terrain

MODES = ('overview','region','locator','tracking','comparison','infrastructure','urban','topographic')


def select(r):
    if r.get('mapMode'):
        return r['mapMode']
    for k, mode in [('alternative','comparison'), ('sections','infrastructure'),
                    ('sites','urban'), ('boundary','region')]:
        if r.get(k):
            return mode
    if r.get('mapPurpose') in ('overview','topographic'):
        return r['mapPurpose']
    if r.get('mapPurpose') == 'location':
        return 'locator'
    return 'tracking'


def prepare(r, folder, root, portrait):
    mode = select(r)
    if mode not in MODES:
        raise ValueError('Unknown map mode')
    geo = r['geoPoints']
    sites = r.get('sites', [])
    layers = [geo, r.get('boundary', []), r.get('alternative', []), [s['point'] for s in sites]]
    required = {'region':(1,3), 'comparison':(2,2), 'urban':(3,1)}
    if mode in required:
        i,n = required[mode]
        if len(layers[i]) < n:
            raise ValueError('Missing geography for '+mode)
    if mode == 'comparison' and (layers[2][0]!=geo[0] or layers[2][-1]!=geo[-1]):
        raise ValueError('Comparison must share endpoints')
    if mode=='infrastructure' and (len(r.get('sections',[]))!=len(geo)-1 or
                                   any(k not in ('existing','proposed','water','rail') for k in r['sections'])):
        raise ValueError('Supply one status per leg')
    if (mode in ('comparison','tracking','infrastructure') and len(geo)<2) or (mode=='locator' and len(geo)!=1):
        raise ValueError('Check waypoint count')
    if not geo or (len(geo)==1 and r.get('kind')!='map'):
        raise ValueError('Use a map with a named anchor for single-point geography')
    r.pop('routePoints' if len(geo)==1 else 'locationPoint',None)
    if len(geo)>1 and r.get('routeType','schematic')=='verified' and not r.get('routeSource'):
        raise ValueError('Verified routes require source')
    points,win = terrain.projection(sum(layers,[]),portrait)
    projected=[]
    for layer in layers:
        projected.append(points[:len(layer)])
        points=points[len(layer):]
    r.update(mapMode=mode, mapPurpose='location' if len(geo)==1 else 'journey',
             overlays=dict(boundary=projected[1], alternative=projected[2],
                           sites=[[p,s['label']] for p,s in zip(projected[3],sites)]))
    if len(geo)==1:
        r['locationPoint']=projected[0][0]
    else:
        r['routePoints']=projected[0]
    if not r.get('imagery'):
        if mode in ('urban','overview'):
            raise ValueError('Supply licensed imagery XYZ tiles for '+mode)
        terrain.prepare(r,folder,root,portrait,projected[0],win)
        return
    from PIL import Image
    z,left,top,w,h=win
    source=r['imagery']
    if not source.get('credit') or not source.get('license'):
        raise ValueError('Missing imagery credit or license')
    base=Image.new('RGB',(w,h))
    for x in range(left//256,(left+w-1)//256+1):
        for y in range(top//256,(top+h-1)//256+1):
            path=folder/source['tiles']/str(z)/str(x%2**z)/(str(y)+'.png')
            with Image.open(path) as tile:
                if tile.size!=(256,256):
                    raise ValueError('Expected 256 px XYZ tiles')
                base.paste(tile,(256*x-left,256*y-top))
    dest=Path('visual-v4')/('sat-'+hashlib.sha256(base.tobytes()).hexdigest()[:20]+'.png')
    (folder/dest).parent.mkdir(parents=True,exist_ok=True)
    base.save(folder/dest)
    r.update(terrainFile=str(dest),terrainSource=source['credit'],projection='Web Mercator',terrainZoom=z)
