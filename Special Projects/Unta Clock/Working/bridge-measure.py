"""Compare colour edges along the normals of the locked Blender projection."""
import json, sys, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

work=Path(__file__).resolve().parent
checks=Path(sys.argv[1])
files=dict(model=work/'bridge-polished.png',study=checks/'registered.png',final=work/'bridge-final.png')
report={'frame':[1440,720],'projection':'20 px/mm, orthographic, 80 mm from ground, centre (720,360) in image edge coordinates.',
        'crop':'On the 2000 px exported Meridian, x=280, y=640, width=1440, height=720. Scale the 1774 x 887 study to the reference size for comparison.',
        'method':'Distance to strongest colour gradient within 8 px either side of the silhouette, every 3 px on the six straight sides. Rim and cast shadow may also yield maxima. The mesh defines the boundary.',
        'comparisons':{}}
# Arc tangencies from the same 33-degree profile as the native output.
t=np.deg2rad(33)
radius=13.6*np.sin(t)+5.35+10.3*(1-np.sin(t))+4.6
u,v=np.array([70,16])/np.hypot(70,16)
tip=318-radius/u
xs=tip-(70-radius)*v/u
px,py,nx,ny=[],[],[],[]
def add(x,y,a,b):
    px.append(720+2*x);py.append(360+2*y);nx.append(a);ny.append(b)
for d in [-1,1]:
    for x in np.arange(-xs+1,xs-1,1.5):add(x,d*70,0,d)
    for side in [-1,1]:
        for y in np.arange(radius*v+1,70-radius*(1-v)-1,1.5):
            add(side*(318-y*v/u),d*y,side*u,d*v)
q=np.arange(-8,8.01,.25)
def trace(base,normal):
    return np.array(base)[:,None]+np.array(normal)[:,None]*q[None,:]-.5
coords=[trace(py,ny),trace(px,nx)]
for case,file in files.items():
    data=np.asarray(Image.open(file),dtype=float)
    assert data.shape==(720,1440,3)
    samples=np.stack([map_coordinates(data[:,:,c],coords,order=1) for c in range(3)],axis=2)
    dif=np.linalg.norm(samples[:,6:]-samples[:,:-6],axis=2)
    error=np.abs(q[3:-3][dif.argmax(axis=1)])
    rays=json.loads((checks/case/'surface.json').read_text())['sampled']
    for name,r in rays.items():
        assert r['objects']=={('Dial' if name=='support' else 'Platinum'):49}
    report['comparisons'][case]=dict(sha256=hashlib.sha256(file.read_bytes()).hexdigest(),samples=len(px),
        medianPeakOffsetPx=float(np.median(error)),p95PeakOffsetPx=float(np.percentile(error,95)),
        depth=rays,normals=json.loads((checks/case/'estimates.json').read_text())['comparison'])
    print(case,len(px),np.percentile(error,[50,95]),'support/face',rays['support']['blender_z_ratio'],rays['support']['redraw_estimated_z_ratio'])
(work/'bridge-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
