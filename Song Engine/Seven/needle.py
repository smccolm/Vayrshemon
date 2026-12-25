"""A sailmaker's needle. The point is the clock, the eye carries two lengths of silk."""
from math import sin, cos, exp
import cv2
import numpy as np
from movements import glow, star, mix, tau


def steel():
    # Horizontal at 4x, point at the origin. Two differently coloured reflections
    # meet along the bevel. Cut the eye through the metal before downsampling.
    v, u = np.mgrid[-32:33, -352:9] / 4
    s = -u
    r = np.interp(s, [0, 15, 28, 53, 61, 69, 79, 81], [0, 1.35, 2.13, 2.53, 4.5, 5.28, 5.45, 5.24])
    outer = np.hypot(np.maximum(0, s-80), v) <= r
    eye = np.hypot(s-np.clip(s, 64, 78), v) < 2.86
    mask = (outer & ~eye & (s >= 0)).astype('uint8')*255
    ramp = np.array([[255,235,178],[255,255,254],[255,255,254],[172,190,211],
                     [87,78,96],[169,103,48],[255,221,146],[255,250,212]])
    phase = v/np.maximum(.01, r) + .15*np.sin(.13*s)
    rgb = np.stack([np.interp(phase, [-1,-.7,-.36,.07,.23,.42,.76,1], c) for c in ramp.T], -1)
    rgb[(abs(v)<3.46) & (s>61) & (s<81)] = (255,230,175)
    edge = cv2.GaussianBlur(cv2.dilate(mask, np.ones((10,10),'uint8')), (9,9), 2)
    alpha = np.maximum(mask, .78*edge)
    rgba = np.dstack((np.where(mask[:,:,None]>0,rgb,(29,11,24)),alpha))
    rgba[:,:,:3] *= alpha[:,:,None]/255
    return cv2.GaussianBlur(rgba.astype('uint8'),(7,7),1.24)


class Needle:
    def __init__(self, movement):
        self.body = steel()
        self.hits = movement.hits
        u = np.linspace(0,1,65)[:,None]
        self.bezier = np.hstack(((1-u)**3, 3*(1-u)**2*u, 3*(1-u)*u*u, u**3))

    def draw(self, im, clock, t, energy, fire, ink):
        # Smooth the approach and withdrawal. A short scatter of light is
        # released only when the point meets the weave.
        hits = self.hits
        i = hits.searchsorted(t)
        age = t-hits[i-1] if i else 10.
        next_hit = hits[i]-t if i<len(hits) else 10.
        strike = exp(-((age-.05)/.115)**2)+exp(-((next_hit+.05)/.115)**2)
        y = 81+6*sin(4.1*t)+10*strike
        theta = .69+.105*sin(2.2*t)+.09*strike
        entry = max(0., 1-(clock-32)/59)**2
        theta += entry*(1.28-theta)
        y += 19*entry
        c, s = cos(theta), sin(theta)
        x0 = int(clock)-218
        x = clock-x0
        glow(im[:148],clock,y,63,38,fire,.48)
        layer = cv2.copyMakeBorder(im[:148,max(0,x0):int(clock)+32],
                                   0,0,max(0,-x0),0,cv2.BORDER_CONSTANT)
        ex, ey = x-77*c, y-77*s

        def silk(points, color):
            xy = np.rint((self.bezier@points)*16).astype('i')
            cv2.polylines(layer,[xy+np.array([0,17],'i')],False,(114,48,24),1,cv2.LINE_AA,4)
            cv2.polylines(layer,[xy],False,color,1,cv2.LINE_AA,4)

        # The far end sinks into the warp. The near end crosses the lip of the eye.
        silk([(x-186,74), (x-121,103+10*sin(t*1.9)), (ex-38,ey-36), (ex,ey)],
             (255,201,91))

        transform = np.array([[c/4,-s/4,x-88*c+8*s],[s/4,c/4,y-88*s-8*c]])
        metal = cv2.warpAffine(self.body,transform,(250,148),flags=cv2.INTER_LINEAR)
        matte = cv2.cvtColor(255-metal[:,:,3],cv2.COLOR_GRAY2RGB)
        cv2.add(cv2.multiply(layer,matte,scale=1/255),metal[:,:,:3],dst=layer)
        silk([(ex,ey),(ex-19,ey-1),(ex-7,ey+28+5*sin(t*2.5)),(ex-46,ey+34)],
             (255,242,187))
        d = 40+27*sin(t*3)
        glow(layer,x-d*c,y-d*s,9,9,(255,245,214),.58)
        glow(layer,x,y,21,21,fire,.47+.34*strike)
        star(layer,x,y,8+4*strike,ink)
        for j in range(16):
            f = (t*(1.04+j%3*.22)+j*.618)%1
            u = x-53*f+9*sin(j*7+4*f)*f
            v = y+42*f*cos(13*j)+9*f*f
            glow(layer,u,v,4,4,fire,(1-f)*(.53+energy))
            if f<.57:
                star(layer,u,v,1.8*(1-f),mix(fire,ink,1-f),offset=j*tau/17)
        im[:148,max(0,x0):int(clock)+32] = layer[:,max(0,-x0):]
