"""Directional graphite shading calibrated on the supplied Dampier title."""
from pathlib import Path

import cv2
import numpy as np
import pathops
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

from thimfora_engraved_relief import SAMPLES, inside_distance, smooth


REFERENCE = Path("D:/Downloads/Elements/A New Voyage Round the World - Title Text.png")
ANGLE_BINS, CROSS_BINS = 48, 41
TRIANGLES = {"quotedbl","quotesingle","comma","period","colon","semicolon","question",
             "grave","acute","quoteleft","quoteright","quotedblleft","quotedblright"}


def bevel_coordinates(mask):
    edge = inside_distance(mask)
    depth = smooth(edge, 1.15)
    crease = (depth-smooth(edge,3.7))/2.04
    axis = (crease > .38) & (edge > 2.8)
    away = inside_distance(~axis)+2.15
    away[axis] = 2.15*np.clip((1-crease[axis])/.62,0,1)
    away = smooth(away,.72)
    radius = np.maximum(1,edge+away)
    gy,gx = np.gradient(smooth(edge,2.15))
    # A structure tensor recovers the direction of the bevel even on its
    # centerline, where the opposing edge normals cancel each other out.
    xx = smooth(gx*gx-gy*gy,4.6)
    xy = smooth(2*gx*gy,4.6)
    angle = .5*np.arctan2(xy,xx)
    nx,ny = np.cos(angle),np.sin(angle)
    side = np.where(gx*nx+gy*ny>0,-1.,1.).astype(np.float32)
    cross = side*away/radius
    return edge, radius, cross, angle


def reference_table():
    image = Image.open(REFERENCE).convert("RGBA")
    gray = np.asarray(image.convert("L"))
    alpha = np.asarray(image.getchannel("A"))
    _, labels, stats, _ = cv2.connectedComponentsWithStats((alpha>96).astype(np.uint8))
    weights = np.zeros((ANGLE_BINS,CROSS_BINS),np.float64)
    sums = np.zeros_like(weights)
    # The opening word is reserved for the proof. Also omit the two later
    # crowded memom silhouettes when estimating how a clean bevel is lit.
    for component,(x,y,w,h,area) in enumerate(stats[1:],1):
        if x<700 or 1008<=x<1158 or area<240:
            continue
        sy,sx = slice(y-4,y+h+4),slice(x-4,x+w+4)
        local = np.where(labels[sy,sx]==component,alpha[sy,sx],0).astype(np.uint8)
        # The opening capital measures 108 source pixels for 402 font units.
        factor = SAMPLES*402/108
        large = cv2.resize(local,None,fx=factor,fy=factor,interpolation=cv2.INTER_CUBIC)
        edge,_,cross,angle = bevel_coordinates(large>127)
        row,col = np.where(local>238)
        yy = np.minimum(((row+.5)*large.shape[0]/local.shape[0]).astype(int),large.shape[0]-1)
        xx = np.minimum(((col+.5)*large.shape[1]/local.shape[1]).astype(int),large.shape[1]-1)
        use = edge[yy,xx]>2
        ang,pos = angle[yy[use],xx[use]], cross[yy[use],xx[use]]
        tone = gray[sy,sx][row[use],col[use]]
        # Both descriptions of an unoriented centerline must give the
        # same shade: reverse the normal and the cross-section coordinate.
        for theta,s in ((ang,pos),(ang+np.pi,-pos)):
            a = np.rint(theta*ANGLE_BINS/(2*np.pi)).astype(int)%ANGLE_BINS
            b = np.rint((np.clip(s,-1,1)+1)*(CROSS_BINS-1)/2).astype(int)
            np.add.at(weights,(a,b),1)
            np.add.at(sums,(a,b),tone)
    blur = dict(sigma=(1.25,.95),mode=("wrap","nearest"))
    return (gaussian_filter(sums,**blur)/np.maximum(gaussian_filter(weights,**blur),1e-6)).astype(np.float32)


class CharcoalFinish:
    def __init__(self):
        self.table = reference_table()

    def surface(self, relief, gid, name):
        solid,_,left,top = relief.masks(gid)
        edge,radius,cross,angle = bevel_coordinates(solid>127)
        nx,ny = np.cos(angle),np.sin(angle)
        idx = np.stack((angle*ANGLE_BINS/(2*np.pi)%ANGLE_BINS+1,
                        (np.clip(cross,-1,1)+1)*(CROSS_BINS-1)/2))
        lut = np.pad(self.table,((1,1),(0,0)),mode="wrap")
        face = map_coordinates(lut,idx,order=1,mode="nearest")
        face += .26*np.maximum(face-35,0)
        # The raised line on the reference is slightly lightward of the
        # geometric center. Its brightness falls as the turn faces away.
        peak = -.105*(.94*nx+.34*ny)
        offset = (cross-peak)*radius
        incident = (.90*nx+.435*ny)**2
        width = np.clip(1.20+.047*radius,1.65,3.0)
        glint = np.exp(-(offset/width)**2)
        face += (17+49*incident)*glint*(.30+.70*np.clip((face-30)/100,0,1))
        # Soft variation belongs to the graphite face. Fine, discrete pencil
        # strokes are added as a separate vector plate after the tonal modeling.
        rng = np.random.default_rng(13871+gid)
        noise = rng.normal(size=edge.shape).astype(np.float32)
        grain = smooth(noise,3.1)
        grain /= max(.001,grain.std())
        face += np.clip(grain,-2.4,2.4)*np.clip((face-24)/20,.20,4.4)
        border = np.clip((edge-2.3)/4.7,0,1)
        tone = 14+(face-14)*border*border*(3-2*border)
        axis_cut = (np.abs(offset)<width*(.80+.38*incident)) & (face>53) & (edge>4)
        if name in TRIANGLES:
            # The three straight facets join in a small polished point.
            # The edge-distance maximum locates each triangle's incenter.
            near = edge/max(float(edge.max()),1)
            meeting = np.exp(-((1-near)/.30)**2)
            axis = np.exp(-(cross*radius/2.6)**2)
            flare = (43*near**1.8 + 62*meeting)*axis + 21*meeting
            tone += flare*border
            axis_cut |= (axis>.47) & (near>.40)
        if name=="m":
            # Shade the detached center dot as one rounded object. An
            # intersecting bevel here obscures the openings between its arms.
            y,x = np.ogrid[:edge.shape[0],:edge.shape[1]]
            dx = ((left+x+.5)/SAMPLES-153.5)/32.5
            dy = ((top-y-.5)/SAMPLES-167.5)/32.5
            disk = (dx*dx+dy*dy)<1.08
            spot = np.exp(-(((dx+.32)/.41)**2+((dy-.32)/.37)**2))
            dot_face = 18+99*spot+27*np.exp(-((dx+.26)**2+(dy-.20)**2)/.48)
            tone = np.where(disk,14+(dot_face-14)*border,tone)
            axis_cut = np.where(disk,(spot>.56)&(edge>4),axis_cut)
        guard = (edge>4.5) & (np.abs(offset)>width*1.1)
        marks = self.pencil_marks(rng,edge,guard,tone,angle,left,top)
        return axis_cut, tone, left, top, marks

    @staticmethod
    def pencil_marks(rng,edge,guard,tone,angle,left,top):
        # Marks run across their local stroke, changing angle on the curve.
        # Jitter their spacing and taper each end like a short pencil stroke.
        dark,light,paper = (pathops.Path() for _ in range(3))
        spacing = 5.45*SAMPLES
        vv,uu = np.mgrid[0:edge.shape[0]:spacing,0:edge.shape[1]:spacing]
        u = np.clip(np.rint(uu+rng.uniform(-.44,.44,uu.shape)*spacing).astype(int),0,edge.shape[1]-1)
        v = np.clip(np.rint(vv+rng.uniform(-.44,.44,vv.shape)*spacing).astype(int),0,edge.shape[0]-1)
        keep = guard[v,u] & (tone[v,u]>28)
        for px,py in zip(u[keep],v[keep]):
            value = float(tone[py,px])
            ang = angle[py,px]+rng.normal(0,.105)
            dx,dy = np.cos(ang),-np.sin(ang)
            length = min(float(edge[py,px])-2.4,rng.uniform(2.3,7.1))
            thick = rng.uniform(.47,1.08)
            x,y = (left+px+.5)/SAMPLES,(top-py-.5)/SAMPLES
            # A closed, curved sliver with a pressure-heavy middle.
            def sliver(p, w):
                p.moveTo(x-length*dx,y-length*dy)
                p.quadTo(x-dy*w*1.6,y+dx*w*1.6,x+length*dx,y+length*dy)
                p.quadTo(x+dy*w*.7,y-dx*w*.7,x-length*dx,y-length*dy)
                p.close()
            if rng.random()<min(.92,.24+value/190):
                sliver(dark if value<62 or rng.random()<.72 else light,thick)
            if rng.random()<min(.97,(value-18)/65):
                sliver(paper,thick*(1.55+min(.72,value/165)))
        return dark,light,paper
