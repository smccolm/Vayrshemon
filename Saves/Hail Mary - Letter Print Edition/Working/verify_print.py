"""Compare the actual PNG with a 600 dpi Poppler proof and inspect ink geometry."""
from PIL import Image
from pathlib import Path
from scipy.ndimage import maximum_filter
from tools import shakespeare_project as sh
from vayrshemon.native_storage import unpack
from tools.editorial_language import ROOT
from PySide6.QtGui import QImage
import numpy as np
import subprocess
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
out=HERE.parent
work=ROOT/'.local/hail-mary'
master=out/'Hail Mary - Print.png'
pdf=out/'Hail Mary - Print.pdf'
native=out/'Hail Mary.vay'
state=unpack(sh.read(native))['state']
receipt=sh.read(out/'edition-manifest.json')
for path,name in [(master,'image'),(pdf,'pdf'),(native,'native')]:
    assert sh.sha(path)==receipt[name+'Sha256']
a=Image.open(master)
assert a.size==(5100,6600) and all(abs(x-600)<.01 for x in a.info['dpi'])
with TemporaryDirectory(dir=work) as tmp:
    subprocess.run(['pdftoppm','-r','600','-gray','-singlefile','-png',str(pdf),str(Path(tmp)/'proof')],check=True)
    b=Image.open(Path(tmp)/'proof.png')
    assert b.size==a.size
    bg=np.array(b.convert('L'))
    b.close()
ink=np.array(a)<160
other=bg<160
stats=dict(imageSha256=sh.sha(master),pdfSha256=sh.sha(pdf),dpi=a.info['dpi'],boundsPixels=a.size,
           minimumBorderWhitePixels=round(34*600/72),lines=[])
edge=stats['minimumBorderWhitePixels']
for img in ink,other:
    assert not any(region.any() for region in (img[:edge], img[-edge:], img[:,:edge], img[:,-edge:]))
for src,dst,name in [(ink,other,'native'),(other,ink,'poppler')]:
    # Allow for separate rasterizers and a one-pixel shift rounding the title.
    missed=src & ~maximum_filter(dst,size=5)
    stats[name]=dict(inkPixels=int(src.sum()),withoutCounterpartWithinTwoPixels=int(missed.sum()))
    assert missed.sum()<src.sum()*.0001
page,=state['printEdition']['pages'].values()
preview=QImage(str(master))
for i,rect in enumerate([page['images'][0]['rect']]+[t['bounds'] for t in page['lines']]):
    x,y,w,h=[int(round(t*600/72)) for t in rect]
    X=x-8
    Y=y-8
    W=w+16
    H=h+16
    def measured(img):
        yy,xx=np.where(img[Y:Y+H,X:X+W])
        return list(map(int,[xx.min()+X,yy.min()+Y,xx.max()+X,yy.max()+Y]))
    bounds=measured(ink)
    proof=measured(other)
    assert max(abs(s-t) for s,t in zip(bounds,proof))<=3
    assert abs((bounds[0]+bounds[2]+1)/2-2550)<=2
    stats['lines'].append(dict(index=i+1,native=bounds,poppler=proof))
    # Small overlapping windows for visual inspection. Never written into the edition.
    if i==8:
        X,W=1150,2800
    for tile,offset in enumerate(range(0,W,1440)):
        assert preview.copy(X+offset,Y,min(1500,W-offset),H).save(str(work/f'check-{i}-{tile}.png'))
for item,x,y,w,h in [('cross',2390,895,320,365),('corner',240,240,230,230)]:
    assert preview.copy(x,y,w,h).save(str(work/f'check-{item}.png'))
print(stats)
for kind,sha in [('letter',sh.sha(native)),('parallel',sh.sha(next((HERE/'Four-column').glob('*.vay'))))]:
    results=list((ROOT/'.local/book-fonts/proofs').glob(sha+'-*.json'))
    if results:
        q=sh.read(results[0])
        assert q['unchanged'] and q['windowsBookFontsMasked'] and all(row['identical'] for row in q['checks'])
        stats[kind+'ReaderWorkbench']=q
        print(kind,len(q['checks']),'Reader and Workbench matches')
sh.write(HERE/'print-checks.json',stats)
