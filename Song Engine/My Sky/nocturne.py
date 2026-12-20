"""Moonlit Song Engine edition. The Palila masters and renderer are read only."""
from prepare import *
import lyrics, render as R, sunset, sea, json, cv2, math, hashlib, random
from PIL import Image, ImageDraw
from functools import lru_cache
from sea import label, star, sail
from render import W,H,TOP,BOTTOM,TRACK_END,ART_Y,X,DX,rate,fit,centered
from sunset import SKY_TOP,PLOT_END
# Supply a new kernel to the existing NVRTC loader in this process only.
sunset.here=base
NAVY='#081128'; TOPBAR='#0f1b38'; SILVER='#eaf4ff'; CYAN='#98e4f8'; FROST='#bcd9fa'
R.navy=NAVY; R.dark=TOPBAR; R.ink='#101e3f'; R.pale='#f3f5fa'; R.gold=SILVER; R.mint=CYAN
PAPER=[243,245,250]
EDGE=[186,201,220]
CARD_FRAMES=155
CODA=5013
NFRAMES=5195
@lru_cache(1)
def albedo():
    f=base/'lroc_color_2k.jpg'
    assert hashlib.sha256(f.read_bytes()).hexdigest()=='f7130a1822681fa7512d7dcfd40db8c10b9ba4f06777910348698260ed7a2170'
    return np.asarray(Image.open(f).convert('L'),np.float32)
@lru_cache(130)
def sphere(radius,fx=0,fy=0):
    # Orthographic ray/sphere intersection. NASA LROC is centred at zero longitude.
    rr=radius+3
    ss=5
    dim=(rr*2+1)
    a=(np.arange(dim*ss,dtype='f')+.5)/ss-rr-.5
    x,y=np.meshgrid((a-fx/8)/radius,(a-fy/8)/radius)
    z=np.sqrt(np.clip(1-x*x-y*y,0,1))
    ny=-y*.992-x*.126
    nx=x*.992-y*.126
    u=1024+np.arctan2(nx,z)*(1024/np.pi)
    v=512-np.arcsin(np.clip(ny,-1,1))*(1024/np.pi)
    m=cv2.remap(albedo(),u.astype('f'),v.astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    # Preserve maria in a small bright disc as well as on the title card.
    scale=1.29 if radius<50 else 1.10
    reflectance=np.clip(218+(m-183)*scale,119,251)
    color=np.stack([reflectance*.985-9,reflectance*.94+12,reflectance*.82+56],axis=2)
    color*=np.expand_dims(.93+.07*np.power(z,.55),2)
    rim=np.exp(-((np.sqrt(x*x+y*y)-.986)/.022)**2)
    color=color+(np.array([249,251,255])-color)*rim[...,None]*.86
    mask=(x*x+y*y<=1).astype('f')
    def sample(p):return cv2.resize(p,(dim,dim),interpolation=cv2.INTER_AREA)
    return sample(np.clip(color*mask[...,None],0,255).astype('f')),sample(mask)[...,None]
def place(a,x,y,r):
    cx=int(x);cy=int(y);q=r+3
    disc,alpha=sphere(r,round(8*(x-cx)),round(8*(y-cy)))
    area=a[cy-q:cy+q+1,cx-q:cx+q+1]
    area[:]=np.rint(area*(1-alpha)+disc).clip(0,255).astype('uint8')
class MoonTrack(sunset.Sunset):
    def frame(self,t,energy):
        pic=super().frame(t,energy)
        phase=min(1.,t/self.s['length'])
        place(pic,32+phase*(DX-1),126-13*math.sin(phase*math.pi)-SKY_TOP-.5,22)
        return pic
R.Sunset=MoonTrack
@lru_cache(1)
def night():
    # The same compass, hulls, mast geometry and bird kinematics as Palila.
    rng=np.random.default_rng(711);rnd=random.Random(723)
    h=710; yy,xx=np.ogrid[:h,:W];y0=474;mx,my=664,336
    pal=np.array([[4,9,31],[19,29,70],[45,59,114],[100,126,170],[142,170,210],[37,67,106],[6,20,48]])
    p=np.stack([np.interp(yy,[0,131,294,432,474,475,710],s) for s in pal.T],axis=2)
    p=np.broadcast_to(p,(h,W,3)).copy()
    dist=np.sqrt((xx-mx)**2+(yy-my)**2)
    p+=rng.normal(0,1.45,(h,W,1))
    p+=((np.exp(-(dist/242)**2)*.53+.46*np.exp(-abs(dist-80)/39))*(yy<y0))[...,None]*[128,162,206]
    # Faint, slanted, crepuscular shafts, anchored at the high moon.
    angle=np.arctan2(xx-mx,yy-my)
    p+=(np.clip((yy-my)/130,0,1)*np.exp(-dist/222)*(.5+.4*np.sin(angle*23)+.10*np.cos(angle*61))*(yy<y0))[...,None]*[35,51,67]
    p+=((yy>=y0)*np.exp(-((xx-mx)/(48+(yy-y0)*.23))**2)*np.exp(-(yy-y0)/125))[...,None]*[108,133,168]
    alpha=np.clip((xx-774)/665,0,1)[...,None]
    p=p*(1-.84*alpha)+np.array([5,12,33])*.73*alpha
    z=Image.fromarray(np.clip(p,0,255).astype('uint8'))
    d=ImageDraw.Draw(z,'RGBA')
    for _ in range(1190):
        x=rnd.randrange(W);y=rnd.randrange(35,420)
        if x>1060 and y>115:continue
        r=rnd.choices([.51,.91,1.42,1.8],[58,31,8,3])[0]
        d.ellipse((x-r,y-r,x+r,y+r),fill=(209,229,255,rnd.randrange(32,198)))
    for r in (108,148,198,259,344,494,590):
        d.arc((mx-r,my-r,mx+r,my+r),168,372,fill=(203,224,255,54),width=1)
    for i in range(63):
        a=i*math.pi/62;b=341-9*(i%5==0)
        d.line((mx-344*math.cos(a),my-344*math.sin(a),mx-b*math.cos(a),my-b*math.sin(a)),fill=(212,241,255,154))
    for _ in range(71):
        x=rnd.randrange(0,1050);y=rnd.randrange(320,477)
        d.line((x,y,x+rnd.randrange(20,165),y),fill=(184,217,255,43))
    p=np.array(z);place(p,mx,my,82)
    z=Image.fromarray(p);d=ImageDraw.Draw(z,'RGBA')
    for j,(y,opacity) in enumerate([(375,106),(409,185),(435,255)]):
        for side in range(2):
            xs=np.arange(0,610-j*101,2)
            ns=np.interp(xs,np.arange(0,800,29),rng.normal(0,9,28))
            ht=(y0-y+ns+np.cos(xs*.027)*13+np.sin(xs*.083)*3)*(1-xs/max(xs))
            xs1=xs if not side else (xs[::-1]+785+j*114)
            top=y0-ht if not side else y0-ht*1.17*np.minimum(1,xs/175)
            d.polygon(list(zip(xs1,top))+[(xs1[-1],y0),(xs1[0],y0)],fill=(9,25,58,opacity))
    for j in range(2250):
        y=rnd.randrange(y0,h);x=rnd.randrange(W)
        L=rnd.randrange(7,int((y-y0)*.7+19))
        c=(137,205,249,rnd.randrange(10,86)) if x<1050 else (106,157,212,rnd.randrange(6,21))
        if abs(x-mx+L/2)<rnd.uniform(28,121) and y<662:c=(207,233,255,rnd.randrange(32,191))
        d.line((x,y,x+L,y),fill=c,width=rnd.choice([1,1,2]))
    # Render the original vector sails in lunar pigments, with a red pennant.
    class Pigments:
        colors={'#102835':'#081832','#ffcf86':'#e3ebff','#e78449':'#ee625f','#cd8a51':'#798fc5',
                '#663b37':'#334865','#bc8650':'#8b9fc1','#854f3e':'#4a6191','#f1ae61':'#91b0df','#ffd59a':'#bedbfe'}
        def line(self,pts,fill,width):d.line(pts,fill=self.colors.get(fill,fill),width=width)
        def polygon(self,pts,fill):d.polygon(pts,fill=self.colors.get(fill,fill))
    for x,y,r in [(747,485,.205),(895,480,.12),(204,500,.34),(424,555,1.10)]:
        sail(Pigments(),x,y,r,'#d7e6ff')
    for _ in range(26):
        x=rnd.randrange(334,548);y=rnd.randrange(558,602)
        d.line((x,y,x+rnd.randrange(4,73),y),fill=(173,206,253,118))
    pts=[(74,172),(207,114),(328,143),(452,80),(701,157),(814,111),(937,187)]
    d.line(pts,fill=(191,228,255,148),width=1)
    for x,y in pts:star(d,x,y,5,'#d1efff')
    for x,y in (pts[3],pts[4]):
        d.ellipse((x-24,y-24,x+24,y+24),outline=(200,232,255,131))
        star(d,x,y,15,'#f6fdff')
    return z
@lru_cache(1)
def card():
    im=Image.new('RGB',(W,H));im.paste(night(),(0,ART_Y))
    d=ImageDraw.Draw(im);x=1095
    label(d,x,565,'V A Y R S H E M O N',21,CYAN,'segoeuib')
    centered(d,x,677,'Rá’nabçor','native',144,FROST)
    label(d,x,793,'Rô’nabūor',84,SILVER,'georgia')
    label(d,x,886,'My Sky',40,'#c9ddf5','georgiai')
    d.line((x,953,1818,953),fill='#647da4')
    label(d,x,999,'N A R A P H I M',20,CYAN,'segoeuib')
    return im
def identical(i,s,scene):return card().copy()
R.art=identical
R.fly_gulls=lambda *args:None
_original=R.fixed_page
def page(i,s,scene):
    im,cells=_original(i,s,scene)
    d=ImageDraw.Draw(im)
    d.rectangle((0,TRACK_END,W,TOP-1),fill='#cfdff3')
    for c,title in enumerate(['Vayrshemon','Transliteration','Construction gloss','English']):
        xx=X+c*456
        if c:d.line((xx,TRACK_END+1,xx,BOTTOM),fill=tuple(EDGE),width=2)
        label(d,xx+18,478,title,24,'#233957','seguisb','ls')
    return im,cells
R.fixed_page=page
def moonlight(pic,cells,active,pg):
    im=pic.copy()
    d=ImageDraw.Draw(im)
    for k,(rid,word) in enumerate(active):
        y,z=R.layout(len(pg['rows']),pg['rows'].index(rid))
        d.rounded_rectangle((31,y+7,39,z-7),4,fill='#11658b' if not k else '#aa591c')
        for row,ids,col,txt,x,cy,face,size,rect,_ in cells:
            if row==rid and word in ids:
                d.rounded_rectangle(tuple(rect),radius=5,fill='#85dcf6' if not k else '#ffcd85')
                R.sung(d,x,cy,txt,face,size,'#061f39')
    return im
R.light=moonlight
def chart(i,s):
    im=Image.new('RGB',(W,TRACK_END),NAVY);d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,90),fill=TOPBAR)
    label(d,22,54,'Naraphim - Rô’nabūor',43,SILVER,'georgia','ls')
    label(d,1755,52,'/',24,FROST,'consola','ls')
    label(d,1777,52,R.tm(s['length']),24,FROST,'consola','ls')
    for hz,a in [(10000,'10k'),(1000,'1k'),(100,'100')]:
        t=226+round(160*math.log(16000/hz)/math.log(16000/45))
        label(d,41,t,a,15,FROST,'consola','rm')
    for t in range(0,170,15):
        x=round(X+t*DX/s['length'])
        d.line((x,PLOT_END,x,PLOT_END+10),fill='#7998bf')
        if t%30==0:label(d,x,413,R.tm(t),20,FROST,'consola','mm' if t else 'lm')
    label(d,1872,413,R.tm(s['length']),20,FROST,'consola','rm')
    d.rectangle((X,435,X+DX,439),fill='#304564')
    return im
R.prepare_top=chart
_original_shots=R.shotlist
def shots(s):
    sc=_original_shots(s)
    s['screenEnd']=NFRAMES/rate
    sc[-1]['end']=s['screenEnd']
    sc[-1]['start']=sc[-2]['end']=CODA/rate-1.55
    return sc
R.shotlist=shots
R.opening=lambda s:(CARD_FRAMES/rate,1.55)
def cardmotion(t):
    # Local frame clock, independent of track position, identical at both ends.
    overlay=np.array(card())[TRACK_END:].copy()
    oy=ART_Y-TRACK_END
    sea.fly_gulls(overlay,oy,t,1,0,False)
    for k,(x,y) in enumerate([(452,oy+80),(701,oy+157)]):
        rr=round(20+6*math.sin(2.4*t+k*2.1))
        pts=[(round(x+math.cos(j*math.pi/4)*rr*(1 if j%2==0 else .24)),round(y+math.sin(j*math.pi/4)*rr*(1 if j%2==0 else .24)))for j in range(8)]
        cv2.fillPoly(overlay,[np.array(pts,'i')],(246,251,255),cv2.LINE_AA)
    for j in range(109):
        dep=(j*73)%175
        x=round(665+math.sin(1.61*j)*(30+dep*.51)+14*math.sin(1.4*t+j*.96))
        y=round(oy+478+dep+1.8*math.sin(1.58*t+j*.41))
        u=.5+.5*math.sin(t*2.74+j*.28)
        cv2.line(overlay,(x,y),(x+round((3+.13*dep)*u),y),(int(112+117*u),int(151+91*u),int(188+67*u)),1,cv2.LINE_AA)
    return overlay
class Film(R.Film):
    def __init__(self,s):
        super().__init__(0,s,work)
        self.paper[TOP:BOTTOM]=PAPER
        for c in range(1,4):self.paper[TOP:BOTTOM,X+c*456:X+c*456+2]=EDGE
    def compose(self,t):
        rgb=super().compose(t)
        j=round(t*rate)
        fade=R.smooth((NFRAMES-j)/27.)
        cx=X+round(t/self.s['length']*(DX-1))
        rgb[435:440,X:cx+1]=np.multiply([151,211,253],fade)
        # The time pointer is not covered by the animated card.
        cv2.fillConvexPoly(rgb,np.array([[cx-10,371],[cx+10,371],[cx,388]],'i'),(9,19,40),cv2.LINE_AA)
        cv2.fillConvexPoly(rgb,np.array([[cx-8,372],[cx+8,372],[cx,386]],'i'),tuple(fade*q for q in (221,246,255)),cv2.LINE_AA)
        if j<CARD_FRAMES+47 or j>=CODA-47:
            end=j>=CODA-47
            k=j-CODA if end else j
            opacity=R.smooth(1+(k if end else CARD_FRAMES-k)/46.5)
            pic=cardmotion(k/rate)
            if opacity<1:
                bg=self.images[-2 if end else 1][TRACK_END:]
                cv2.addWeighted(pic,opacity,bg,1-opacity,0,dst=rgb[TRACK_END:])
            elif fade<1:cv2.convertScaleAbs(pic,dst=rgb[TRACK_END:],alpha=fade)
            else:rgb[TRACK_END:]=pic
        elif j>=CARD_FRAMES+47 and j<CODA-47:
            # Clear the inherited footer and animate its band meter in the new palette.
            rgb[974:1063,744:1176]=[15,27,56]
            levels=self.levels[:,min(self.levels.shape[1]-1,round(t*100))]
            for a in range(-15,16):
                h=round(2+17*levels[abs(a)%5]*(1-abs(a)/20));x=960+a*12
                cv2.line(rgb,(x,1018-h),(x,1018+h),(236,244,255) if not a else (149,211,248),6,cv2.LINE_AA)
        return rgb
def film():
    s=lyrics.compose()
    f=Film(s)
    assert abs(f.s['length']-len(lyrics.acoustics.pcm(mix))/48000)<1.e-4
    return f
if __name__=='__main__':
    f=film()
    (base/'Performance.json').write_text(json.dumps(f.s,ensure_ascii=False,indent=1),encoding='utf8')
    if 'release' in sys.argv:
        R.encode(f,mix,work/'My Sky.mp4',work)
    else:
        for t in [0,3,8.75,14.7,31,48,59.11,72.67,95.55,109,129.1,147.51,154,166,170.1]:
            Image.fromarray(f.compose(t)).save(work/f'moon-{t}.png')
        f.close()
