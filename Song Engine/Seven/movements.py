"""Seven instruments for the same full-track clock. All drawing uses RGB."""
from session import *
from math import sin,cos,pi,exp,sqrt
from PIL import Image
import cv2
from functools import lru_cache
A=cv2.LINE_AA
tau=2*pi
palettes={
1:'080e27 12244f 44549d 84ccff fff6dc ffbb6e',
2:'181521 342131 a54e47 e99765 fff1ca ffdb71',
3:'091d31 0c3a5c 1982a2 6aedd2 edfeff aefff4',
5:'210f18 482010 aa4314 f5a016 fff5af ffd253',
6:'170e2a 361655 713b9b e279cf ffebfc 74f4e6',
8:'10151d 24384a 536b75 d08d54 ffe1a4 aaeaff',
9:'131621 33232b 885042 c48865 ffedc3 ffcd77'}
def palette(k):return [tuple(bytes.fromhex(u))for u in palettes[k].split()]
def mix(a,b,f):return tuple(round(x+f*(y-x))for x,y in zip(a,b))
def dot(p,x,y,r,c):cv2.circle(p,(round(x),round(y)),max(1,round(r)),c,-1,A)
def arc(p,x,y,r,c,h=1,w=1,a=0,b=360,ang=0):
    cv2.ellipse(p,(round(x),round(y)),(round(r),round(r*h)),ang,a,b,c,w,A)
def line(p,x,y,u,v,c,w=1):cv2.line(p,(round(x),round(y)),(round(u),round(v)),c,w,A)
def path(p,pts,c,w=1,fill=False):
    xy=np.rint(pts).astype('i')
    if fill:cv2.fillPoly(p,[xy],c,A)
    else:cv2.polylines(p,[xy],False,c,w,A)
def star(p,x,y,r,c,k=4,offset=0):
    path(p,[(x+r*(.22 if j%2 else 1)*cos(offset+j*pi/k),y+r*(.22 if j%2 else 1)*sin(offset+j*pi/k))for j in range(2*k)],c,fill=True)
@lru_cache(32)
def kernel(rx,ry,c):
    yy,xx=np.mgrid[-ry:ry+1,-rx:rx+1]
    return (np.maximum(0,np.exp(-3.6*((xx/rx)**2+(yy/ry)**2))-.027)[:,:,None]*c).astype('uint8')
def glow(p,x,y,rx,ry,c,v=1.):
    x,y=round(x),round(y)
    l=max(0,x-rx);r=min(p.shape[1],x+rx+1);t=max(0,y-ry);b=min(p.shape[0],y+ry+1)
    if l>=r or t>=b:return
    a=p[t:b,l:r]
    cv2.addWeighted(a,1,kernel(rx,ry,c)[t-y+ry:b-y+ry,l-x+rx:r-x+rx],v,0,dst=a)
def res(z,cols):
    return cv2.resize(z[None].astype('f'),(cols,1),interpolation=cv2.INTER_AREA)[0]
def unit(z):return np.clip(z/max(1e-7,np.quantile(z,.99)),0,1)
def curve(p,v,c,w=1):
    path(p,np.column_stack((np.arange(len(v)),v)),c,w)
W,H=1824,308
class Movement:
    def __init__(self,i,s,work,audio_path=None):
        self.k=k=s['visual'];self.duration=s['length']
        self.pal=palette(k)
        bg,lo,mid,hi,ink,fire=self.pal
        self.rng=rng=np.random.default_rng(k*123)
        z=np.load(work/'0.npz')
        p=unit(res(z['peaks'],W));r=unit(res(z['power'][0],W)**.5)
        self.p=p;self.r=r
        self.energy=unit(z['band'][4]**.3)
        self.basebass=unit(z['band'][0]**.35)
        sm=ndimage.gaussian_filter1d(p,4)
        self.sm=sm
        attack=np.diff(ndimage.gaussian_filter1d(self.energy,1.3))
        self.hits=signal.find_peaks(attack,distance=22,prominence=.052)[0]*.01
        self.floor,self.cap=(74,234) if k==6 else (148,308)
        a,b=self.floor,self.cap
        spec=cv2.resize(np.array(Image.open(work/'0mix.png'),dtype='f')/255,(W,b-a),interpolation=cv2.INTER_AREA)
        self.spec=spec
        self.centroid=a+ndimage.gaussian_filter1d((spec**3*np.arange(b-a)[:,None]).sum(0)/((spec**3).sum(0)+.0001),4)
        lut=np.column_stack([np.interp(np.linspace(0,1,256),[0,.29,.54,.76,.94,1],v) for v in zip(bg,lo,mid,hi,mix(hi,ink,.8),ink)]).astype('uint8')
        im=np.empty((H,W,3),'uint8')
        im[:]=lut[(np.linspace(.02,.32,H)*255).astype(int)][:,None]
        im[a:b]=lut[np.clip((spec-.09)*301,0,255).astype('uint8')]
        top=im[:a]
        if k==1:
            from north import North
            self.north=North(self,s,im[a:b])
            return
        if k==2:
            for j in range(-9,10):
                curve(top,74+j*6.6*sm+7*np.sin(np.arange(W)*.071+j*.71),ink if j%4==0 else hi)
            for x in range(3,W,6):
                line(top,x,74-63*p[x],x,74+63*p[x],mix(mid,fire,.15 if x%18==3 else .0))
                line(top,x,72-63*p[x],x+2,72-63*p[x],ink,2)
            im[:,::5]=(im[:,::5]*.65+np.array(hi)*.24).astype('uint8')
            im[a::4,1::2]=(im[a::4,1::2]*.72).astype('uint8')
            for y in (142,146,304):curve(im,y+1.9*np.sin(np.arange(W)*.47),fire)
        if k==5:
            xx=np.arange(W)
            for j in range(14):
                curve(top,73+51*sm*np.sin(.06*xx+j*.14)+11*np.cos(.123*xx+j*.46),hi if j%4 else ink)
            for x in range(0,W,3):
                dot(top,x,73+124*p[x]*(rng.random()-.5),rng.uniform(.5,2),mix(mid,ink,rng.random()))
            rad=8
            honey=im[a:b].copy()
            for j,x in enumerate(range(0,W,12)):
                for y in range(7*(j%2),b-a,14):
                    h=float(spec[max(y-5,0):y+6,max(0,x-5):x+6].mean())
                    pts=[(x+rad*cos(t*pi/3),y+rad*sin(t*pi/3)) for t in range(6)]
                    path(honey,pts,lut[int(min(1,h*1.04)**1.17*255)].tolist(),fill=True)
                    path(honey,pts+[pts[0]],mix(lo,hi,.35+h*.63))
                    if h>.68:dot(honey,x-2,y-3,1,ink)
            cv2.addWeighted(im[a:b],.52,honey,.48,0,dst=im[a:b])
        if k==6:
            audio=acoustics.pcm(audio_path)
            self.lr=[]
            for side,(v,y) in enumerate([(-1,a),(1,b)]):
                sig=unit(res(audio[:,side]**2,W)**.5)
                self.lr.append(ndimage.gaussian_filter1d(sig,3))
                for j in range(9):
                    q=np.roll(ndimage.gaussian_filter1d(sig,1.5+j*.33),v*j*3)
                    curve(im,y+v*(73-j*7.9)*q,ink if j%4==0 else mix(mid,hi,.84))
                for x in range(0,W,5):
                    line(im,x,y,x,y-v*12*sig[x],fire if v==-1 else hi)
        if k==8:
            for x in range(W):
                line(top,x,146,x,141-118*p[x],mix(lo,hi,float(.05+.33*r[x])))
                if x%3==0:
                    h=138-98*p[x]
                    line(top,x-7,h-34*self.energy[round(x*len(self.energy)/W)],x,h,mix(mid,fire,rng.random()))
            for x in range(0,W,16):
                for j in range(3):arc(im,x,144,12+11*j,mix(mid,hi,.75),.13)
                arc(im,x,139-94*sm[x],8,ink,.29)
            curve(top,140-74*r,hi)
            for y in range(a+4,b,9):im[y]=(im[y]*.8+np.array(hi)*.17).astype('uint8')
        if k==9:
            self.tips={}
            for x in range(6,W,12):
                y=141-115*p[x];self.tips[x]=y
                for j,c in enumerate([lo,mid,hi,ink,hi,hi,mid,mid,mid,lo,lo]):
                    line(im,x+j-5,y,x+j-5,144,c)
                arc(im,x,y,5,ink,.42)
                line(im,x-3,y+9,x+3,y+9,bg,2)
                line(im,x-3,y+12,x+3,y+12,fire)
            for y in (142,146,305):line(im,0,y,W,y,hi)
            for x in range(3,W,6):
                for y in range(3,b-a,6):
                    e=spec[y,x]
                    if e>.52:line(im,x-1,y+a,x+1,y+a,ink if e>.75 else hi,2)
                    else:dot(im,x,y+a,1,lo)
        self.cold=cv2.convertScaleAbs(im,alpha=.76)
        self.hot=cv2.addWeighted(im,1,cv2.GaussianBlur(im,(11,11),3),.115,0)
        self.mat=np.full((H,W+64,3),bg,'uint8')
        for j in range(32):
            self.mat[:,31-j]=np.array(self.cold[:,0])*(1-j/32)**2+np.array(bg)*(1-(1-j/32)**2)
            self.mat[:,W+32+j]=np.array(self.cold[:,-1])*(1-j/32)**2+np.array(bg)*(1-(1-j/32)**2)
    def frame(self,t,energy):
        if self.k==1:return self.north.frame(t,energy)
        t=min(t,self.duration);k=self.k
        bg,lo,mid,hi,ink,fire=self.pal
        q=round((W-1)*t/self.duration);x=q+32
        v=min(len(self.energy)-1,round(t*100))
        treble,bass=float(self.energy[v]),float(self.basebass[v])
        im=self.mat.copy()
        im[:,32:x]=self.hot[:,:q];im[:,x:W+32]=self.cold[:,q:]
        z=int(self.centroid[q])
        glow(im,x,150,162,293,fire,.18+.16*energy)
        glow(im,x,z,50,102,hi,.24+.25*bass)
        for j in range(0,self.cap-self.floor,3):
            e=self.spec[j,q]
            if e>.6:line(im,x-12*e**2,j+self.floor,x+12*e**2,j+self.floor,ink)
        if k==2:
            y=72+15*sin(7*t)
            path(im,[(x-54-j,y-34+j*.55+sin(j*.09)*sin(j*.045)*23)for j in range(96)],fire,3)
            path(im,[(x,y),(x-59,y-36),(x-53,y-42)],ink,fill=True)
            line(im,x-52,y-37,x-46,y-33,lo,2)
            glow(im,x,y,63,46,fire,.58);star(im,x,y,12,ink)
            for j in range(11):line(im,x-5*j,149,x-5*j,302,mix(mid,fire,1-j*.09))
        if k==5:
            y=72+17*sin(2*t)+8*cos(1.61*t)
            for j in range(51):
                f=(t*.44+j*.27)%1
                dot(im,x-123*f+26*sin(f*7+j),y+f*157+17*sin(j*4),1+j%4,mix(mid,fire,1-f))
            glow(im,x,y,77,82,fire,.86);dot(im,x,y,11+6*bass,hi);dot(im,x-4,y-5,4,ink)
            for j in range(8):
                a=t*.57+tau*j/8;dot(im,x+26*cos(a),y+26*sin(a),2,ink)
        if k==6:
            u=74-55*self.lr[0][q];v2=234+55*self.lr[1][q]
            for j in range(5):
                f=(j/5+t*.34)%1;r=24+207*f
                arc(im,x,u,r,mix(mid,fire,1-f),.86,2,0,180)
                arc(im,x,v2,r,mix(mid,hi,1-f),.86,2,180,360)
            for y,c in [(u,fire),(v2,ink)]:
                glow(im,x,y,62,55,c,.56);star(im,x,y,15+6*energy,c)
        if k==8:
            for j in range(-55,56):
                u=x+j*2.95;m=((t*1.8+j*.317)%1)*129
                line(im,u+5,m-15,u,m,mix(mid,fire,(1-abs(j)/56)*(.5+.5*treble)))
            for hit in self.hits[max(0,self.hits.searchsorted(t-1.42)):self.hits.searchsorted(t)]:
                f=(t-hit)/1.42;arc(im,x,140,169*f,mix(mid,ink,1-f),.17,2)
            phase=(t*1.56)%1;y=14+123*phase**2
            path(im,[(x,y-19),(x-6,y),(x+6,y)],fire,fill=True);dot(im,x,y,6,fire)
            glow(im,x,140,68,52,ink,.48+.36*treble)
        if k==9:
            for j in range(-6,7):
                a=q//12*12+6+j*12
                if a not in self.tips:continue
                y=self.tips[a];u=a+32;w=1-abs(j)/7
                glow(im,u,92,15,102,fire,w*.58)
                line(im,u,142,u,y,mix(hi,fire,w),3)
                for r in range(5):
                    dot(im,u+sin(t*3+r+j)*4,y-(t*21+r*7)%31,1,mix(mid,ink,w))
            star(im,x,144,12+7*treble,ink)
        return im
    def close(self):pass
