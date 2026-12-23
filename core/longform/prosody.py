"""DOC B. Adjust total silence in milliseconds without retiming speech."""
import re
from doc_voice import CFG, pacing

P = CFG['pausesMs']
SR = CFG['sampleRate']
CONTROL = re.compile(r'\[(pause=\d+|beat|chapter|contrast|question|reveal|slow|rapid|emphasis)\]')
BREAK = re.compile(r'(?<=[.!?])\s+')


def sentences(text):
    last = 0
    for m in BREAK.finditer(text):
        if re.search(r'(?:\b(?:Mr|Ms|Mrs|Dr|St|Prof|vs|e\.g|i\.e)|\b[A-Z]|(?:[A-Za-z]\.)+[a-zA-Z])\.$', text[:m.start()]):
            continue
        yield text[last:m.start()]
        last = m.end()
    if text[last:]:
        yield text[last:]


def parse(script):
    rows = []
    for line in script.read_text().splitlines():
        if not line.strip():
            if rows and not rows[-1].get('fixed'):
                rows[-1]['pause'] = max(rows[-1]['pause'],P['paragraph'])
            continue
        pace = 'normal'
        for index, part in enumerate(CONTROL.split(line.strip())):
            if not part.strip():
                continue
            if index % 2:
                if part in ('rapid','slow','emphasis'):
                    pace = {'slow':'history','emphasis':'consequences'}.get(part,part)
                elif part=='reveal' and line.strip().startswith('[reveal]'):
                    pace = 'reveal'
                    if rows:
                        rows[-1].update(pause=P['reveal'],fixed=True)
                elif rows:
                    ms = int(part[6:]) if part.startswith('pause=') else P[part]
                    if not 0<=ms<=5000:
                        raise ValueError('Invalid pause')
                    rows[-1].update(pause=ms,fixed=True)
                continue
            tag = re.match(r'^\[(\w+)\]\s+',part.strip())
            if tag:
                pace = tag[1]
                part = part.strip()[tag.end():]
            if pace not in pacing or '[' in part or ']' in part:
                raise ValueError('Unknown DOC voice cue')
            for sentence in sentences(part.strip()):
                text = ' '.join(sentence.split())
                if len(text)>480:
                    raise ValueError('Split long narration at a natural clause before synthesis')
                kind = ('ellipsis' if text.endswith(('...','…')) else
                        'question' if text.endswith('?') else
                        'exclamation' if text.endswith('!') else
                        'opening' if not rows else 'sentence')
                rows.append(dict(text=text,pace=pace,pause=P[kind]))
        if rows and not rows[-1].get('fixed'):
            rows[-1]['pause']=max(P['line'], rows[-1]['pause'])
    if not rows:
        raise ValueError('Empty narration')
    return rows


def gaps(samples):
    import numpy as np
    block=SR//200
    frames=samples[:len(samples)//block*block].reshape(-1,block)
    silent=np.std(frames,axis=1)<40
    edges=np.flatnonzero(np.diff(np.r_[False,silent,False])).reshape(-1,2)
    return [(int(i)*5,int(j)*5) for i,j in edges if j-i>=8]


def plan(rows, dry):
    """Locate sentence joins and conservative internal punctuation matches."""
    import soundfile as sf
    edits=[]
    with sf.SoundFile(dry) as f:
        def find(lo,hi,at,limit):
            lo=max(0,int(lo)//5*5)
            f.seek(lo*24)
            candidates=[(lo+a,lo+b) for a,b in gaps(f.read(int(hi-lo)*24,dtype='int16'))
                        if min(abs(a+lo-at),abs(b+lo-at),abs((a+b)/2+lo-at))<=limit]
            return min(candidates,key=lambda g:abs(sum(g)/2-at),default=None)
        start=0
        for i,row in enumerate(rows):
            end=row['endFrame']/24
            text=row['text']
            for m in re.finditer(r'[,;:—](?!\d)(?=\s|\w)',text):
                pos=start+(end-start)*m.end()/len(text)
                if min(pos-start,end-pos)<350:
                    continue
                gap=find(max(start+90,pos-500),min(end-90,pos+750),pos,300)
                if gap and gap[1]-gap[0]>=90 and (not edits or gap[0]>edits[-1][1]+10):
                    edits.append((*gap,P[dict(zip(',;:—',('comma','semicolon','colon','dash')))[m[0]]]))
            if i+1<len(rows):
                gap=find(end-450,end+450,end,45)
                if not gap:
                    # No reliable cut inside speech. Insert only at the synthesis join.
                    gap=(end,end)
                if edits and edits[-1][1]>=gap[0]:
                    edits.pop()
                edits.append((*gap,row['pause']))
            start=end
    return edits


def apply(src,dst,edits,rows,limit=None):
    import numpy as np
    import soundfile as sf
    x,sr=sf.read(src,dtype='int16')
    if sr!=SR or x.ndim!=1:
        raise ValueError('Expected 24 kHz mono')
    last=0
    shifts=[]
    with sf.SoundFile(dst,'w',sr,1,subtype='PCM_16') as out:
        for a,b,c in edits:
            mid=round((a+b)*12)
            delta=round((c-b+a)*24)
            if not delta:
                continue
            l,r=mid+min(0,delta//2),mid-min(0,delta//2)
            if l<last+96 or r+96>len(x):
                raise ValueError('Overlapping pause edits')
            x[l-96:l]=(x[l-96:l]*np.linspace(1,0,96)).astype('int16')
            x[r:r+96]=(x[r:r+96]*np.linspace(0,1,96)).astype('int16')
            out.write(x[last:l])
            if delta>0:
                out.write(np.zeros(delta,dtype='int16'))
            last=r
            shifts.append((l,r,delta))
        out.write(x[last:])
        size=out.tell()
        if limit:
            if size>limit:
                if size-limit>len(x)-last or np.any(x[-(size-limit):]):
                    raise ValueError('Audition exceeds 60 seconds. Select a shorter passage.')
                out.truncate(limit)
            elif size<limit:
                out.write(np.zeros(limit-size,dtype='int16'))
    for row in rows:
        t=row['endFrame']
        row['endFrame']=t+sum(d if t>=r else l-t if l<t else 0 for l,r,d in shifts)
    return size
