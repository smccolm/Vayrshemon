"""Check the unfilled native contours against chart pixels and the exported face paths."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from xml.etree import ElementTree as ET
from hashlib import sha256
from datetime import date
work=Path(__file__).resolve().parent
out=work.parent
root=work.parents[2]
chart=root/'Inputs/Origins_3_Unta_2.jpg'
font=root/'data/runtime-fonts/Thimfora_79.ttf'
render=np.asarray(Image.open(work/'outline-check.png').convert('L'))<128
src=Image.open(chart)
key=np.asarray(src.crop((235,311,369,2383)).convert('L'))<128
sig=np.asarray(src.crop((3480,0,4200,385)).convert('L'))<128

def trim(a):
    r,c=np.nonzero(a)
    return a[r.min():r.max()+1,c.min():c.max()+1]
def agreement(a,b):
    m,n=np.maximum(a.shape,b.shape)+6
    def layer(ink,y,x):
        sheet=np.zeros((m,n),bool)
        sheet[y:y+len(ink),x:x+ink.shape[1]]=ink
        return sheet
    A=layer(a,3,3)
    def score(B):
        return np.count_nonzero(A&B)/np.count_nonzero(A|B)
    B=max((layer(b,y,x) for x in range(1,6) for y in range(1,6)),key=score)
    error=max(distance_transform_edt(~A)[B].max(),distance_transform_edt(~B)[A].max())
    return dict(inkIoU=round(score(B),5),maxDistancePx=round(float(error),3))
glyphs=[trim(render[385+i*75:385+(i+1)*75,:]) for i in range(12)]
comparisons={}
for i in range(12):
    a=trim(key[round(171*i+38):round(171*i+152)])
    series=[agreement(a,b) for b in glyphs]
    best=np.argmax([v['inkIoU'] for v in series])
    assert best==i,(i,best)
    comparisons['0123456789AB'[i]]=series[i]
comparisons['heading']=agreement(trim(sig),trim(render[:385]))
print(comparisons)
data=json.loads((work/'outlines.js').read_text('utf8').split(' = ')[1].strip(';\n'))
def sha(p):
    return sha256(p.read_bytes()).hexdigest()
report={'date':str(date.today()),'source':str(chart.relative_to(root)),'sourceSHA256':sha(chart),'font':str(font.relative_to(root)),'fontSHA256':sha(font),
        'method':'Binarize original and unfilled render at 128. Align tight boxes to nearest integer pixel within two pixels. For each digit the matching native outline has the best ink intersection over union of the twelve. Compare saved SVG paths with these contours before color infill.',
        'agreement':comparisons,'checks':json.loads((work/'timing.json').read_text()),'files':{}}
for name in ('Porcelain','Meridian'):
    tree=ET.parse(out/(name+'.svg'))
    paths={p.get('d') for p in tree.findall('.//{*}path')}
    assert not tree.findall('.//{*}use') and 'var(' not in (out/(name+'.svg')).read_text('utf8')
    ids=range(12)
    assert all(data['numerals'][i] in paths for i in ids)
    assert not set(data['signature']).intersection(paths)
    if name=='Meridian':
        assert 'unta' not in (out/(name+'.svg')).read_text('utf8').lower()
        assert data['group'] in paths
        counter=tree.find(".//{*}g[@data-counter='day']")
        blue=[p for p in tree.findall('.//{*}path') if p.get('fill','').endswith('-blue)')]
        assert len(blue)==5 and set(blue).issubset(counter.iter())
        assert all(not p.get('fill','').endswith('-inlay)') for p in counter.iter())
    assert '10:07:47' in tree.getroot().get('aria-label')
    png=Image.open(out/(name+'.png'))
    assert png.size==(2000,2000)
    x,y,r,b=png.getbbox()
    assert min(x,y,2000-r,2000-b)>10
    png.load()
for test in ('lunar-check','phase-test','metal-test'):
    if (work/(test+'.json')).exists(): report[test]=json.loads((work/(test+'.json')).read_text())
for path in out.iterdir():
    if path.suffix in ('.html','.png','.svg'):
        report['files'][path.name]=sha(path)
(work/'verification.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
