"""Kül, āele • the snow crystal waveform for the Seven player.
Run python snow.py for proofs, or python snow.py render for a standalone copy.
"""
from session import D, paths, sub, read, np, sys, ndimage, signal
from movements import W,H,cv2,Image,pi,sin,cos,mix,glow,res,unit,palette


N='15'
STAGE=sub(N)/'snow'
STAGE.mkdir(parents=True,exist_ok=True)
FOLDER=D/'Snow'
MOVIE='Naraphim - Kül, āele - Snow.mp4'
bg,lo,mid,hi,ink,fire=palette(3)
S=4
Y=74

def branchwork(canvas,cx,cy,r,rot,style,e,c):
    # Draw one arm and its mirror. Rotate the same branching rule six times.
    # Junctions extend along the three natural axes of the crystal.
    a=np.arange(6)*pi/3+rot
    root=np.array([cx,cy])*S
    spokes=np.stack([np.cos(a),np.sin(a)],axis=-1)*r*S
    def point(u,v=0):
        return np.rint(root+spokes*u+np.roll(spokes,1,axis=0)*v).astype('i')
    def marks(p,q,w,col):
        width=max(1,round(w*S))
        cv2.polylines(canvas,list(np.stack([p,q],axis=1)),False,col,width,cv2.LINE_AA)
    def ring(t,w,col):
        cv2.polylines(canvas,[point(t)],True,col,max(1,round(w*S)),cv2.LINE_AA)
    w=max(.45,r*.024)
    marks(point(.02),point(1),w*1.5,c)
    if r<8:return
    styles=[
        [(.25,.31),(.46,.29),(.66,.22),(.81,.14)],
        [(.32,.32),(.43,.33),(.71,.18),(.8,.15)],
        [(.2,.17),(.4,.31),(.61,.27),(.77,.19),(.87,.105)],
        [(.28,.34),(.53,.24),(.69,.20)],
    ]
    for j,(u,v) in enumerate(styles[style]):
        if r<18 and j%2:continue
        v*=.78+.32*e
        for k in (1,-1):
            p=point(u)
            side=np.roll(spokes,k,axis=0)
            at=lambda d,y=0:np.rint(p+side*d+spokes*y).astype('i')
            marks(p,at(v),w*.84,c)
            if r>25 and v>.2:
                marks(at(v*.48),at(v*.48,v*.38),w*.64,c)
                if e>.38:marks(at(v*.72),at(v*.72,v*.21),w*.51,c)
    if r<22:return
    ring(.22,w*.83,c)
    if style in (1,3):ring(.34,w*.65,c)
    for origin in (.12,.68) if style!=2 else (.48,):
        for k in (-1,1):
            side=np.roll(spokes,k,axis=0)
            tip=np.rint(root+origin*spokes+.105*side).astype('i')
            marks(point(origin-.045),tip,w*.62,c)
            marks(tip,point(origin+.2),w*.62,c)
    if style==3:
        for tip in point(.975):cv2.circle(canvas,tuple(tip),round(S*w*1.2),c,-1,cv2.LINE_AA)

def field(p,r,band):
    rng=np.random.default_rng(1503)
    # RMS defines the softer contour beneath the attack peaks.
    smooth=ndimage.gaussian_filter1d(r,3.8)
    density=unit(ndimage.gaussian_filter1d(res(band[4],W),4)**.38)
    height=np.clip(67*p,0,67)
    yy=np.abs(np.arange(148)[:,None]-Y)
    def tint(amount,col):
        return amount[:,:,None]*np.array(col)
    base=np.zeros((148,W,3),'f')+bg
    # A fine, contiguous envelope behind the individual crystals retains each
    # 94 ms display bin including the last taper into silence.
    weight=(yy<=height)*(1-yy/90)
    depth=np.clip((.35*p+.65*r),.0,1)
    base+=tint(weight*(depth*.32+.055),(25,153,159))
    base+=tint(np.exp(-(yy/(1+smooth*58))**2)*smooth,(9,34,60))
    base+=tint(np.maximum(0,1-np.abs(yy-height)/1.65)*p,(66,158,161))
    base+=tint(np.exp(-(yy/3.9)**2)*smooth,(13,69,72))
    # Nucleation sites are local maxima, separated by the available growth
    # radius. Leave space for the conspicuous breaks in this particular take.
    growth=.29*ndimage.gaussian_filter1d(p,1.4)+.71*unit(smooth)
    peaks=signal.find_peaks(growth,distance=6)[0]
    taken=[]
    for j in peaks[np.argsort(-growth[peaks])]:
        if growth[j]<.085:continue
        a=pi/6+.49*sin(j*1.03)
        radius=min(67.,69*(growth[j]**1.64))
        for other,rad,*_ in taken:radius=min(radius,abs(other-j)*1.06-rad*.86)
        if radius<10:continue
        taken.append((j,radius,a,int(4*rng.random()),float(density[j])))
    # Use supersampled strokes to keep the branches fine at the final size.
    back=np.zeros((148*S,W*S,3),'uint8')
    for j in peaks:
        dy=(rng.random()-.5)*height[j]*1.5
        radius=min((height[j]-abs(dy))*.86,5+float(density[j])*14)
        if radius<4:continue
        branchwork(back,j,Y+dy,radius,rng.random(),int(rng.integers(4)),density[j],mix(lo,hi,float(rng.uniform(.12,.44))))
    front=np.zeros_like(back)
    spots=[]
    for j,radius,angle,style,d in sorted(taken,key=lambda v:v[1]):
        c=mix(hi,ink,.14+.77*min(1,radius/64))
        cy=Y+sin(j*.53)*min(12,max(0,height[j]-radius)*.55)
        branchwork(front,j,cy,radius,angle,style,d,c)
        for m in range(6):
            a=angle+m*pi/3
            spots.append((j+radius*cos(a),cy+radius*sin(a),radius/65))
    small=lambda p:cv2.resize(p,(W,148),interpolation=cv2.INTER_AREA).astype('f')
    detail=small(front)
    glass=small(back)
    base+=.7*glass+.36*cv2.GaussianBlur(glass,(7,7),2)
    base+=.77*detail+.33*cv2.GaussianBlur(detail,(9,9),1.6)
    for _ in range(1900):
        x=rng.integers(W)
        y=round(Y+(rng.random()*2-1)*height[x])
        base[y,x]+=np.array(hi)*rng.random()**2*.6
    return np.clip(base,0,255).astype('uint8'),spots

class Frost:
    def __init__(self,i,s,folder):
        self.duration=s['length']
        z=np.load(folder/'0.npz')
        p=unit(res(z['peaks'],W));r=unit(res(z['power'][0],W)**.5)
        self.bass=unit(ndimage.gaussian_filter1d(z['band'][0]**.45,2.4))
        self.treble=unit(ndimage.gaussian_filter1d(z['band'][4]**.37,3))
        top,self.tips=field(p,r,z['band'])
        spec=cv2.resize(np.array(Image.open(folder/'0mix.png'),dtype='f')/255,(W,160),interpolation=cv2.INTER_AREA)
        lut=np.column_stack([np.interp(np.linspace(0,1,256),[0,.29,.54,.76,.94,1],v) for v in zip(bg,lo,mid,hi,mix(hi,ink,.8),ink)]).astype('uint8')
        bottom=lut[np.clip((spec-.09)*301,0,255).astype('uint8')]
        self.centroid=148+ndimage.gaussian_filter1d((spec**3*np.arange(160)[:,None]).sum(0)/((spec**3).sum(0)+.0001),4)
        self.cold=np.vstack([cv2.convertScaleAbs(top,alpha=.75),cv2.convertScaleAbs(bottom,alpha=.76)])
        self.hot=np.vstack([cv2.addWeighted(top,1,cv2.GaussianBlur(top,(11,11),3),.14,0),cv2.addWeighted(bottom,1,cv2.GaussianBlur(bottom,(11,11),3),.115,0)])
        self.field=np.full((H,W+64,3),bg,'uint8')
        self.field[:,32:-32]=self.cold
        # A succession of stages of the ice catching light at the playhead.
        # Smooth across 42 px so a whole crystal brightens progressively.
        pad=23
        self.pad=pad
        self.diff=cv2.subtract(self.hot,self.cold)
        self.blend=np.linspace(1,0,2*pad+1,dtype='f')[None,:,None]
        rng=np.random.default_rng(20261223)
        self.snow=rng.random((84,4)).tolist()
        yy,xx=np.mgrid[-56:57,-56:57]
        self.shade=(.91*np.exp(-((yy*yy+xx*xx)/835)**1.62))[:,:,None].astype("f")
    def frame(self,t,energy):
        t=min(self.duration,t)
        q=t*(W-1)/self.duration;x=q+32
        j=round(q)
        i=min(len(self.bass)-1,round(100*t))
        bass=float(self.bass[i]);air=float(self.treble[i])
        im=self.field.copy()
        a=max(0,j-self.pad);b=min(W,j+self.pad+1)
        im[:,32:32+a]=self.hot[:,:a]
        im[:,32+a:32+b]+=(self.diff[:,a:b]*self.blend[:,a-j+self.pad:b-j+self.pad]).astype('uint8')
        # Only the frequency centroid and its diffuse light travel below the
        # waveform. The time scale remains visible all the way across.
        glow(im,x,206,136,225,mid,.19+.21*energy)
        glow(im,x,self.centroid[j],48,108,hi,.22+.20*bass)
        for u,v,r in self.tips:
            phase=(u-q)*.018
            if abs(phase)>=1:continue
            lum=(1-phase**2)**3*(.4+.6*air)*r
            if lum>.1:glow(im,u+32,v,13,13,fire,lum*.69)
        for u,v,s,d in self.snow:
            f=(d+t*(.14+.18*s))%1
            light=sin(f*pi)**1.6
            xx=x+(u-.5)*225+13*sin(6*v+f*3)-29*f
            yy=7+f*132+3*sin(t+v*6.28)
            if light>.04:glow(im,xx,yy,3 if s>.6 else 2,3 if s>.6 else 2,ink,light*(.15+.46*s))
        glow(im,x,Y,126,83,hi,.15+.09*air)
        # Keep the four-point light legible even at the centre of a large flake.
        l=max(0,j+32-56);h=min(W+64,j+32+57)
        mask=self.shade[:,l-j+24:h-j+24]
        patch=im[Y-56:Y+57,l:h]
        patch[:]=patch*(1-mask)+np.asarray(bg,dtype='f')*mask
        glow(im,x,Y,55,52,mid,.34+.20*air)
        glow(im,x,Y,25,25,hi,.44+.21*bass)
        glow(im,x,Y,13,13,ink,.39)
        rad=18+13*bass
        tips=[(x+rad*cos(m*pi/4)*(.215 if m%2 else 1),Y+rad*sin(m*pi/4)*(.215 if m%2 else 1)) for m in range(8)]
        cv2.fillPoly(im,[np.rint(np.array(tips)*256).astype('i')],ink,cv2.LINE_AA,8)
        return im
    def close(self):pass

def make():
    from film import Film
    return Film(N)
def render():
    from film import R
    import verify,hashlib,shutil
    f=make();s=f.s
    stored=read(D/'Performances'/N/'performance.json')
    assert s==stored, 'The timed words or mix changed'
    master=STAGE/'snow.mp4'
    R.encode(f,paths[N],master,STAGE)
    receipt=STAGE/'check.json'
    assert not verify.inspect_film(s,master,paths[N],receipt,N,MOVIE)
    FOLDER.mkdir(exist_ok=True)
    shutil.copyfile(master,FOLDER/MOVIE)
    assert hashlib.sha256((FOLDER/MOVIE).read_bytes()).hexdigest()==read(receipt)['sha256']
    for frame,name in [(144,'Card.png'),(2356,'Waveform.png')]:
        cap=cv2.VideoCapture(str(FOLDER/MOVIE));cap.set(cv2.CAP_PROP_POS_FRAMES,frame)
        ok,bgr=cap.read();assert ok;cap.release()
        rgb=bgr[:,:,::-1]
        Image.fromarray(rgb if name=="Card.png" else rgb[:444]).save(FOLDER/name)
    shutil.copyfile(receipt,FOLDER/'check.json')
if __name__=='__main__':
    if 'render' in sys.argv:render()
    else:
        f=make()
        for t in [4.8,36,78.53,139,168]:
            Image.fromarray(f.compose(t)[:444]).save(STAGE/(str(t)+'.png'))
        f.close()
