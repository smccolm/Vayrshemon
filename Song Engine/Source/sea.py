"""Procedural seascape and the navigator's paired stars. Coordinates in 1920 x 1080."""
import math, random, numpy as np
import cv2
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from pathlib import Path
from align import script
@lru_cache(None)
def font(name,s):
    path=script if name=='native' else Path('C:/Windows/Fonts')/(name+'.ttf')
    return ImageFont.truetype(str(path),s)
def label(d,x,y,t,size=22,c='#fff6df',face='segoeui',anchor='lm'):
    d.text((x,y),str(t),font=font(face,size),anchor=anchor,fill=c)
def star(d,x,y,r,c):
    points=[(x+math.cos(i*math.pi/4)*(r if i%2==0 else r*.24),y+math.sin(i*math.pi/4)*(r if i%2==0 else r*.24)) for i in range(8)]
    d.polygon(points,fill=c)
def compass(d,x,y,r,c):
    d.ellipse((x-r,y-r,x+r,y+r),outline=c,width=2)
    star(d,x,y,r*1.32,c)
    for i in range(4):
        u=x+r*.65*math.cos(.785+i*1.571);v=y+r*.65*math.sin(.785+i*1.571)
        d.ellipse((u-1.8,v-1.8,u+1.8,v+1.8),fill=c)
def bez(a,b,c):
    return [tuple((1-t)**2*x+2*t*(1-t)*y+t*t*z for x,y,z in zip(a,b,c)) for t in np.linspace(0,1,60)]
def sail(d,x,y,scale,light):
    def t(p):return x+p[0]*scale,y+p[1]*scale
    rig='#102835';edge='#ffcf86'
    def line(pts,col=rig,k=1):d.line([t(p)for p in pts],fill=col,width=max(1,round(k*scale)))
    def hull(pts,col):d.polygon([t(p)for p in pts],fill=col)
    line([(-101,-22),(0,-256),(147,-18)],rig,2)
    line([(-68,-22),(-72,-164),(62,-26)],rig,2)
    for m,h,w in [(-72,151,59),(0,234,110)]:
        line([(m+3,-12),(m,-h-25)],rig,5)
        line([(m+2,-14),(m,-h-25)],edge,1)
        hull([(m,-h-24),(m-21,-h-28),(m-48,-h-22),(m-17,-h-18),(m,-h-12)],'#e78449')
        for u,v in [(1,1),(-1,.62)]:
            a=(m+6*u,-h);b=(m+6*u,-46);c=(m+u*w*v,-38)
            path=bez(a,(m+w*.82*u*v,-h*.68),c)+bez(c,(m+w*.32*u*v,-53),b)+[a]
            hull(path,light if u==1 else '#cd8a51');line(path,'#663b37',1.3)
            for h1 in np.arange(.12,.98,.12):
                p=path[round(59*h1)]
                line(bez((m+6*u,-h+(h-46)*h1),(m+u*w*v*h1*.4,p[1]-13),p),'#bc8650' if u==1 else '#854f3e',.8)
            line(path[:60],edge,2)
    hull([(119,-58),(15,-200),(135,-26)],'#f1ae61')
    for u in [0,.7,1]:
        line([(8+u*5,-226+18*u),(117+u*15,-25)],rig,1.5)
    line([(-131,-38),(-72,-23),(0,-18),(173,-38)],rig,4)
    hull([(-137,-39),(-56,-26),(34,-25),(139,-37),(116,-12),(94,0),(-83,0),(-115,-11)],rig)
    line([(-126,-32),(-51,-20),(40,-19),(129,-29)],edge,2)
    for j in range(13):line([(-95+15*j,-12),(-90+15*j,-12)],light,2)
    line([(-97,-22),(-97,-32),(-53,-31),(-45,-21)],rig,5)
    line([(-55,-1),(110,-2)],'#ffd59a',1)
# Two flocks in the chart. Wingspan, speed, cadence and phase vary bird by bird.
GULLS=((192,244,21.5, 6.8,1.71,.29),(247,225,14.6,6.2,1.94,1.72),
       (177,202,17.8,7.3,1.82,4.55),(842,295,17.3,-5.7,1.86,2.61),
       (878,289,13.5,-5.1,2.08,5.31))

def gull_pose(t,n,take,coda):
    x,y,span,drift,freq,offset=GULLS[n]
    phase=offset+take*.72+coda*1.91
    tau=2*math.pi
    beat=tau*freq*t+phase+.21*math.sin(2.15*t+phase)
    # Short glides between flapping bouts. Keep the flight path continuous.
    glide=max(0.,math.sin(1.36*t+.73*phase))**5
    power=1.-.90*glide
    bank=.16*math.sin(.97*t+offset)+.04*math.cos(2.17*t+phase)
    x+=drift*(t-1.)+2.3*math.sin(.68*t+phase)
    y+=4.1*math.sin(.66*t+offset)-.53*t+span*.045*power*math.sin(beat-.52)
    return x,y,span,beat,power,bank

def fly_gulls(rgb,origin,t,opacity,take,coda,poses=None):
    # Draw each small silhouette at six times output resolution. Inner wings
    # rotate at the shoulder, the wrist follows, and the primaries lag in a turn.
    ss=6;radius=28 if poses is None else 44;side=radius*2
    matte=np.empty((side*ss,side*ss),np.uint8)
    if poses is None:
        poses=(gull_pose(t,n,take,coda) for n in range(len(GULLS)))
    for x,y,span,beat,power,bank in poses:
        y+=origin
        x0=round(x)-radius;y0=round(y)-radius
        matte.fill(0)
        cx=x-x0;cy=y-y0
        def pt(u,v):
            return (round(ss*(cx+u)),round(ss*(cy+v)))
        rise=math.sin(beat)
        # On recovery the wing folds slightly and sweeps back.
        fold=.5*(1+math.cos(beat))*power
        upper=.28+.55*rise*power
        wrist=-.06+.69*math.sin(beat-.62)*power
        tip=-.19+.79*math.sin(beat-.98)*power
        for sign in [-1,1]:
            xx=cx;yy=cy
            forward=[];back=[]
            for dist,theta,chord in [(0,upper,.058),(.20,upper,.081),(.21,upper-.09,.078),
                                   (.15,wrist+.13,.069),(.18,wrist,.049),(.16,tip,.025),(.10,tip-.08,0.)]:
                theta+=sign*bank
                reach=dist*span*(1.-fold*.17)
                xx+=sign*reach*math.cos(theta);yy-=reach*math.sin(theta)
                thick=span*chord*(1-.19*fold)
                forward.append((round(ss*(xx-thick*math.sin(theta)*sign)),round(ss*(yy-thick*math.cos(theta)))))
                back.append((round(ss*(xx+thick*math.sin(theta)*sign)),round(ss*(yy+thick*math.cos(theta)))))
            cv2.fillPoly(matte,[np.asarray(forward+back[::-1],dtype='i')],255)
        cv2.ellipse(matte,pt(0,.34),(round(ss*span*.105),round(ss*span*.085)),0,0,360,255,-1)
        cv2.fillConvexPoly(matte,np.array([pt(-span*.055,.1),pt(span*.055,.1),pt(0,span*.19)],'i'),255)
        mask=cv2.resize(matte,(side,side),interpolation=cv2.INTER_AREA)[:,:,None]*(np.float32(opacity)/255)
        area=rgb[y0:y0+side,x0:x0+side]
        area[:]=np.rint(area*(1.-mask)+np.array([10,34,47],'f')*mask)

@lru_cache(2)
def night(idx):
    rng=np.random.default_rng(741+idx)
    rand=random.Random(72+idx);h,w=710,1920
    yy,xx=np.ogrid[:h,:w]
    y0=474
    skies=[['#081e30','#123e4d','#437c7d','#e4a364','#ffd993','#285d64','#062432'],
           ['#111f36','#2a3960','#82596b','#f18d58','#ffd987','#463e52','#101e35']][idx]
    palette=np.array([list(bytes.fromhex(c[1:])) for c in skies])
    panel=np.stack([np.interp(yy,[0,128,300,427,475,477,710],s)for s in palette.T],axis=2)
    panel=np.broadcast_to(panel,(h,w,3)).copy()
    panel+=rng.normal(0,1.4,(h,w,1))
    panel+=np.exp(-((xx-653)**2+(yy-439)**2)/42020)[...,None]*np.array([54,46,26])
    panel=panel*(1-.78*np.clip((xx-477)/855,0,1)[...,None])+np.array([6,28,39])*.73*np.clip((xx-477)/855,0,1)[...,None]
    z=Image.fromarray(np.clip(panel,0,255).astype('uint8'))
    d=ImageDraw.Draw(z,'RGBA')
    for j in range(920):
        x=rand.randrange(w);y=rand.randrange(0,345)
        r=rand.choices([.55,1.1,1.55,2],[50,26,8,1])[0]
        d.ellipse((x-r,y-r,x+r,y+r),fill=(252,230,177,rand.randrange(40,180)))
    for r in (96,127,177,260,343,502,604):
        d.arc((650-r,438-r,650+r,438+r),180,359,fill=(255,225,158,62),width=1)
    for i in range(60):
        a=i*math.pi/60; b=343-4-(i%5==0)*8
        d.line((650-343*math.cos(a),438-343*math.sin(a),650-b*math.cos(a),438-b*math.sin(a)),fill=(255,234,188,134))
    d.ellipse((573,361,727,515),fill='#ffebaf')
    for j in range(64):
        x=rand.randrange(0,1140);y=rand.randrange(300,480)
        d.line((x,y,x+rand.randrange(15,150),y),fill=(255,229,176,58))
    for j,(y,alpha) in enumerate([(385,116),(409,185),(435,255)]):
        for side in range(2):
            xs=np.arange(0,630-j*104,2)
            noise=np.interp(xs,np.arange(0,800,29),rng.normal(0,12,28))
            ht=(y0-y+noise+np.cos(xs*.027)*13+np.sin(xs*.083)*3)*(1-xs/max(xs))
            X=xs if not side else (xs[::-1]+827+j*114)
            H=y0-ht if not side else y0-ht*1.17*np.minimum(1,xs/175)
            d.polygon(list(zip(X,H))+[(X[-1],y0),(X[0],y0)],fill=(11,41,54,alpha))
    for j in range(2000):
        y=rand.randrange(y0,710);x=rand.randrange(1920)
        L=rand.randrange(7,int((y-y0)*.7+19))
        c=(162,228,214,rand.randrange(14,82)) if x<1040 else (144,207,195,rand.randrange(7,23))
        if abs(x-641+L/2)<rand.uniform(35,145) and y<658:c=(255,208,131,rand.randrange(36,187))
        d.line((x,y,x+L,y),fill=c,width=rand.choice([1,1,2]))
    for x,y,r in [(640,482,.19),(860,479,.11),(215,494,.32),(440,544,1.07)]:
        sail(d,x,y,r,'#ffd998')
    for j in range(26):
        x=rand.randrange(342,580);y=rand.randrange(547,589)
        d.line((x,y,x+rand.randrange(4,73),y),fill=(252,210,135,137))
    pts=[(74,172),(207,114),(328,143),(452,80),(701,157),(814,111),(937,187)]
    d.line(pts,fill=(251,230,173,150),width=1)
    for x,y in pts:star(d,x,y,5,'#ffe4a7')
    for x,y in (pts[3],pts[4]):
        d.ellipse((x-24,y-24,x+24,y+24),outline=(254,227,173,115))
        star(d,x,y,21,'#fff5c5')
    return z
