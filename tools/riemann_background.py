"""Engrave part of the logarithmic surface of L(s, chi_-4) on a Gaussian-field plate.

Run with Python, NumPy, SciPy and Pillow. For example:
    python tools/riemann_background.py "Riemann - Logarithmic Surface.png"

For the primitive character with values 1, 0, -1, 0 on the residue classes
1, 2, 3, 0 modulo 4, L(s, chi_-4) is the Dirichlet beta function. It is the
nontrivial factor in zeta_Q(i)(s) = zeta(s) * beta(s).
See https://www.lmfdb.org/NumberField/2.0.4.1 .
The surface is parametrized by
s = sigma + it and Z = PITCH * Im(log beta(s)) / (2 pi)
- RADIAL_RELIEF * log(abs(beta(s))), including the lifts.
Lengths along t and sigma use different fixed scales for the plate. The two
modulus cuts and the elliptic observation window expose the sheets' edges.
Fine contours are equally spaced in log modulus and in argument. The flat
plane below uses the identical complex coordinates and function.
"""

import argparse
from math import factorial, pi
from pathlib import Path

import numpy as np
from PIL import Image, PngImagePlugin
from scipy import ndimage, special
from scipy.optimize import brentq


TAU = 2 * pi
TS, SS = -1.02, 1.80
TC = 9.46
PITCH = 1.35
RADIAL_RELIEF = -.76
ZLO, ZHI = .12, 2.76
RLO, RHI = .155, 1.54
SINE = .62
COS = -(1-SINE**2)**.5
CAMERA = 11.8
EYE_HEIGHT = 4.85
LIGHT_U, LIGHT_V = .55, .83


def beta(s, terms=100):
    """Euler transform of 1 - 3**-s + 5**-s - ..., with binomial survival weights."""
    n = np.arange(terms)
    weights = special.bdtrc(n, terms, .5) * (-1.)**n
    powers = np.log(2*n + 1)
    s = np.asarray(s)
    return np.sum(weights * np.exp(-s[..., None] * powers), axis=-1)


def hurwitz_difference(s):
    """Independent Euler--Maclaurin evaluation of 4**-s (zeta(s,1/4)-zeta(s,3/4))."""
    def tail(q):
        x = 32 + q
        result = sum((j+q)**(-s) for j in range(32))
        result += x**(1-s)/(s-1) + .5*x**(-s)
        product = s
        bernoulli = special.bernoulli(20)
        for k in range(1,11):
            coefficient = bernoulli[2*k]/factorial(2*k)
            result += coefficient * product * x**(-s-2*k+1)
            product *= (s+2*k-1)*(s+2*k)
        return result
    return 4**(-s)*(tail(.25)-tail(.75))


def verify():
    check = [complex(x,t) for x in (-2., -.5, .5, 1.25, 3.) for t in (3., 6.02, 10.24, 13., 17., 23.)]
    error = max(abs(beta(s)-hurwitz_difference(s))/max(1,abs(beta(s))) for s in check)
    assert error < 2e-10 and abs(beta(1)-pi/4) < 1e-14
    def hardy(t):
        s = .5+1j*t
        phase = special.loggamma((s+1)/2).imag + .5*t*np.log(4/pi)
        return (np.exp(1j*phase)*beta(s)).real
    roots = [brentq(hardy,a,b,xtol=1e-14) for a,b in ((5.8,6.3),(10.,10.4),(12.8,13.2))]
    residual = max(abs(hurwitz_difference(.5+1j*t)) for t in roots)
    assert residual < 1e-12
    theta = np.linspace(0,TAU,4097)
    boundary = .5+2.82/SS*np.cos(theta) + 1j*(TC+5.45/abs(TS)*np.sin(theta))
    f = beta(boundary)
    increments = np.angle(f[1:]/f[:-1])
    assert abs(increments).max()<.1 and abs(increments.sum()/TAU-3)<1e-12
    print('Three critical-line ordinates:', ', '.join(f'{x:.10f}' for x in roots),
          f'| independent residual {residual:.2e} | evaluation agreement {error:.2e}', flush=True)
    return roots


class Field:
    """Tensor-product beta grid. Separability of n**(-sigma-it) needs only two exponent tables."""

    def __init__(self):
        self.sigma = np.linspace(-3.5, 5., 901)
        self.t = np.linspace(-8., 27., 2401)
        n = np.arange(100)
        logs = np.log(2*n+1)
        weights = special.bdtrc(n, 100, .5) * (-1.)**n
        real = weights * np.exp(-self.sigma[:,None]*logs)
        phase = np.exp(-1j*logs[:,None]*self.t)
        f = real @ phase
        df = (-real*logs) @ phase
        self.arrays = [ndimage.spline_filter(v, output=np.float64) for v in
                       (f.real, f.imag, df.real, df.imag)]

    def at(self, u, v, derivative=False):
        ts = u/TS + TC
        sig = v/SS + .5
        indices = np.stack(((sig-self.sigma[0])/(self.sigma[1]-self.sigma[0]),
                            (ts-self.t[0])/(self.t[1]-self.t[0])))
        def sample(index):
            return ndimage.map_coordinates(self.arrays[index], indices, order=3,
                                           mode='nearest', prefilter=False)
        f = sample(0) + 1j*sample(1)
        return (f, sample(2) + 1j*sample(3)) if derivative else f


def smooth(lo, hi, x):
    a = np.clip((x-lo)/(hi-lo), 0, 1)
    return a*a*(3-2*a)


def from_view(x, d):
    return COS*x + SINE*d, -SINE*x + COS*d


def aperture(u, v):
    return (u/5.45)**2 + (v/2.82)**2


def camera(width, height):
    return width*1.085, width*.512, height*.275


def visible_depth(field, width, height):
    """Painter's sweep through vertical planes. Nearer valid intersections replace farther ones."""
    lens, cx, cy = camera(width, height)
    x = (np.arange(width)+.5-cx)/lens
    columns = np.arange(width)
    dmap = np.full((height,width), np.nan, dtype=np.float32)
    zmap = np.empty_like(dmap)
    depths = np.linspace(5.45, -5.45, max(width//2,640))
    layers = np.arange(-1,5)
    old = None
    for depth in depths:
        distance = CAMERA+depth
        u,v = from_view(x*distance,depth)
        f = field.at(u,v)
        phi = np.angle(f)/TAU
        mag = abs(f)
        rad = aperture(u,v)
        if old is not None:
            last_d, last_phi, last_m, last_r = old
            delta = phi-last_phi
            delta -= np.rint(delta)
            for layer in layers:
                lift0 = PITCH*(last_phi + layer)
                lift1 = lift0 + PITCH*delta
                z0 = lift0-RADIAL_RELIEF*np.log(np.maximum(last_m,1e-9))
                z1 = lift1-RADIAL_RELIEF*np.log(np.maximum(mag,1e-9))
                keep = ((np.maximum(lift0,lift1)>=ZLO) & (np.minimum(lift0,lift1)<=ZHI)
                        & (np.minimum(last_r,rad)<1.) & (np.maximum(last_m,mag)>RLO)
                        & (np.minimum(last_m,mag)<RHI))
                if not np.any(keep):
                    continue
                ix = columns[keep]
                y0 = cy + lens*(EYE_HEIGHT-z0[ix])/(CAMERA+last_d)
                y1 = cy + lens*(EYE_HEIGHT-z1[ix])/distance
                low = np.maximum(np.ceil(np.minimum(y0,y1)-.5).astype(int), 0)
                high = np.minimum(np.floor(np.maximum(y0,y1)-.5).astype(int), height-1)
                count = np.maximum(0,high-low+1)
                if not count.any():
                    continue
                i = np.repeat(np.arange(len(ix)),count)
                iy = np.repeat(low-np.cumsum(count)+count,count) + np.arange(len(i))
                interp = (iy+.5-y0[i])/(y1[i]-y0[i])
                j = ix[i]
                z = z0[j]+interp*(z1[j]-z0[j])
                m = last_m[j]+interp*(mag[j]-last_m[j])
                r = last_r[j]+interp*(rad[j]-last_r[j])
                lift = lift0[j]+interp*(lift1[j]-lift0[j])
                ok = (lift>=ZLO)&(lift<=ZHI)&(m>=RLO)&(m<=RHI)&(r<=1.)&(z>.05)
                dmap[iy[ok],j[ok]] = last_d + interp[ok]*(depth-last_d)
                zmap[iy[ok],j[ok]] = z[ok]
        old = depth, phi, mag, rad
    return dmap,zmap


def ruled(p, width, footprint):
    """Pixel-integrated periodic incision. Dense, distant cuts converge to a tint."""
    w = np.maximum(footprint,.012)
    def primitive(t):
        n = np.floor(t+.5)
        return n*width + np.clip(t-n+width*.5,0,width)
    return np.clip((primitive(p+w*.5)-primitive(p-w*.5))/w,0,1)


def cut(p, weight, footprint, max_pixels):
    """Limit the physical width of an engraved cut where intrinsic coordinates spread out."""
    return ruled(p,np.minimum(weight,footprint*max_pixels),footprint)


def shadow_grid(field):
    """Parallel light from upper left. Walk the 3-D surface down onto a shadow grid."""
    us, vs = np.linspace(-9,9,501), np.linspace(-6,6,341)
    zs = np.linspace(0,4.38,201)
    u,v = np.meshgrid(us,vs)
    f = field.at(u,v)
    phi = np.angle(f)/TAU
    use = (aperture(u,v)<1)&(abs(f)>RLO)&(abs(f)<RHI)
    cover = np.zeros_like(u,dtype='f')
    grid = np.empty((len(zs),*u.shape), dtype='f')
    dz = zs[1]-zs[0]
    shift = (-LIGHT_V*dz/(vs[1]-vs[0]),-LIGHT_U*dz/(us[1]-us[0]))
    for i in range(len(zs)-1,-1,-1):
        cover = ndimage.shift(cover,shift,order=1,mode='constant',prefilter=False)
        cover = ndimage.gaussian_filter(cover,.38)
        grid[i] = cover
        z = zs[i]
        lift = z+RADIAL_RELIEF*np.log(np.maximum(abs(f),1e-9))
        hit = abs((phi-lift/PITCH+.5)%1-.5) < dz*.76/PITCH
        cover = np.maximum(cover, (hit & use & (lift>=ZLO) & (lift<=ZHI) & (z>.05)).astype('f'))
    return grid,us,vs,zs


def render(width, height):
    field = Field()
    shadows,us,vs,zs = shadow_grid(field)
    dmap,zmap = visible_depth(field,width,height)
    lens,cx,cy = camera(width,height)
    # Back-project sampled visible pixels and check their defining logarithm
    # against a fresh series evaluation, independently of the interpolated grid.
    sj,si = np.nonzero(np.isfinite(dmap[::37,::37]))
    sj,si = 37*sj,37*si
    depth,z = dmap[sj,si],zmap[sj,si]
    u,v = from_view((si+.5-cx)*(CAMERA+depth)/lens,depth)
    check = beta(.5+v/SS+1j*(TC+u/TS))
    lift = (z+RADIAL_RELIEF*np.log(abs(check)))/PITCH
    cycles = (lift-np.angle(check)/TAU+.5)%1-.5
    assert np.quantile(abs(cycles),.99) < .009
    out = np.full((height,width),255,dtype=np.uint8)
    # Work in horizontal strips to keep the full print-size render within laptop memory.
    for ystart in range(max(0,int(cy)),height,96):
        ys = np.arange(ystart,min(ystart+96,height))[:,None]+.5
        xs = np.arange(width)[None,:]+.5
        dep = dmap[ystart:ystart+len(ys)]
        obj = np.isfinite(dep)
        floor_d = EYE_HEIGHT*lens/np.maximum(ys-cy,1) - CAMERA
        d = np.where(obj,dep,floor_d)
        z = np.where(obj,zmap[ystart:ystart+len(ys)],0.)
        u,v = from_view((xs-cx)*(CAMERA+d)/lens,d)
        inside = (u>-10)&(u<16)&(v>-6.7)&(v<7.6)
        if not np.any(inside):
            continue
        coords = np.nonzero(inside)
        u,v,z,d,obj = (a[coords] for a in (u,v,z,d,obj))
        f,der = field.at(u,v,derivative=True)
        rho = np.maximum(abs(f),1e-8)
        log_r, theta = np.log(rho), np.angle(f)/TAU
        slope = der/(f+1e-16)
        zu = (PITCH/TAU*slope.real+RADIAL_RELIEF*slope.imag)/TS
        zv = (PITCH/TAU*slope.imag-RADIAL_RELIEF*slope.real)/SS
        normal = np.sqrt(1+zu**2+zv**2)
        dot = (1-LIGHT_U*zu-LIGHT_V*zv)/normal / np.sqrt(1+LIGHT_U**2+LIGHT_V**2)
        slope_d = zu*SINE+zv*COS
        slope_x = zu*COS-zv*SINE
        screen_x = (xs[0,coords[1]]-cx)/lens
        screen_y = (ys[coords[0],0]-cy)/lens
        # Sign of view-normal product, needed to light the underside differently.
        view = (screen_y+slope_d+slope_x*screen_x)/normal
        shade_at = np.stack((np.clip(z+.085,0,zs[-1])/(zs[1]-zs[0]),
                             (v-vs[0])/(vs[1]-vs[0]),(u-us[0])/(us[1]-us[0])))
        shade = ndimage.map_coordinates(shadows,shade_at,order=1,mode='constant',prefilter=False)
        shade = np.clip(shade,0,1)
        shade_floor = np.clip(shade,0,1)
        dark = np.where(view>=0,.055+.92*(1-np.maximum(dot,0)**1.6),.68+.24*np.maximum(dot,0))
        dark = np.clip(dark + .34*shade,0,1)
        # Derivatives of both contour coordinates in screen pixels, on the intersected surface.
        tt = (CAMERA+d)/lens
        denom = screen_y + slope_d+slope_x*screen_x
        denom = np.where(abs(denom)<.004,np.copysign(.004,denom),denom)
        dx_x = tt*(1-screen_x*slope_x/denom)
        dd_x = -tt*slope_x/denom
        dd_y = -tt/denom
        dx_y = screen_x*dd_y
        def footprint(gu,gv):
            gx,gd = gu*COS-gv*SINE,gu*SINE+gv*COS
            return np.hypot(gx*dx_x+gd*dd_x,gx*dx_y+gd*dd_y)
        fp_r = footprint(-slope.imag/TS,slope.real/SS)
        fp_p = footprint(slope.real/(TS*TAU),slope.imag/(SS*TAU))
        unit = width/1250
        major = cut(log_r*4, .08+.10*dark, fp_r*4, 1.35*unit)
        contour = cut(log_r*30, .08+.50*dark, fp_r*30, (.75+.80*dark)*unit)
        cross = cut(theta*84, .08+.30*dark, fp_p*84, .95*unit)*smooth(.22,.85,dark)
        ink = 1-(1-.90*contour)*(1-.81*cross)*(1-.85*major)
        sheen = np.clip((1-dark)**3,0,1)
        spiral = cut(theta*49+log_r*8,.065+.34*dark,
                       footprint((49*slope.real/TAU-8*slope.imag)/TS,
                                 (49*slope.imag/TAU+8*slope.real)/SS), .83*unit)
        ink = 1-(1-ink)*(1-.80*spiral*smooth(.45,.96,dark))
        # Fine plate hatching follows Re(a*s + b*log(beta(s))). Its linear term
        # sustains the texture even where equipotentials are far apart.
        flowing = 10.5*u+8.2*v+6.3*log_r+9*theta
        flow_fp = footprint(10.5 + (9*slope.real/TAU-6.3*slope.imag)/TS,
                            8.2 + (9*slope.imag/TAU+6.3*slope.real)/SS)
        hairline = cut(flowing,.13+.27*dark,flow_fp,(.47+.45*dark)*unit)
        ink = 1-(1-ink)*(1-hairline*(.13+.76*dark)*smooth(.12,.68,dark))
        # A finer family of curved strokes shades the metal between the named isolines.
        fine_p = 96*log_r + 14*u - 8*v + 5*theta
        fine_fp = footprint(14+(5*slope.real/TAU-96*slope.imag)/TS,
                            -8+(5*slope.imag/TAU+96*slope.real)/SS)
        fine = cut(fine_p,.08+.34*dark,fine_fp,(.42+.30*dark)*unit)
        ink = 1-(1-ink)*(1-fine*(.20+.67*dark))
        surface = (246-99*dark-24*shade+9*sheen) * (1-(.64+.33*dark)*ink)
        # Stronger etched lip on the mathematically defined edges and observation window.
        edge = np.minimum.reduce([(rho-RLO)/.024,(RHI-rho)/.021,
                                  (1-aperture(u,v))/.015,(z+RADIAL_RELIEF*log_r-ZLO)/.016,
                                  (ZHI-z-RADIAL_RELIEF*log_r)/.016])
        surface *= .60+.40*smooth(.05,1.0,edge)
        surface = np.minimum(surface,246-99*np.exp(-abs(view)/.025))
        floor_fade = np.exp(-((u-.2)/9)**4-(v/4.55)**4)
        floor_fade *= smooth(-6.5,-4.0,v)*(1-smooth(4.8,7.4,v))
        floor_fade *= smooth(-10,-8.,u)*(1-smooth(12.,16.,u))
        # The orthographic engraving of the same two families on the ground, in perspective.
        dd_y_floor = -tt/np.maximum(screen_y,.025)
        def ground_fp(gu,gv):
            gx,gd = gu*COS-gv*SINE,gu*SINE+gv*COS
            return np.hypot(gx*tt,(gd+gx*screen_x)*dd_y_floor)
        gr = ground_fp(-slope.imag/TS,slope.real/SS)
        gp = ground_fp(slope.real/(TS*TAU),slope.imag/(SS*TAU))
        ground_lines = (76*cut(log_r*18,.15,gr*18,.78*unit)
                        + 100*cut(log_r*3,.10,gr*3,1.12*unit)
                        + 52*cut(theta*48,.12,gp*48,.67*unit)
                        + 58*cut(theta*8,.12,gp*8,1.0*unit))
        critical = np.exp(-(v/.019)**2)
        floor_hatch = cut(19*u-17*v+2*log_r,.27,
                          ground_fp(19-2*slope.imag/TS,-17+2*slope.real/SS),.9*unit)
        floor = 255-floor_fade*(6+ground_lines+65*critical)-(44+71*floor_hatch)*shade_floor
        tone = np.where(obj,surface,floor)
        # Aerial perspective and fine paper grain affect ink only.
        tone = 255-(255-tone)*(1-.19*smooth(-2,4.8,d))
        px = coords[1].astype(np.uint32)
        py = (ystart+coords[0]).astype(np.uint32)
        seed = px*np.uint32(73856093) ^ py*np.uint32(19349663)
        seed ^= seed >> np.uint32(13)
        seed *= np.uint32(1274126177)
        tone += 7.5*((seed%1024)/1023-.5)*np.minimum((255-tone)/85,1.)
        out[ystart+coords[0],coords[1]] = np.clip(tone,0,255).astype('uint8')
    # Silhouette ink is restricted to the visible side of each occluding edge.
    visible = np.isfinite(dmap)
    surface_depth = np.where(visible,dmap,8.).astype('f')
    radius = max(3,2*round(width/2300)+1)
    for start in range(0,height,160):
        stop = min(start+160,height)
        low,high = max(0,start-radius),min(height,stop+radius)
        near = ndimage.maximum_filter(surface_depth[low:high],size=radius)
        jump = near[start-low:stop-low]-surface_depth[start:stop]
        edge = smooth(.30,.74,jump)*visible[start:stop]
        out[start:stop] = np.rint(out[start:stop]*(1-.54*edge)).astype('uint8')
    return Image.fromarray(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--width',type=int,default=4800)
    args = parser.parse_args()
    roots = verify()
    size = (args.width,round(args.width*7/8))
    im = render(round(size[0]*1.25),round(size[1]*1.25))
    im = im.resize(size,Image.Resampling.LANCZOS)
    meta = PngImagePlugin.PngInfo()
    meta.add_text('Title','The logarithm of the Dirichlet beta function')
    meta.add_text('Description', 'A section of the logarithmic surface of L(s,chi_-4). '
                  'Height is 1.35*continuous_argument/(2*pi) + 0.76*log(modulus). '
                  'Engraved curves record modulus and argument. '
                  'The critical-line ordinates in the observation window are '
                  + ', '.join(f'{x:.10f}' for x in roots)+'.')
    meta.add_text('Software','Python; NumPy, SciPy and Pillow')
    im.save(args.output,dpi=(600,600),pnginfo=meta)
    print(f'Saved {im.width} x {im.height} grayscale to {args.output}',flush=True)


if __name__=='__main__':
    main()
