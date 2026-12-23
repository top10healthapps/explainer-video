"""Render Terrarium relief and project supplied geographic waypoints together."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from math import asinh, radians, tan, pi, log2, floor
import hashlib
import json
import os
import subprocess
import tempfile

SOURCE = "https://registry.opendata.aws/terrain-tiles/"


def projection(points, portrait=False):
    if not points or not all(-180 <= lon <= 180 and abs(lat) <= 85 for lon,lat in points):
        raise ValueError("Expected WGS84 longitude, latitude in Web Mercator range")
    w,h=(1080,1920) if portrait else (1920,1080)
    xy=[]
    for lon,lat in points:
        x=(lon+180)/360
        if xy:
            x+=round(xy[-1][0]-x)
        xy.append((x,(1-asinh(tan(radians(lat)))/pi)/2))
    xx,yy=zip(*xy)
    scale=min(w*.59/max(max(xx)-min(xx),1e-9),h*.51/max(max(yy)-min(yy),1e-9))
    z=max(3,min(14,floor(log2(scale/256))))
    side=256*2**z
    left=round((min(xx)+max(xx))*side/2-w/2)
    top=round((min(yy)+max(yy))*side/2-h/2)
    pts=[[(x*side-left)/w,(y*side-top)/h] for x,y in xy]
    if top<0 or top+h>side or any(not .1<=v<=.9 for p in pts for v in p):
        raise ValueError("Split this route into regional shots")
    return pts,(z,left,top,w,h)


def tile(cache,z,x,y):
    from PIL import Image
    x%=2**z
    file=cache/f"{z}-{x}-{y}.png"
    if not file.is_file():
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
            tmp=Path(f.name)
        try:
            url=f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
            subprocess.run(["curl","-fsSL","--retry","2","--max-time","25",url,"-o",str(tmp)],check=True)
            with Image.open(tmp) as img:
                img.verify()
            tmp.replace(file)
        finally:
            tmp.unlink(missing_ok=True)
    with Image.open(file) as im:
        if im.size!=(256,256):
            raise ValueError("Invalid terrain tile")
        return im.convert("RGB")


def relief(cache,window,out):
    import numpy as np
    from PIL import Image
    z,left,top,w,h=window
    cache.mkdir(exist_ok=True,parents=True)
    coords=[(x,y) for x in range(left//256,(left+w-1)//256+1)
            for y in range(top//256,(top+h-1)//256+1)]
    base=Image.new('RGB',(w,h))
    with ThreadPoolExecutor(max_workers=5) as pool:
        for (x,y),im in zip(coords,pool.map(lambda a:tile(cache,z,*a),coords)):
            base.paste(im,(x*256-left,y*256-top))
    rgb=np.asarray(base,dtype='float32')
    alt=rgb[:,:,0]*256+rgb[:,:,1]+rgb[:,:,2]/256-32768
    water=alt<.5
    dy,dx=np.gradient(alt)
    shade=np.clip(1+(dx+dy)*min(.3,.02*2**(z-10)),.48,1.42)
    relief=np.stack([np.interp(alt,[0,65,250,1600],c) for c in
                     [[32,57,106,176],[76,107,128,164],[71,88,78,138]]],2)
    relief*=shade[:,:,None]
    relief[(alt>4)&(alt%24<.9)]*=1.14
    relief[water]=[7,30,52]
    edge=np.logical_or.reduce([water!=np.roll(water,k,axis=j) for j in (0,1) for k in (-1,1)])
    edge[[0,-1],:]=False
    edge[:,[0,-1]]=False
    from PIL import ImageFilter
    shore=Image.fromarray(edge.astype('uint8')*255)
    halo=np.asarray(shore.filter(ImageFilter.GaussianBlur(6)),dtype=float)
    relief+=halo[:,:,None]*np.array([.3,2.4,3.1])
    relief[edge]=[107,224,235]
    out.parent.mkdir(exist_ok=True,parents=True)
    tmp=out.with_suffix(f".{os.getpid()}.tmp")
    Image.fromarray(np.uint8(np.clip(relief,0,255))).save(tmp,format='PNG')
    tmp.replace(out)


def prepare(row,folder,root,portrait,points=None,window=None):
    if window is None:
        points,window=projection(row["geoPoints"],portrait)
    if row['kind']=='map' and row.get('mapPurpose')=='location':
        if len(points)!=1:
            raise ValueError("Use one waypoint for a locator")
        row['locationPoint']=points[0]
    else:
        row['routePoints']=points
    key=hashlib.sha256(json.dumps([5,window]).encode()).hexdigest()[:20]
    path=Path('visual-v4')/f"terrain-{key}.png"
    if not (folder/path).is_file():
        relief(root/'Natural-Terrain'/'tiles',window,folder/path)
    row.update(terrainFile=str(path),terrainSource=SOURCE,projection='Web Mercator',terrainZoom=window[0])
