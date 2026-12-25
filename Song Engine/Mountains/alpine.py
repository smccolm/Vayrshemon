"""Mountains in three seasons. The sun is the playhead and the lake is the spectrum."""
from pathlib import Path
import sys, math
from math import sin,cos,pi
from types import SimpleNamespace
import cv2
import numpy as np
from PIL import Image, ImageDraw
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/'Source'),str(D.parent/'Seven')]
import render as R
from film import chart,page
from movements import palette,mix,line
from ranges import Range

from sunset import Sunset
from flight import birds
from numba import njit

@njit(cache=True)
def snowfall(area,flakes,t):
    for x,y,size,phase,v in flakes:
        depth=.41+size*.59
        h=(y+t*41*depth*v)%694-29
        w=(x+t*11.4*depth+sin(phase+t*v)*11*depth+sin(.5*t+phase)*22)%1220-32
        if h<-12 or h>648 or w>1152 or w<-12:continue
        alpha=min(.87,.36*size+.29)*(.74+.26*sin(phase+1.7*t))
        if size>1.55:alpha*=1.38/size
        alpha*=min(1.,(1153-w)/238)
        length=size*(1.24+.33*sin(phase+1.61*t))
        for a in range(max(0,int(h-length*2.2)),min(636,int(h+2.2*length)+1)):
            for b in range(max(0,int(w-2.5*size)),min(1170,int(w+2.5*size)+1)):
                weight=alpha*math.exp(-1.12*(((a-h)/length)**2+((b-w-.24*(a-h))/size)**2))
                for c in range(3):
                    q=area[a,b,c]
                    area[a,b,c]=min(255.,q+(244+5*c-q)*weight+.5)


class Lake(Sunset):
    resolution=(636,1920)
    def program(self):
        return super().program().split(b'extern "C"')[0]+(D/'lake.cu').read_bytes()
    def input_data(self,i,work):
        assets=D/'Lakes'/str(i)
        arrays=[]
        for name in ('land','mirror',*('wind'+str(j) for j in range(7))):
            rgba=cv2.imread(str(assets/(name+'.png')),cv2.IMREAD_UNCHANGED)
            assert rgba.shape==(636,560 if name.startswith('wind') else 1920,4)
            arrays.append(cv2.cvtColor(rgba,cv2.COLOR_BGRA2RGBA).ravel())
        self.masks=np.stack([a.reshape(636,560,4)[:,:,3] for a in arrays[2:]])
        return np.concatenate(arrays)

def artwork(i,s,scene):
    # Titles stay in exactly the established positions above the rendered lake.
    k=s['visual']; bg,lo,mid,hi,ink,fire=palette(k)
    im=Image.new('RGBA' if scene is None else 'RGB',(1920,1080))
    d=ImageDraw.Draw(im);m=s['design'];cx=1432
    def text(t,f,size,cy,c):
        size=R.fit(f,size,t,844)
        l,u,r,b=R.font(f,size).getbbox(t)
        R.centered(d,cx-round((r-l)/2),cy,t,f,size,c)
    text('  '.join(m['artist'].upper()),'segoeuib',22,541,ink)
    for a in [-1,1]:
        x=cx+117*a
        d.line((x,541,x+a*177,541),fill=mix(mid,ink,.47),width=1)
        R.star(d,x+a*187,541,6,fire)
    text(m['scriptTitle'],'native',130,663,fire)
    text(m['title'],'georgia',78,795,R.pale)
    text(m.get('subtitle',''),'georgiai',37,892,ink)
    text('  '.join(m['language'].upper()),'seguisb',16,987,hi)
    return im

class Alpine(R.Film):
    def __init__(self,s,work):
        self.k=s['visual']
        super().__init__(0,s,work,theme=SimpleNamespace(chart=chart,page=page,tracker=Range,art=artwork))
        self.lake=Lake(self.k-10,s)
        # Get true anti-aliased coverage by drawing the glyphs over transparency.
        a=np.array(artwork(0,s,None).convert('RGBA'))[444:,985:]
        self.transmission=np.repeat(255-a[:,:,3:],3,axis=2)
        self.letters=cv2.multiply(a[:,:,:3],255-self.transmission,scale=1/255)
        self.pal=palette(self.k)
        rng=np.random.default_rng(443)
        # Three falling layers, each with its own shutter length and focus.
        self.snow=np.vstack([np.column_stack([rng.uniform(0,1220,n),rng.uniform(0,694,n),
                           rng.uniform(a,b,n),rng.uniform(0,6.28,n),rng.uniform(.68,1.24,n)])
                           for a,b,n in [(.44,.88,795),(.91,1.53,281),(1.68,4.7,51)]])
    def close(self):
        self.lake.close()
        super().close()
    def animate(self,area,t,coda):
        birds(area,t,self.k,coda,self.lake.masks)
        if self.k==11:snowfall(area,self.snow,t)
    def compose(self,t):
        rgb=super().compose(t);s=self.s
        bg,lo,mid,hi,ink,fire=self.pal
        fade=R.smooth((s['screenEnd']-t)/.90)
        x=48+round(1823*min(1,t/s['length']))
        rgb[435:440,48:x+1]=np.multiply(fire,fade)
        first,span=R.opening(s)
        if t<first+span or t>=s['outro']:
            end=t>=s['outro']
            card=R.smooth((t-s['outro'])/1.55) if end else 1-R.smooth((t-first)/max(span,.001))
            elapsed=t-s['outro'] if end else t
            area=self.lake.frame(elapsed+(26.7 if end else 0),0.)
            self.animate(area,elapsed,end)
            # Composite onto the pristine first/last lyric sheet to avoid
            # putting a second copy of the lettering under the dissolve.
            u=area[:,985:]
            cv2.add(self.letters,cv2.multiply(u,self.transmission,scale=1/255),dst=u)
            sheet=self.images[-2 if end else 1][444:]
            cv2.addWeighted(area,card*fade,sheet,(1-card)*fade,0,dst=rgb[444:])
        elif self.timeline[1]<=t<s['outro']:
            levels=self.levels[:,min(self.levels.shape[1]-1,round(t*100))]
            for j in range(-15,16):
                h=round(2+17*levels[abs(j)%5]*(1-abs(j)/20));u=960+j*12
                line(rgb,u,1018-h,u,1018+h,fire if not j else hi,6)
        return rgb
