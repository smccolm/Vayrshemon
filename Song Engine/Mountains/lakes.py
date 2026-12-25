"""Build sampled terrain for the three perspective lakes. Units are metres."""
from pathlib import Path
from functools import lru_cache
from math import cos,radians
import cv2, numpy as np
from elevations import tile
ROOT=Path(__file__).resolve().parent
TMP=ROOT.parents[1]/'.local/Mountains-25/cg'
TMP.mkdir(parents=True,exist_ok=True)
F=1580.
horizon=439
# lat, lon, yaw clockwise from north, camera range, nominal lake altitude, peak abscissa
views=[
 (48.7286,-113.6500,253,8750,1450,555),
 (45.9764,7.6585,202,9430,2000,437),
 (43.7411,-110.8025,270,10600,2025,617)]
@lru_cache
def landscape(k):
    if k==1:return np.vstack((tile('N46E007')[:-1],tile('N45E007'))),47.,7.
    return (tile('N48W114'),49.,-114.) if k==0 else (tile('N43W111'),44.,-111.)
def heights(k,v,x,y):
    src,n,w=landscape(k)
    lat,lon,yaw,r,water,px=v
    a=radians(yaw)
    dd=y-r;dx=x-(px-960)*r/F
    east=dd*np.sin(a)+dx*np.cos(a)
    north=dd*np.cos(a)-dx*np.sin(a)
    longitude=lon+east/(111150*cos(radians(lat)))
    latitude=lat+north/111150
    z=cv2.remap(src,((longitude-w)*3600).astype('f'),((n-latitude)*3600).astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101)
    return z-water
def smooth(v):
    v=np.clip(v,0,1)
    return v*v*(3-2*v)
def profile(k,v,W=630,H=320):
    Y=np.linspace(1600,24800,H,dtype='f')[:,None]
    X=np.linspace(-.635,.635,W,dtype='f')*Y
    z=heights(k,v,X,Y)
    z=z*smooth((Y-.43*v[3])/(.38*v[3]))-12
    return z*F/Y

# Sample increasingly fine geometry towards the camera. Preserve the main
# summit and valley shapes. Subgrid variation breaks the 30 m sample edges.
def generate(k):
    rng=np.random.default_rng(404+k)
    v=views[k]
    r=v[3]
    def rough(frac,shape):
        return cv2.resize(rng.normal(size=(max(2,round(shape[0]*frac)),max(2,round(shape[1]*frac)))).astype('f'),
                          shape[::-1],interpolation=cv2.INTER_CUBIC)
    y=np.geomspace(.418*r,29300.,855)[:,None]
    x=np.linspace(-.717,.717,1761)*y
    z=heights(k,v,x,y)
    g=smooth((y-.43*r)/(.38*r))
    # Cross slopes and ridges run downhill into the same drainage basins.
    # Advect the high frequency component along the elevation gradient.
    X,Y=np.meshgrid(np.arange(z.shape[1],dtype='f'),np.arange(z.shape[0],dtype='f'))
    dy,dx=np.gradient(cv2.GaussianBlur(z,(0,0),2))
    r0=np.hypot(dy,dx)+1.e-3
    stepX=dx/r0;stepY=dy/r0
    rib=rough(.365,x.shape)*.68+rough(.87,x.shape)*.25
    f=rib.copy()
    for j in range(6):
        f=.085*rib+.915*cv2.remap(f,X+stepX,Y+stepY,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    carve=(f-f.mean())/f.std()
    relief=z-cv2.GaussianBlur(z,(0,0),10)
    z=(z+np.clip(relief*.66,-53,67)+rough(.92,x.shape)*.98+carve*5.4)*g-12
    z-=np.maximum(0,y-21500)*.12
    def save(name,x,y,z):
        np.save(TMP/(str(k)+name+'.npy'),np.stack(np.broadcast_arrays(x,y,z),-1).astype('f'))
    # Break up the smooth fronts on steep slopes. Limit displacements to
    # avoid any reversal in projected column or row order.
    offset=rough(.13,x.shape)*1.56+rough(.076,x.shape)*4.3
    x=x+np.clip(offset,-12,12)
    # Fractured beds exposed by erosion. Windward edges erode across the
    # inclined layers. Restrict outcrops to the larger slopes and fade the toe.
    terrain_seed=rng.bit_generator.state
    bedding=(z+.215*x+36*rough(.026,x.shape))/48.
    band=np.tanh(3.4*np.sin(2*np.pi*bedding))
    z+=(band*3.14+3.56*rough(.46,x.shape)+rough(.85,x.shape)*1.72)*g
    save('rock',x,y,z)
    rng.bit_generator.state=terrain_seed
    y=np.geomspace(103,7200,490)[:,None]
    u=np.linspace(-.755,.755,968)[None,:]
    x=u*y
    # Two flanking wooded headlands, a far tree line and low intermediate spurs.
    nx=rough(.007,x.shape)
    crest=119+40*np.sin(9*u+.35*k)+29*nx
    terrain=np.exp(-((np.log(y/(2400+950*np.cos(6*u))))/.44)**2)*crest
    terrain+=np.exp(-((np.log(y/5000))/.34)**2)*(89+44*np.cos(12*u+2*k))
    terrain+=np.exp(-((np.log(y/1320))/.38)**2)*(71+67*np.sin(6*u+1+k))
    terrain+=sum(rough(sc,x.shape)*amp for sc,amp in [(.024,7),(.06,4),(.15,1.5),(.55,.65)])
    z=terrain*y/F*(.76+.12*np.cos(7*u+2*k))-2
    edge=335+92*np.sin(7*u+k*1.7)+37*np.sin(14*u+.56*k)+8*nx
    extra=27*rough(.021,x.shape)
    z+=.06*(y-edge+extra*.27)*np.exp(-((y-278)/155)**2)
    z+=smooth((y-250)/280)*(16+6*np.cos(8*u+k))
    z+=smooth((-u-.39)*7)*11*np.exp(-((y-176)/55)**2)
    z+=smooth((u-.03)*3)*9*np.exp(-((y-193)/46)**2)
    z=np.minimum(z, .10*(y-127+1.7*nx))
    z+=np.where(y<620,rough(.12,x.shape)*.38,0)
    z+=smooth((y-130)/230)*(rough(.286,x.shape)*.083+rough(.69,x.shape)*.029)
    z-=smooth((y-5600)/1600)*570
    save('hill',x,y,z)
    # Tree bases sampled on the identical triangulation.
    yy=rng.uniform(0,len(y)-1,162000);xx=rng.uniform(0,len(u[0])-1,len(yy))
    def val(arr):
        return cv2.remap(np.broadcast_to(arr,z.shape).astype('f'),xx.astype('f').reshape(540,300),yy.astype('f').reshape(540,300),cv2.INTER_LINEAR).ravel()
    tx,ty,tz=map(val,(x,y,z))
    size=np.clip(rng.lognormal(2.605,.35,len(tx)),4.2,22)*(.43+.59*smooth((ty-320)/330))*(.81+.19*np.sin(tx*.015+ty*.02))
    prob=np.clip(.14*ty/245,.05,.84)*(.53+.45*np.cos(tx*.016+ty*.012+np.sin(ty*.031))**2)
    size*=np.clip(.54+.00019*ty,.62,.97)
    keep=(tz>1.1)&(ty<4920)&(rng.random(len(tx))<prob)&(tz/ty<.135)
    if k==1:keep &= tz<295
    xyz=np.stack([tx,ty,tz-np.minimum(size*.076,ty*.0023),size],-1)[keep].astype('f')
    np.save(TMP/(str(k)+'trees.npy'),xyz)
    print('season',k,'trees',len(xyz),'height',z.min(),z.max())
def collect():
    """Check the complete set before updating engine inputs from Cycles."""
    from shutil import copy2
    files=[]
    for k in range(3):
        for stem in ('land','mirror',*(f'wind{i}' for i in range(7))):
            src=TMP/str(k)/(stem+'.png')
            data=cv2.imread(str(src),cv2.IMREAD_UNCHANGED)
            assert data is not None and data.shape==(636,560 if stem.startswith('wind') else 1920,4),src
            files.append((src,ROOT/'Lakes'/str(k)/src.name))
    for src,dest in files:
        dest.parent.mkdir(exist_ok=True,parents=True)
        copy2(src,dest)

if __name__=='__main__':
    import sys
    if '--collect' in sys.argv:collect()
    else:
        for k in range(3):generate(k)
