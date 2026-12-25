"""Wake, Village. A clock of starlight above a mirrored harbor.
The waveform, quay and spectrum share the recording's horizontal time axis.
All plates are drawn here. Animation is evaluated in song time, including seeks.
"""
from math import sin, cos, pi, exp
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from movements import W, H, glow, tau

DEPTH = 148
WIDTH = W + 64


def ramp(t, positions, colors):
    return np.stack([np.interp(t, positions, c) for c in zip(*colors)], -1)


def rgb(data):
    return np.clip(data, 0, 255).astype('uint8')


def village(sea, rms, rng):
    # Three receding quays. Long gaps between groups leave windows of water
    # between silhouettes. Only the last plate can occlude the lit arches.
    scale = 3
    art = cv2.resize(sea, (WIDTH*scale, DEPTH*scale))
    lamps = np.zeros(art.shape[:2], 'uint8')

    def poly(points, shade):
        cv2.fillPoly(art, [np.rint(np.array(points)*scale).astype('i')], shade)

    def box(l,t,r,b,shade):
        a,bp = (round(l*scale),round(t*scale)), (round(r*scale),round(b*scale))
        if shade is None:
            cv2.rectangle(lamps,a,bp,255,-1)
        else:
            cv2.rectangle(art,a,bp,shade,-1)
            cv2.rectangle(lamps,a,bp,0,-1)

    def roof(x,y,w,h,wall,slate,rim):
        pts = [(x-w,y),(x,y-h),(x+w,y)]
        poly(pts,slate)
        cv2.fillPoly(lamps,[np.rint(np.array(pts)*scale).astype('i')],0)
        poly([(x-w,y),(x,y-h),(x-w+1.6,y)],rim)
        box(x-w*.83,y,x+w*.83,149,wall)

    def tower(x,y,w,spire,wall,slate,rim):
        h = w*1.42
        box(x-w*.78,y-1,x+w*.78,149,wall)
        box(x-w*.72,y,x-w*.57,147,rim)
        box(x-w,y+h,x+w,y+h+1,slate)
        box(x-w,y+h+1,x+w,y+h+1.5,rim)
        for side in [-1,1]:
            cx = x+side*w*.31
            radius = w*.182
            a = (round(cx*scale),round((y+h*.34)*scale))
            cv2.circle(lamps,a,round(radius*scale),224,-1)
            box(cx-radius,y+h*.34,cx+radius,y+h*.83,None)
        box(x-w,y-2,x+w,y,slate)
        box(x-w,y-2,x+w,y-1.5,rim)
        tip = y-spire
        poly([(x-w*1.21,y-2),(x-w*.57,y-6),(x,tip),(x+w*.57,y-6),(x+w*1.21,y-2)],slate)
        poly([(x-w*1.21,y-2),(x-w*.57,y-6),(x,tip),(x-w*.34,y-5)],rim)
        box(x-.27,tip-5,x+.27,tip+2,wall)
        box(x-.61,tip-4,x+.61,tip-3,None)
        box(x-w*.12,y+h+5,x+w*.12,y+h+10,None)

    soft = gaussian_filter1d(rms,18)
    groups = np.array([92,264,488,673,895,1155,1370,1570,1791])
    for depth,(wall,slate,rim) in enumerate([
            ((22,67,87),(24,73,92),(51,115,126)),
            ((12,41,59),(13,47,65),(54,105,114)),
            ((8,25,41),(8,31,47),(30,72,82))]):
        x = -2.
        while x<WIDTH+16:
            w = rng.uniform(4,10)+depth*2.4
            d = min(abs(groups-x-24*depth))
            strength = exp(-(d/76)**2)
            y = (135+9*depth - strength*(19+17*soft[int(np.clip(x-32,0,W-1))])
                 + rng.uniform(-9,10))
            if rng.random()<.42:
                box(x+.28*w,y-w,x+.54*w,y,slate)
            roof(x,y,w,w*rng.uniform(.5,1.25),wall,slate,rim)
            if depth:
                for yy in np.arange(y+3,145,6):
                    for xx in np.arange(x-w*.60,x+w*.55,4):
                        if rng.random()<.34:
                            box(xx,yy,xx+.93,yy+rng.uniform(1.2,2.7),None)
            x += w*rng.uniform(1.18,2.05)
        if depth==0:
            for x in groups:
                for offset in rng.uniform(-85,75,4):
                    tower(x+offset,rng.uniform(88,113),rng.uniform(2.5,4.4),
                          rng.uniform(7,19),wall,slate,rim)
        if depth==1:
            for j,x in enumerate(groups):
                tower(x,[83,97,84,94,80,91,96,82,93][j],
                      [7,5,9,5,8,6,5,8,6][j],[16,20,22,10,19,15,16,21,13][j],
                      wall,slate,rim)
    dims = (WIDTH,DEPTH)
    art = cv2.resize(art,dims,interpolation=cv2.INTER_AREA)
    mask = cv2.resize(lamps,dims,interpolation=cv2.INTER_AREA).astype('f')/255
    soft = cv2.GaussianBlur(mask,(15,15),2.9)
    light = rgb(mask[:,:,None]*(255,185,93) + soft[:,:,None]*(388,206,75))
    return art,light


class Harbor:
    """Reflect the same town and lights that were just drawn above the plot.

    Water coordinates start half a pixel below the quay. Only reflected light
    moves. Spectral bins stay fixed in both time and frequency.
    """
    def __init__(self):
        count = H-DEPTH
        y,x = np.mgrid[:count,:WIDTH].astype('f')
        self.x = x
        self.y = DEPTH-1-y
        # Compress short ripples towards the shore and cross the wave fronts.
        # Sample along x at lower resolution because the fronts are long.
        u = x[:,::6]
        v = y[:,::6]
        dist = 34*np.log1p(v/34)
        rng = np.random.default_rng(81)
        self.swells = []
        for kx,ky,rate,gain in [(.052,1.06,1.73,.58),(-.073,1.66,2.32,.47),
                                (.123,2.26,3.12,.38),(-.176,2.7,3.67,.26),
                                (-.031,.43,1.09,.52),(.097,1.35,1.92,.35)]:
            noise = cv2.resize(rng.normal(size=(14,45)).astype('f'),
                               (u.shape[1],count),interpolation=cv2.INTER_CUBIC)
            phase = u*kx+dist*ky+.22*ky*v+noise*1.65
            self.swells.append((np.cos(phase)*gain,np.sin(phase)*gain,rate))
        fade = np.clip(y/10,0,1)
        self.sway = (.67+.011*y)*fade
        self.chop = (.46+.014*y)*fade
        border = np.clip(np.minimum(x,WIDTH-1-x)/32,0,1)
        def shade(amount, tint):
            return rgb((border*amount)[:,:,None]*np.array(tint,dtype='f'))
        # Let the bass come through in the foreground. Keep the silhouette
        # legible in the high registers and let each lit window carry farther.
        film = np.interp(y,[0,30,65,82,105,145],[.88,.82,.72,.58,.2,0])
        self.coat = shade(film,(226,240,255))
        self.data = 255-shade(film,(202,213,224))
        self.glints = shade(np.exp(-y/132), (24,54,65))
        self.strength = shade(1-.0028*y,(249,224,208))

    def surface(self, t):
        t *= .68
        a,b,rate = self.swells[0]
        slope = cv2.addWeighted(a,cos(rate*t),b,sin(rate*t),0)
        for a,b,rate in self.swells[1:]:
            slope += cv2.addWeighted(a,cos(rate*t),b,sin(rate*t),0)
        sideways = cv2.Sobel(slope,cv2.CV_32F,1,0,ksize=3,scale=.21)
        size = (WIDTH,H-DEPTH)
        slope = cv2.resize(slope,size,interpolation=cv2.INTER_CUBIC)
        sideways = cv2.resize(sideways,size,interpolation=cv2.INTER_CUBIC)
        maps = cv2.convertMaps(self.x+self.sway*sideways,self.y+self.chop*slope,cv2.CV_16SC2)
        return maps,slope

    def paint(self, im, lamps, t, clock, intensity):
        top,water = im[:DEPTH],im[DEPTH:]
        maps,slope = self.surface(t)
        reflected = cv2.remap(top,*maps,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        cv2.multiply(water,self.data,scale=1/255,dst=water)
        cv2.add(water,cv2.multiply(reflected,self.coat,scale=1/255),dst=water)
        # Reflect the points of light a second time through neighbouring
        # facets of the water. This makes short broken strokes on the crests.
        spread = cv2.GaussianBlur(lamps,(9,19),1.55,sigmaY=3.6)
        trails = cv2.remap(spread,*maps,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        facet = np.clip((slope-.28)*.86,0,1)**2
        gleam = cv2.cvtColor(rgb(facet*255),cv2.COLOR_GRAY2RGB)
        cv2.add(water,cv2.multiply(gleam,self.glints,scale=1/255),dst=water)
        lamp = cv2.multiply(trails,self.strength,scale=1/255)
        cv2.addWeighted(water,1,lamp,1.04,0,dst=water)
        cv2.add(water,cv2.multiply(lamp,gleam,scale=3.25/255),dst=water)

        # One path of scattered starlight. Keep its axis on the original clock.
        l = max(0,int(clock)-120)
        r = min(WIDTH,int(clock)+121)
        patch = water[:,l:r]
        y = DEPTH-self.y[:,l:r]
        f = slope[:,l:r]
        dx = (self.x[:,l:r]-clock+f*(1.6+.048*y))/(8.5+.21*y)
        lane = np.exp(-dx*dx)
        strength = .11+.79*np.exp(-((f-.52)/.37)**2)+.39*facet[:,l:r]
        strength *= lane*(.33+.81*np.exp(-((y-74)/61)**2))*intensity
        cv2.add(patch,rgb(strength[:,:,None]*(225,161,76)),dst=patch)


def beacon():
    # Premixed light, sampled at subpixel positions as it glides. No solid
    # sprite edge or separate outline. The core stays at a constant height.
    y,x = np.mgrid[-78:79,-138:139].astype('f')
    r = np.hypot(x,y)
    core = np.exp(-(r/5.1)**2)
    corona = np.exp(-r/11)
    flare = np.exp(-abs(x)/23-(y/1.28)**2)+np.exp(-abs(y)/12-(x/1.19)**2)
    fine = np.exp(-r/9.4-((abs(x)-abs(y))/1.5)**2)
    haze = np.exp(-(x/49)**2-(y/42)**2)
    return (core[:,:,None]*(376,416,422)+corona[:,:,None]*(392,252,94)
            +flare[:,:,None]*(314,281,183)+fine[:,:,None]*(177,133,78)
            +haze[:,:,None]*(131,62,12)).astype('f')


class Tide:
    def __init__(self, m, spectrum):
        rng = np.random.default_rng(9021)
        self.clock = m

        x = np.arange(WIDTH)
        y = np.arange(DEPTH)[:,None]
        peaks = np.pad(m.p,32)
        rms = np.pad(m.r,32)

        center = 36
        # Refracted light under a surface with a fine short swell.
        waves = (np.sin(x*.063+.048*y) + .49*np.cos(.163*x-.034*y)
                 + .33*np.cos(x*.36-.07*y))
        rays = np.interp(x+y*.41,x,gaussian_filter1d(rng.normal(size=WIDTH),2)*1.55)
        sky = ramp(y,[0,14,36,58,95,147],[(9,19,33),(12,32,52),(35,106,133),
                                          (31,121,149),(20,69,97),(7,19,32)])
        water = sky + ((.78*rays+.25*waves)*np.exp(-abs(y-48)/56))[:,:,None]*(13,43,45)
        water += (rng.standard_normal((DEPTH,WIDTH))*.91)[:,:,None]*(1,2,2)
        # At each exact time bin the upper edge is the peak, the underside RMS.
        edge = center-31*peaks
        below = center+24*rms
        depth = np.where(y<center,(center-y)/(32*peaks+.82),(y-center)/(24*rms+.82))
        liquid = np.exp(-.87*depth**2)
        water += liquid[:,:,None]*(29,65,70)
        water += ((depth<1)*(.64+.34*waves))[:,:,None]*(27,62,52)
        water += np.exp(-((y-edge)/1.02)**2)[:,:,None]*(112,144,114)
        water += np.exp(-((y-below)/1.3)**2)[:,:,None]*(46,78,56)
        water += np.exp(-((y-center-.94*waves)/2.4)**2)[:,:,None]*(88,86,67)
        water += (np.exp(-((y-center)/10)**2)*(.55+.35*waves))[:,:,None]*(51,45,27)
        for k in range(3):
            fil = gaussian_filter1d(peaks, 2+k*4)
            h = center-26*fil+3.6*np.sin(x*.043+k*2+fil)
            water += np.exp(-((y-h)/.74)**2)[:,:,None]*(37,45,34)
        sea,self.light = village(rgb(water),rms,rng)
        for _ in range(1150):
            u = rng.integers(WIDTH)
            v = rng.integers(53,147)
            glow(sea,u,v,int(rng.integers(2,4)),2,(140,224,251),rng.random()**3*.73)
        self.base = np.full((H,WIDTH,3),m.pal[0],'uint8')
        self.base[:DEPTH] = sea
        self.base[DEPTH:,32:-32] = spectrum
        self.past = self.base.copy()
        self.base[:DEPTH] = cv2.convertScaleAbs(sea,alpha=.92)
        self.base[DEPTH:] = cv2.convertScaleAbs(self.base[DEPTH:],alpha=.78)
        self.past[DEPTH:] = cv2.addWeighted(self.past[DEPTH:],1,
                                           cv2.GaussianBlur(self.past[DEPTH:],(9,9),2),.09,0)
        border = np.clip(np.minimum(x,WIDTH-1-x)/32,0,1)
        for p in (self.base,self.past):
            for col in np.flatnonzero(border<1):
                p[:,col] = rgb(p[:,col]*border[col]+np.array(m.pal[0])*(1-border[col]))
        # Glints on the crest of the waveform.
        self.shine = []
        for scale in (1,2):
            noise = rng.normal(size=(22,620)).astype('f')
            noise = cv2.resize(noise,(WIDTH+2,61),interpolation=cv2.INTER_CUBIC)
            power = np.maximum(0,noise-.26)**1.7 * np.exp(-((y[:61]-36)/(9*scale))**2)
            self.shine.append(rgb(power[:,:WIDTH,None]*(21,20,16)))
        self.harbor = Harbor()
        self.beacon = beacon()
        self.next_pixel = np.roll(self.beacon,1,axis=1)
        self.edge = np.tile(np.sin(np.linspace(0,pi/2,23))**2,(H,1))[:,:,None]
        self.columns = np.arange(WIDTH,dtype='f')
        self.hz = np.arange(len(m.energy))/100
        self.particles = [(rng.uniform(-1,1),rng.random(),rng.uniform(.17,.5),
                           rng.uniform(.55,1.5),rng.uniform(0,tau)) for _ in range(78)]
        # Use a smoothed envelope for light, never for the path or clock.
        self.luma = gaussian_filter1d(.52*m.energy+.48*m.basebass,14)

    def lights(self, top, clock):
        dx = self.columns-clock
        f = np.clip(.5-dx/29,0,1)
        f = f*f*(3-2*f)
        front = .07+.89*f+.55*np.exp(-(dx/26)**2)
        lamps = cv2.multiply(self.light, np.tile(front[None,:,None],(DEPTH,1,3)),
                             dtype=cv2.CV_8U)
        cv2.add(top,lamps,dst=top)
        return lamps

    def guide(self, top, t, clock, intensity):
        # Accumulate the motes on a local layer at 4x. Fade both ends of each
        # trajectory so a new particle never pops into view at the waterline.
        x = int(clock)
        l,r = max(0,x-138),min(WIDTH,x+139)
        sparks = np.zeros((DEPTH*4,(r-l)*4,3),'uint8')
        for j,(bias,seed,speed,size,angle) in enumerate(self.particles):
            f = (seed+t*speed)%1
            u = clock-l+90*bias*(.51+.53*f)+6*sin(angle+9*f)
            v = 137-f*(97+16*cos(angle))
            power = sin(pi*f)**.8*(.78+.22*sin(11*f+angle))*intensity
            tone = (255,196,87) if j%3 else (170,239,255)
            if u<-3 or u>r-l+3:
                continue
            cv2.circle(sparks,(round(u*4),round(v*4)),round(size*4),
                       tuple(round(c*power) for c in tone),-1,cv2.LINE_AA)
        specks = cv2.resize(sparks,(r-l,DEPTH),interpolation=cv2.INTER_AREA)
        bloom = cv2.GaussianBlur(specks,(13,13),2.3)
        patch = top[:,l:r]
        cv2.addWeighted(patch,1,bloom,2.85,0,dst=patch)
        cv2.add(patch,specks,dst=patch)
        offset = l-x+138
        f = clock-x
        flare = cv2.addWeighted(self.beacon,1-f,self.next_pixel,f,0)
        start = len(flare)//2-73
        cv2.addWeighted(patch,1,flare[start:start+DEPTH,offset:offset+r-l],intensity,0,
                        dst=patch,dtype=cv2.CV_8U)

    def frame(self, t, energy):
        m = self.clock
        t = min(t,m.duration)
        clock = 32+(W-1)*t/m.duration
        x = round(clock)
        im = self.base.copy()
        im[:,:x] = self.past[:,:x]
        top = im[:DEPTH]
        lamps = self.lights(top,clock)
        for tex,speed in zip(self.shine,(16.1,-12.7)):
            shift = (speed*t)%WIDTH
            a = int(shift)
            f = shift-a
            spec = cv2.addWeighted(tex,1-f,np.roll(tex,-1,axis=1),f,0)
            cv2.add(top[:61],np.roll(spec,a,axis=1),dst=top[:61])
        intensity = .82+.3*np.interp(t,self.hz,self.luma)
        self.guide(top,t,clock,intensity)
        self.harbor.paint(im,lamps,t,clock,intensity)
        for end in (im[:,:23],im[:,::-1][:,:23]):
            end[:] = end*self.edge+m.pal[0]*(1-self.edge)
        return im
