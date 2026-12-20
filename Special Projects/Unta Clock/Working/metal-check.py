"""Compare dial assets at the exact atlas projection used for the orthographic study."""
from pathlib import Path
from PIL import Image
from scipy.ndimage import map_coordinates
import json,numpy as np
shapes=json.load(open('relief.json'))
rays=json.load(open('registered-rays.json'))['sampled']
pts=[]
for i,d in enumerate(shapes):
    n=d['outer']
    x,y,ox,oy=(225+(i%4)*330,231+339*(i//4),134.5,159) if i<12 else (720,1059,63,47.5)
    nodes=(np.array(d['points'][:n])[:,:2]-(ox,oy))*(1.08,-1.08)+(x,y)
    for a,b in zip(nodes,np.roll(nodes,-1,axis=0)):
        length=np.linalg.norm(b-a)
        if length<12:continue
        t=(b-a)/length
        for u in np.arange(5,length-4,6):
            pts.append((a+u*t,[-t[1],t[0]]))
p,j=np.array(pts).transpose(1,0,2)
def score(path):
    rgb=np.array(Image.open(path).convert('RGB'),dtype=float)
    line=np.arange(-9,9.1,.25)
    xy=p[:,None,:]+line[None,:,None]*j[:,None,:]-.5
    v=np.stack([map_coordinates(rgb[:,:,i],np.moveaxis(xy[:,:,::-1],-1,0),order=1) for i in range(3)],axis=-1)
    response=np.linalg.norm(v[:,4:]-v[:,:-4],axis=-1)
    dist=abs(line[2:-2][response.argmax(axis=1)])
    return dict(points=len(p),medianPx=np.median(dist),p95Px=np.percentile(dist,95),withinTwoPx=int((dist<=2).sum()),probe='Strongest local RGB transition across each exterior normal. Includes a projecting gold side and cast shadow.')
report={'closedMeshes':len(shapes),'bevelFacets':sum(d['bevels'] for d in shapes),'control':score('relief-metal.png'),'lightingStudy':score('metal-study.png'),'vectorRelief':score('relief-final.png'),'meshProbes':rays}
print({k:v for k,v in report.items() if k!='meshProbes'})
print([(k,v['objects'],round(v.get('redraw_estimated_z_ratio',-1),4)) for k,v in rays.items()])
Path('metal-test.json').write_text(json.dumps(report,indent=2))
