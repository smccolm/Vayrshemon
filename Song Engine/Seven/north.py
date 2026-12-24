"""Rô’thür. Ten separately projected northern sky figures above one audio horizon.
See sky_catalog.py and D3-Celestial-LICENSE.txt for the stellar measurements.
"""
from math import pi,cos,sin
import numpy as np
import cv2
from scipy import ndimage
from session import read,D
from movements import W,H,glow

# HIP numbers in drawing order. Each figure has its own orientation and angular
# scale. Each entire figure is projected before rotation. No point is stretched.
GROUPS=[
    ('Cas',105,50,153,74,-14,[[8886,6686,4427,3179,746]]),
    ('Cyg',297,53,153,78,39,[[104732,102488,100453,97165,95853],[102098,100453,98110,95947]]),
    ('Lyr',447,55,93,69,28,[[91262,91926,91971,91262],[91971,92791,93194,92420,91971]]),
    ('Ori',590,54,140,88,19,[[24436,25930,25336,26207,27989,26727,27366],[25336,27989],[26727,26311,25930]]),
    ('Gem',743,55,139,80,-33,[[29655,30343,32246,34693,36850],[37826,36962,35550,34088,31681,32362],[34693,36962],[35550,35350]]),
    ('Leo',945,53,189,78,5,[[49669,49583,50583,54872,57632,54879,49669],[50583,50335,48455,47908],[54872,54879]]),
    ('CrB',1146,48,131,68,-13,[[76127,75695,76267,76952,77512,78159,78493]]),
    ('Del',1273,55,94,71,-20,[[101421,101769,101958,102531,102281,101769]]),
    ('UMa',1459,52,203,79,0,[[59774,54061,53910,58001,59774,62956,65378,67301]]),
    ('UMi',1708,53,199,74,0,[[77055,79822,75097,72607,77055,82080,85822,11767]])
]
def project(name,cx,cy,width,height,angle,chains,catalog):
    ids=list(dict.fromkeys(i for line in chains for i in line))
    ra,dec,mag,bv=np.array([catalog[str(i)]for i in ids]).T
    ra,dec=np.radians([ra,dec])
    vec=np.array([np.cos(ra)*np.cos(dec),np.sin(ra)*np.cos(dec),np.sin(dec)]).T
    unit=lambda v:v/np.linalg.norm(v)
    normal=unit(vec.mean(axis=0))
    west=unit(np.cross(normal,[0.,0.,1.]))
    down=np.cross(normal,west)
    pts=vec@np.stack([west,down],axis=1)/(vec@normal)[:,None]
    if name in ('UMi','UMa'):
        ref=11767 if name=='UMi' else 54061
        p=pts[ids.index(ref)]-pts[ids.index(75097 if name=='UMi' else 67301)]
        angle=(-8 if name=='UMi' else 12)-np.degrees(np.arctan2(p[1],p[0]))
    a=np.radians(angle)
    pts=pts@np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])
    pts-=.5*(pts.max(axis=0)+pts.min(axis=0))
    pts*=min([width,height]/np.ptp(pts,axis=0))
    pts+=np.array([cx,cy])
    if name=='UMi':pts[:,0]+=W-1-pts[ids.index(11767),0]
    return {i:(pos,float(m),float(c))for i,pos,m,c in zip(ids,pts,mag,bv)}

def nebula(rng,x,y):
    # Nested luminous clouds interleaved with a dark dust lane.
    def noise(period):
        g=rng.normal(0.,1.,(max(2,int(148/period)),int(W/period))).astype('f')
        return cv2.resize(g,(W,148),interpolation=cv2.INTER_CUBIC)
    clouds=sum(s*noise(w)for w,s in [(95,.44),(51,.32),(22,.22),(11,.18),(5,.13),(2,.07)])
    ridge=56+38*np.cos(x/165)+11*np.sin(x/84)
    offset=y-ridge+clouds*12
    density=np.exp(-(offset/34)**2)*np.maximum(0,1.13+clouds)
    dust=np.exp(-((offset+noise(29)*6)/8)**2)
    col=np.zeros((148,W,3),'f')+[5,10,28]
    col+=np.exp(-((y-125)/50)**2)[:,:,None]*[9,17,35]
    col+=(density*(1-.67*dust))[:,:,None]*[16,21,41]
    col+=(density*np.maximum(.0,clouds+.2))[:,:,None]*[11,4,5]
    # Tiny unresolved lights in the star clouds, deliberately subordinate to
    # the chart stars. Nothing here is linked to another random point.
    specks=(rng.random(x.shape)<(.006+density*.046))*rng.random(x.shape)**2
    col+=specks[:,:,None]*[95,104,118]
    for _ in range(990):
        u=int(rng.integers(3,W-3));v=int(rng.integers(3,130))
        val=.11+.71*rng.random()**4
        col[v-1:v+2,u-1:u+2]+=np.array([[.04,.21,.04],[.21,1,.21],[.04,.21,.04]])[:,:,None]*[164,188,220]*val
    return col

def horizon(col,p,r,y):
    # Carry amplitude on a thin broken edge of light at the bottom of the sky.
    # The faint underside below it follows the same signal. Keep the sky open.
    amp=9*p+14*r
    dist=np.abs(y-124.)
    light=np.exp(-dist/12)*(.2+r)*.48
    edge=np.clip((amp-dist+1.2)*.6,0,1)
    bright=np.exp(-((dist-amp)*.93)**2)
    body=np.maximum(0,1-dist/np.maximum(amp,1))
    col+=light[:,:,None]*[57,102,159]
    col+=edge[:,:,None]*(.29+.50*body[:,:,None])*[53,96,138]
    col+=bright[:,:,None]*(.38+.62*p[None,:,None])*[112,168,210]
    col+=np.exp(-(dist/1.7)**2)[:,:,None]*[50,65,74]*(r[None,:,None]+.12)
    col*=1-.38*np.clip((y-128)/20,0,1)[:,:,None]
    return col

def fixed_star(col,u,v,m,bv):
    # Magnitude controls core width and bloom. B-V tints the light around it.
    strength=float(np.clip((5.1-m)/4.65,.16,1))
    warm=np.clip((bv+.1)/1.75,0,1)
    hue=(1-warm)*np.array([.50,.73,1])+warm*np.array([1,.68,.36])
    l=max(0,round(u)-24);r=min(W,round(u)+25)
    a=max(0,round(v)-24);b=min(148,round(v)+25)
    dy,dx=np.mgrid[a:b,l:r];dx=dx-u;dy=dy-v
    rad=dy**2+dx**2
    halo=114*np.exp(-rad/18)+52*np.exp(-rad/109)
    flare=np.exp(-rad/99)*(np.exp(-(dx/.56)**2)+np.exp(-(dy/.56)**2))
    core=np.exp(-rad/(1.11+strength*1.41)**2)
    col[a:b,l:r]+=(halo*strength+flare*(138*strength**2))[:,:,None]*hue
    col[a:b,l:r]+=core[:,:,None]*(1.08+.59*strength)*(.55+.45*hue)*255
    return tuple((134*hue+121).astype(int).tolist())

class North:
    def __init__(self,me,s,spectrum):
        self.duration=s['length']
        self.bass=ndimage.gaussian_filter1d(me.basebass,3.2)
        self.air=ndimage.gaussian_filter1d(me.energy,3.)
        self.centroid=me.centroid
        self.groups=[]
        cat=read(D/'north.json')
        y,x=np.mgrid[:148,:W]
        sky=horizon(nebula(np.random.default_rng(4427),x,y),me.p,me.r,y)
        lines=np.zeros((148*3,W*3),'uint8')
        for name,u,v,w,h,theta,chains in GROUPS:
            stars=project(name,u,v,w,h,theta,chains,cat)
            nodes=[]
            for links in chains:
                for i,j in zip(links,links[1:]):
                    p=stars[i][0];q=stars[j][0]
                    d=(q-p)/np.linalg.norm(q-p)
                    cv2.line(lines,tuple(np.rint(3*(p+d*3)).astype(int)),tuple(np.rint(3*(q-d*3)).astype(int)),210,2,cv2.LINE_AA)
            for i,((a,b),m,bv) in stars.items():
                c=fixed_star(sky,a,b,m,bv)
                nodes.append((float(a)+32,float(b),c,i%19))
                if i==11767:self.pole=float(b)
            self.groups.append((u+32,w,nodes))
        weight=cv2.resize(lines,(W,148),interpolation=cv2.INTER_AREA)/255.
        sky+=weight[:,:,None]*[138,154,178]
        top=np.clip(sky,0,255).astype('uint8')
        self.base=np.zeros((H,W+64,3),'uint8')
        self.base[:]=me.pal[0]
        self.base[:148,32:-32]=top
        # Leave a narrow ice-blue sheen across elapsed audio only.
        self.wake=(np.exp(-((y-124)/14)**2)[:,:,None]*(.22+me.r[None,:,None])*[30,34,26]).astype('uint8')
        self.base[148:,32:-32]=cv2.convertScaleAbs(spectrum,alpha=.80)
        self.lit=cv2.addWeighted(spectrum,1,cv2.GaussianBlur(spectrum,(9,9),2),.09,0)
        self.light=cv2.subtract(self.lit,self.base[148:,32:-32])
        self.ramp=np.linspace(1,0,81,dtype='f')[None,:,None]
        for j in range(32):
            f=(1-j/32)**2
            for a,b in [(31-j,32),(W+32+j,W+31)]:
                self.base[:,a]=self.base[:,b]*f+np.array(me.pal[0])*(1-f)
                # Complete Polaris in the margin rather than smearing its core.
                edge=W-1-j if a>W else j
                self.base[:148,a]=top[:,edge]*f+np.array(me.pal[0])*(1-f)
        # Fill the margin with sky, including the halo of the terminal star.
        ext=np.zeros((148,65,3),'f')
        fixed_star(ext,32,self.pole,2.,.6)
        background=ndimage.gaussian_filter1d(np.median(top[:,W-33:W-5],axis=1),4,axis=0)
        mix=np.clip((113-np.arange(148))/28,0,1)[:,None,None]
        edge=self.base[:148,W+32:]
        haze=np.linspace(1,0,32)[None,:,None]
        fill=background[:,None,:]*haze+np.array(me.pal[0])*(1-haze)+ext[:,33:]
        edge[:]=np.clip(edge*(1-mix)+mix*fill,0,255).astype('uint8')
        self.rays=np.arange(8)*pi/4
        self.star=np.column_stack([np.cos(self.rays),np.sin(self.rays)])*np.array([1,.159]*4)[:,None]
    def frame(self,t,energy):
        t=min(self.duration,t);f=t/self.duration
        u=(W-1)*f;j=round(u);x=u+32
        # The navigational light clears the chart at the horizon. In the
        # final phrase it approaches the last star of the Little Dipper.
        h=min(1,max(0,(f-.90)*10))
        y=99-6*sin(2*pi*f)+3*sin(7*pi*f)
        y+=(self.pole-y)*h*h*(3-2*h)
        k=min(len(self.air)-1,round(100*t))
        air=float(self.air[k]);bass=float(self.bass[k])
        im=self.base.copy()
        l=max(0,j-40);r=min(W,j+41)
        if j:
            cv2.add(im[:148,32:32+j],self.wake[:,:j],dst=im[:148,32:32+j])
        im[148:,32:32+l]=self.lit[:,:l]
        im[148:,32+l:32+r]+=(self.light[:,l:r]*self.ramp[:,l-j+40:r-j+40]).astype('uint8')
        for center,w,nodes in self.groups:
            reach=(center-x)/(.69*w+16)
            strength=max(0.,1-reach**2)**2
            if strength<.002:continue
            for a,b,hue,seed in nodes:
                fade=.6+.4*cos(seed+1.6*t)
                glow(im,a,b,17,17,hue,(.24+.37*air)*strength*fade)
        # No connecting line, dial, or second marker. The sonogram receives
        # diffuse reflected light, centred on the active frequency bands.
        glow(im,x,self.centroid[j],104,116,(156,154,233),.13+.10*energy)
        glow(im,x,self.centroid[j],52,96,(255,163,74),.30+.24*bass)
        glow(im,x,y,103,66,(255,143,57),.13+.06*air)
        glow(im,x,y,48,45,(255,148,56),.53+.12*bass)
        glow(im,x,y,19,19,(255,204,108),.92)
        rad=14+5.5*bass+2.1*air
        core=(self.star*[rad*1.23,rad]+[x,y])*256
        cv2.fillPoly(im,[np.int32(np.rint(core))],(255,254,224),cv2.LINE_AA,8)
        return im
