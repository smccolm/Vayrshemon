"""Locate printed bars on the engraved vocal staves. Match every number to the score clock."""
from pathlib import Path
import json, math
import numpy as np
import pymupdf as pdf

def systems(page):
    # The outside bracket is drawn twice in some GS versions. Use the centre rule.
    shapes=[p['rect'] for p in page.get_drawings()]
    starts={}
    for r in shapes:
        if .15<r.width<.6 and r.height>50 and 69<r.x0<92:
            starts[round(r.y0)]=r
    for r in sorted(starts.values(),key=lambda r:r.y0):
        ends=sorted(set(round(q.x0,1) for q in shapes
                    if abs(q.y0-r.y0-16.8)<.55 and q.width<2 and q.height>24 and q.x0>100))
        if len(ends)>1 and ends[-1]-ends[-2]<5:ends.pop()
        assert ends and 570<ends[-1]<577,(page.number,r,ends)
        num=[int(w[4])for w in page.get_text('words')if w[4].isdigit() and w[0]<85 and abs(w[1]+10.8-r.y0)<3]
        yield r,[r.x0]+ends,(num[0] if num else None)

def empty_row(mask,center,lo,hi):
    lo=max(0,math.ceil(lo*4));hi=min(len(mask),math.floor(hi*4))
    options=np.arange(lo,hi)
    if len(options)==0:return int(round(center*4))
    return int(min(options,key=lambda j:(mask[j],abs(j-center*4))))

def engravings(path,directory,id,bars):
    directory.mkdir(exist_ok=True,parents=True)
    lines=[];bar=0
    with pdf.open(path)as doc:
        for page in doc:
            runs=list(systems(page));assert runs
            pm=page.get_pixmap(matrix=pdf.Matrix(4,4),colorspace=pdf.csGRAY)
            a=np.frombuffer(pm.samples,'u1').reshape(pm.height,pm.width)
            x0,x1=28*4,584*4
            ink=np.sum(a[:,x0:x1]<215,axis=1)
            cuts=[]
            for j,(r,xs,num) in enumerate(runs):
                if not j:
                    cuts.append(empty_row(ink,r.y0-53,r.y0-62,r.y0-40))
                else:
                    prior=runs[j-1][0]
                    cuts.append(empty_row(ink,(prior.y1+r.y0)/2-4,prior.y1+3,r.y0-9))
            cuts.append(empty_row(ink,r.y1+26,r.y1+12,min(786,r.y1+32)))
            for j,(r,xs,num) in enumerate(runs):
                assert num==bar+1 or (not bar and not num),(path.name,page.number+1,num,bar+1)
                assert 0<=ink[cuts[j]]<=8 and ink[cuts[j+1]]<=8,(page.number,j,ink[cuts[j]],ink[cuts[j+1]])
                from PIL import Image
                y0,y1=cuts[j],cuts[j+1]
                img=Image.fromarray(a[y0:y1,x0:x1])
                # Use precisely the same horizontal scale for all systems. Discard excess white
                # margins vertically without altering any glyphs or barlines.
                box=img.point(lambda x:255 if x<225 else 0).getbbox();assert box
                top=max(0,box[1]-12);bottom=min(img.height,box[3]+12)
                img=img.crop((0,top,img.width,bottom))
                f=directory/(id+'-'+str(bar+1).zfill(3)+'.png')
                img.save(f,optimize=True)
                lines.append(dict(first=bar,src='Performances/Notation/'+f.name,
                     x=[round((x*4-x0)/img.width,6)for x in xs],
                     y=[round((y*4-y0-top)/img.height,6)for y in [r.y0,r.y1]],
                     width=img.width,height=img.height,page=page.number+1))
                bar+=len(xs)-1
    assert bar==bars,(bar,bars)
    return lines

def music(config,source,dest,id,song):
    d=json.loads((source/config['score']).read_text(encoding='utf8'))
    g=d['grid'];b=d['bars']
    assert abs(g[-1]-song['length'])<.002 and b[-1]==len(g)-1
    assert all(a<z for a,z in zip(g,g[1:]))
    assert all((z-a)%4==0 and z>a for a,z in zip(b,b[1:]))
    base=config['edition']
    lines=engravings(source/config['systems'],dest/'Performances'/'Notation',id,len(b)-1)
    tones='C D♭ D E♭ E F F♯ G A♭ A B♭ B'.split()
    chords=[[round(g[t],5),tones[p]+dict(major='',minor='m',power='5')[q]]for t,p,q in d['chords']]
    notes=[[round(g[n['t']],5),round(g[n['end']],5),tones[p%12]+str(p//12-1)]
           for n in d['parts'][0] for p in n['p']]
    return dict(lines=lines,bars=[round(g[x],6)for x in b],beats=[round(x,6)for x in g[::4]],
                counts=[(z-a)//4 for a,z in zip(b,b[1:])],chords=chords,notes=notes,
                markers={str(int(t)+1):v for t,v in d['sections'].items()})
