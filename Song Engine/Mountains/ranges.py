"""Project each mountain atlas panel onto its measured, stationary skyline."""
from pathlib import Path
import json
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from sunset import Sunset

D=Path(__file__).resolve().parent
W,H=1888,148
# Boundaries of fully painted shelves, measured on the supplied RGBA atlas.
SHELVES=((62,276),(348,546),(602,810))

def terrain(k):
    a,b=SHELVES[k]
    tex=cv2.imread(str(D/'ranges.png'),cv2.IMREAD_UNCHANGED)
    assert tex.shape==(812,1937,4)
    knots=np.array(json.loads((D/'ridges.json').read_text('utf8'))[k])
    assert knots.shape==(W+1,)
    border=H-.5-(knots[:-1]+knots[1:])*.5
    shift=(4.,4.,1.)[k]
    u=np.interp(np.arange(W),[0,150,W-151,W-1],[0,150-shift,W-151-shift,W-1])*(tex.shape[1]-1)/(W-1)
    # Only the mesh sets the silhouette. Match each texture column to the
    # interior of the artwork, leaving its semitransparent fringe outside.
    edge=a+(tex[a:b,:,3]>=210).argmax(0)
    top=np.interp(u,np.arange(len(edge)),edge)+.6
    y=np.arange(H)[:,None]-border
    # Let short wavelength registration errors die out over the first few
    # texels. Project the broad faces together so strata stay continuous.
    scale=(1.12,1.13,1.12)[k]
    residual=top-(b-(H-.5-border)*scale)
    fixed=gaussian_filter1d(residual,25)
    detail=residual-fixed
    bias=fixed+detail*np.exp(-np.maximum(y,0)/(8+np.abs(detail)*2))
    v=np.minimum(b,b+scale*(np.arange(H)[:,None]-H+.5)+bias*np.clip(1-y/(H-.5-border),0,1))
    v=np.maximum(v,top)
    texels=cv2.remap(tex,np.broadcast_to(u,v.shape).astype('f'),v.astype('f'),cv2.INTER_LINEAR)
    rgb=texels[:,:,2::-1].astype('f')
    # Let distant mountain faces recede into the sky colour at the horizon.
    mist=np.clip((H-np.arange(H)[:,None])/96,0,1)
    rgb+=((np.array([(162,201,205),(173,193,225),(181,201,209)])[k]-rgb)
          *(.10*mist[:,:,None]))
    return np.dstack((rgb,np.clip(.5+y,0,1))).astype('f')

def envelope(z):
    # Peak and RMS at each exact time bin. Leave the plot gutters alone.
    levels=[]
    for v in (z['peaks'],np.sqrt(z['power'].sum(0))):
        ix=np.arange(1824)*len(v)//1824
        if len(v)>=1824:
            high=np.maximum.reduceat(v,ix)
            mean=np.add.reduceat(v,ix)/np.diff(np.r_[ix,len(v)])
            high=.45*high+.55*mean
        else:high=v[ix]
        levels.append(np.clip(high/max(1.e-8,np.quantile(high,.995)),0,1)**1.6)
    return np.pad(np.stack(levels,axis=1),((32,32),(0,0))).astype('f')

class Range(Sunset):
    def program(self):
        # Share colour, interpolation and noise primitives with the first films.
        return super().program().split(b'extern "C"')[0]+(D/'alpine.cu').read_bytes()
    def input_data(self,i,work):
        z=np.load(work/'0.npz')
        self.mountains=terrain(self.s['visual']-10)
        spec=super().input_data(i,work)[3648:].reshape(160,1824)
        return np.r_[self.mountains.ravel(),np.pad(spec,((0,0),(32,32)),mode='edge').ravel(),
                     envelope(z).ravel()].astype('f')
    def __init__(self,i,s,work):
        super().__init__(i,s,work)
        self.i=s['visual']-10
