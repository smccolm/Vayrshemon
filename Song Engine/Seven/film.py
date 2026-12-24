"""Render the chosen seven, using the Song Engine layout, hit boxes and muxer."""
from take import *
from movements import *
import math
from PIL import ImageDraw
from functools import lru_cache,partial
from types import SimpleNamespace
# Styling is scoped to this film, so a later sunset take uses its own defaults.
def tracker(i,s,work,audio_path):
    if s['visual']==3:
        from snow import Frost
        return Frost(i,s,work)
    return Movement(i,s,work,audio_path)

def chart(i,s):
    bg,lo,mid,hi,ink,fire=palette(s['visual'])
    pic=R.prepare_top(i,s,bg,mix(bg,lo,.33))
    d=ImageDraw.Draw(pic)
    d.rectangle((0,78,1919,385),fill=bg)
    d.rectangle((48,435,1871,439),fill=mix(lo,hi,.28))
    return pic
def page(i,s,scene):
    bg,lo,mid,hi,ink,fire=palette(s['visual'])
    im,cells=R.fixed_page(i,s,scene,mix(bg,lo,.33))
    d=ImageDraw.Draw(im)
    d.rectangle((0,444,1919,497),fill=mix(mix(hi,bg,.34),(250,247,235),.72))
    for c,title in enumerate([s['design']['language'],'Transliteration','Construction gloss','English']):
        x=48+c*456
        if c:d.line((x,444,x,497),fill='#bdcec5',width=2)
        R.label(d,x+18,478,title,24,mix(bg,(20,65,64),.48),'seguisb','ls')
    return im,cells

def emblem(im,k):
    bg,lo,mid,hi,ink,fire=palette(k)
    x,y=480,318
    def pt(r,a):return (x+cos(a)*r,y+sin(a)*r)
    for r in [192,217,224,256,258]:
        arc(im,x,y,r,mix(lo,hi,.45) if r!=217 else ink,w=2 if r==217 else 1)
    for j in range(120):
        a=tau*j/120
        line(im,*pt(227,a),*pt(252 if j%5==0 else 237,a),fire if j%5==0 else mid,2 if j%5==0 else 1)
        if j%15==0:star(im,*pt(258,a),11,ink)
    if k==1:
        for r in (153,155,115,69):arc(im,x,y,r,hi)
        for j in range(16):
            a=tau*j/16;r=[189,78,125,78][j%4]
            path(im,[pt(0,0),pt(r*.2,a-.72),pt(r,a)],fire,fill=True)
            path(im,[pt(0,0),pt(r*.2,a+.72),pt(r,a)],mid,fill=True)
            line(im,*pt(0,0),*pt(r,a),ink)
        dot(im,x,y,28,lo);star(im,x,y,24,ink)
    if k==2:
        for sign in (-1,1):
            for j in range(-5,6):
                u=j*24
                line(im,x+u,y-117*sign,x+u,y+117*sign,hi)
                line(im,x-117*sign,y+u,x+117*sign,y+u,hi)
        for j in range(-5,6):
            for g in range(-5,6):
                if (j+g)%2:continue
                u=x+j*24;v=y+g*24
                line(im,u-9,v,u+9,v,fire,5)
        pts=[(x+93+89*sin(a),y-92+49*sin(a*2))for a in np.arange(0,pi*2+.03,.03)]
        path(im,pts,fire,4)
        path(im,[(x-133,y+129),(x+88,y-113),(x+111,y-100),(x-133,y+129)],ink,fill=True)
        line(im,x+93,y-101,x+80,y-88,bg,5)
    if k==3:
        for j in range(6):
            a=tau*j/6-pi/2
            path(im,[pt(36,a-.46),pt(185,a),pt(36,a+.46),pt(0,a)],mix(lo,hi,.38),fill=True)
            path(im,[pt(36,a-.46),pt(185,a),pt(10,a)],hi,fill=True)
            line(im,x,y,*pt(185,a),ink,3)
            for b in (-1,1):
                for r in (86,120):
                    line(im,*pt(r,a),*pt(r+45,a+b*.34),ink,4)
                line(im,*pt(55,a),*pt(108,a+b*.53),hi,4)
                line(im,*pt(108,a+b*.53),*pt(55,a+b*1.0472),ink,2)
        star(im,x,y,48,ink,6,pi/6)
    if k==5:
        for j in range(12):
            a=tau*j/12
            arc(im,*pt(94,a),73,hi,.35,2,ang=j*30)
            arc(im,*pt(99,a+.262),74,fire,.30,2,ang=j*30+15)
        for j in range(127):
            a=j*2.4
            dot(im,*pt(5.4*sqrt(j),a),3,mix(hi,ink,j/127))
    if k==6:
        for j in range(12):
            a=j/12
            arc(im,x-75+62*a,y,97+61*a,mix(fire,mid,a),1.12,2,75,285)
            arc(im,x+75-62*a,y,97+61*a,mix(ink,hi,a),1.12,2,-105,105)
        for sign in (1,-1):
            dot(im,x+sign*81,y,45,lo)
            arc(im,x+sign*81,y,49,hi)
            star(im,x+sign*81,y,39,fire if sign>0 else ink)
        for j in range(7):arc(im,x,y,12+4*j,mix(mid,ink,j/7),1.9)
    if k==8:
        for j in range(5):arc(im,x,y+85,78+24*j,mix(hi,fire,j/5),.23,2)
        for j in range(11):
            a=j/11
            arc(im,x,y+102*a,120-74*a,mix(hi,fire,a),.22,1)
        path(im,[(x,y-161),(x-54,y-54),(x-59,y-27),(x-54,y-6),(x-38,y+14),(x,y+28),(x+38,y+14),(x+54,y-6),(x+59,y-27),(x+54,y-54),(x,y-161)],fire,3)
        for j in range(4):arc(im,x,y-27,51-j*7,mix(hi,ink,j/4),1,2,14+j*10,173+j*6)
        star(im,x,y-48,31,ink)
    if k==9:
        for j in range(-7,8):
            u=x+j*20;h=131-abs(j)*11+17*cos(j*1.55)
            line(im,u,y+94,u,y-h,mid,14)
            line(im,u-4,y+92,u-4,y-h,ink,3)
            line(im,u,y+92,u,y-h,hi,5)
            arc(im,u,y-h,7,fire,.44,2)
            line(im,u-6,y-h+14,u+5,y-h+14,bg,4)
        for j in range(4):line(im,x-141+j*10,y+96+j*9,x+141-j*10,y+96+j*9,fire,2)
@lru_cache(2)
def plate(k):
    bg,lo,mid,hi,ink,fire=palette(k)
    rng=np.random.default_rng(k+10)
    im=np.full((636,1920,3),bg,'uint8')
    glow(im,480,310,890,580,mid,.45)
    glow(im,1504,610,1110,532,lo,.62)
    for j in range(24):
        xx=np.arange(1920)
        yy=321+j*10+100*np.sin(xx*.0052+j*.118)+53*np.cos(xx*.0038+j*.21)
        if j%2:yy=642-yy
        mask=((xx-480)**2+(yy-318)**2>275**2)&((xx<862)|(xx>1790))
        for sel in np.split(xx[mask],np.where(np.diff(xx[mask])>1)[0]+1):
            if len(sel)>1:path(im,np.stack([sel,yy[sel]],axis=1),mix(lo,hi,.12))
    for j in range(1380):
        x=rng.integers(1920);y=rng.integers(636)
        if 885<x<1780 and 62<y<578:continue
        dot(im,x,y,1,mix(lo,ink,.58*rng.random()**2))
    emblem(im,k)
    im=cv2.addWeighted(im,1,cv2.GaussianBlur(im,(19,19),6),.17,0)
    return Image.fromarray(im)
def art(i,s,sc):
    k=s['visual'];bg,lo,mid,hi,ink,fire=palette(k)
    im=Image.new('RGB',(1920,1080),bg);im.paste(plate(k),(0,444))
    d=ImageDraw.Draw(im)
    t=s['design'];x=1323
    for y in [556,961]:
        d.line((940,y,1706,y),fill=mix(hi,lo,.58),width=1)
        R.star(d,x,y,10,fire)
    R.label(d,x,514,'  '.join(t['artist'].upper()),24,hi,'segoeuib','mm')
    for title,face,size,y,c in [(t['scriptTitle'],'native',136,672,fire),(t['title'],'georgia',79,817,R.pale),(t['subtitle'],'georgiai',37,901,ink)]:
        f=R.fit(face,size,title,868)
        box=R.font(face,f).getbbox(title)
        R.centered(d,x-round((box[2]-box[0])/2),y,title,face,f,c)
    R.label(d,x,1004,'   '.join(t['language'].upper()),17,hi,'segoeuib','mm')
    return im
class Film(R.Film):
    def __init__(self,n,performance=None,work=None,audio_path=None):
        self.n=n
        theme=SimpleNamespace(chart=chart,page=page,art=art,
                              tracker=partial(tracker,audio_path=audio_path or paths[n]))
        super().__init__(0,compile_song(n) if performance is None else performance,
                         work or sub(n),theme=theme)
        self.pal=palette(self.s['visual'])
    def compose(self,t):
        rgb=super().compose(t)
        s=self.s;bg,lo,mid,hi,ink,fire=self.pal
        fade=R.smooth((s['screenEnd']-t)/.9)
        x=48+round(1823*min(t/s['length'],1))
        rgb[435:440,48:x+1]=np.multiply(fire,fade)
        first,span=R.opening(s)
        card=(1.-R.smooth((t-first)/span) if span else 0.) if t<s['outro'] else R.smooth((t-s['outro'])/1.55)
        levels=self.levels[:,min(self.levels.shape[1]-1,round(t*100))]
        area=rgb[444:]
        # The first lyric sheet has finished fading in 0.60 s before the
        # attack. Its scene does not become current until 0.50 s before it.
        # Hold the finished sheet across that gap, including short intros.
        if t < self.timeline[1] or t>=s['outro']:
            end=t>=s['outro']
            target=self.images[-2 if end else 1][444:]
            src=self.images[-1 if end else 0][444:]
            cv2.addWeighted(src,card*fade,target,(1-card)*fade,0,dst=area)
            for j in range(8):
                a=t*.126+j*pi/4
                u=480+241*cos(a);v=318+241*sin(a)
                glow(area,u,v,36,36,fire,(.25+.39*levels[j%5])*fade*card)
                if card>.08:star(area,u,v,card*(6+6*levels[j%5]),mix(bg,ink,fade*card))
            glow(area,480,318,198,197,hi,.19*card*fade*levels[1])
        else:
            rgb[974:1064,748:1173]=mix(bg,lo,.33)
            for j in range(-15,16):
                h=round(2+17*levels[abs(j)%5]*(1-abs(j)/20));u=960+j*12
                line(rgb,u,1018-h,u,1018+h,fire if not j else hi,6)
        return rgb
def build(n,mode):
    prepare(n)
    f=Film(n);s=f.s;folder=sub(n)
    if mode=='proof':
        for j,t in enumerate([0,s['pages'][0]['a']+.31,s['pages'][len(s['pages'])//2]['a']+.42,s['outro']+1.7]):
            Image.fromarray(f.compose(t)).save(folder/f'proof-{j}.jpg',quality=96)
        f.close()
    else:
        R.encode(f,paths[n],folder/'master.mp4',folder,mode)
        if mode=='release':save(folder/'performance.json',s)
if __name__=='__main__':
    for n in sys.argv[2:] or editions:
        print(n,paths[n].name,flush=True)
        build(n,sys.argv[1])
