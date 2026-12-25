"""Depth-tested flight pass for Song Engine."""
from math import sin,cos,sqrt
import numpy as np
from numba import njit
from gulls import MODEL, F, path, frame

@njit(cache=True)
def triangles(vertices,faces,paint,pos,basis,beat,drive,k,left,top,width,height,ss):
    """Pose the elbow and wrist, project all vertices, depth test subpixels."""
    proj=np.empty((len(vertices),3))
    world=np.empty((len(vertices),3))
    up=.178+.735*drive*sin(beat)
    wrist=.034+drive*.98*sin(beat-.69)
    tips=-.188+drive*1.03*sin(beat-1.09)
    for j in range(len(vertices)):
        x,y,z,side=vertices[j]
        if side:
            reach=abs(x)
            near=min(.255,reach)
            outer=max(0.,min(.21,reach-.255))
            end=max(0.,reach-.465)
            x=side*(near*cos(up)+outer*cos(wrist)+end*cos(tips))
            z+=near*sin(up)+outer*sin(wrist)+end*sin(tips)
            y-=(.008+drive*.076*(.5+.5*cos(beat)))*(reach/.74)**2
            z+=(y-.012)*(.15*drive*cos(beat-.61))*(reach/.74)
        for m in range(3):
            world[j,m]=x*basis[0,m]+y*basis[1,m]+z*basis[2,m]+pos[m]
        f=1580./world[j,1]
        proj[j,0]=ss*(960+world[j,0]*f-left)
        proj[j,1]=ss*(439-(world[j,2]-2.8)*f-top)
        proj[j,2]=world[j,1]
    depth=np.full((height*ss,width*ss),1.e6)
    rgba=np.zeros((height*ss,width*ss,4),np.uint8)
    for j in range(len(faces)):
        a,b,c=faces[j]
        ax,ay,da=proj[a]
        bx,by,db=proj[b]
        cx,cy,dc=proj[c]
        dx=bx-ax;dy=by-ay;ex=cx-ax;ey=cy-ay
        area=dx*ey-dy*ex
        if abs(area)<.0001:continue
        u=world[b,0]-world[a,0];v=world[b,1]-world[a,1];w=world[b,2]-world[a,2]
        r=world[c,0]-world[a,0];s=world[c,1]-world[a,1];t=world[c,2]-world[a,2]
        nx,ny,nz=v*t-w*s,w*r-u*t,u*s-v*r
        # The reflected side of the foil is visible under a bank.
        mag=(-1 if area>0 else 1)/max(1.e-10,sqrt(nx*nx+ny*ny+nz*nz))
        nx*=mag;ny*=mag;nz*=mag
        sun=max(0.,nx*(.76 if k==11 else -.76)+ny*.43+nz*.49)
        l=.19+.23*(.5+.5*nz)+.76*sun
        haze=min(.18,pos[1]*.00085)
        red=min(255,int(paint[j,0]*l*(1.-haze)+haze*109.))
        green=min(255,int(paint[j,1]*(.95*l+.035)*(1.-haze)+haze*137.))
        blue=min(255,int(paint[j,2]*(.84*l+.103)*(1.-haze)+haze*162.))
        for row in range(max(0,int(min(ay,by,cy))),min(height*ss,int(max(ay,by,cy))+1)):
            for col in range(max(0,int(min(ax,bx,cx))),min(width*ss,int(max(ax,bx,cx))+1)):
                x1=col+.5-ax;y1=row+.5-ay
                p=(x1*ey-y1*ex)/area
                q=(y1*dx-x1*dy)/area
                if p<0. or q<0. or p+q>1.:continue
                z=da+p*(db-da)+q*(dc-da)
                if z>=depth[row,col]:continue
                depth[row,col]=z
                rgba[row,col,0]=red;rgba[row,col,1]=green;rgba[row,col,2]=blue;rgba[row,col,3]=255
    return rgba

def shutter(bird,k):
    import cv2
    d,g,i,loc,vel,roll,beat,drive=bird
    scale=F/d
    cx=960+loc[0]*scale;cy=439-(loc[2]-2.8)*scale
    size=int(.82*scale+12)
    left=int(cx)-size;top=int(cy)-size
    basis=frame(vel,roll)
    ss=3 if scale>45 else 5
    # Short exposure for the fast passes. Integrate moving feathers along
    # the actual direction of travel rather than softening the silhouette.
    samples=(-.0024,-.0012,0.,.0012,.0024) if scale>40 else (-.0016,.0016)
    result=np.zeros((size*2,size*2,4),np.float32)
    for offset in samples:
        rgba=triangles(*MODEL,loc+vel*offset,basis,beat+offset*17.22,drive,k,left,top,size*2,size*2,ss)
        result+=cv2.resize(rgba,(size*2,size*2),interpolation=cv2.INTER_AREA)
    result/=len(samples)
    return left,top,result

def birds(image,t,k,coda,masks):
    from cv2 import remap,INTER_LINEAR
    stamp=t+26.7 if coda else t
    u=2.97+1.47*sin(stamp*1.29)+.82*sin(stamp*.63+.41)+.48*sin(stamp*2.31)
    if k==11:u=3.+.68*(u-3.)
    lo=int(u);w=u-lo
    def paint(left,top,buf,weight):
        l=max(0,left);r=min(1170,left+buf.shape[1])
        a=max(0,top);b=min(636,top+buf.shape[0])
        if r<=l or b<=a:return
        layer=buf[a-top:b-top,l-left:r-left]
        bg=image[a:b,l:r]
        v=np.clip((1170-np.arange(l,r,dtype='f'))/304.,0,1)
        mix=np.broadcast_to(weight*v*v*(3-2*v),bg.shape[:2]).copy()
        if l<560:
            p=min(560,r)
            cover=masks[lo,a:b,l:p]*(1-w)+masks[lo+1,a:b,l:p]*w
            mix[:,:p-l]*=1-cover*(1/255.)
        bg[:]=np.clip(bg+(layer[:,:,:3]-bg*(layer[:,:,3:]/255.))*mix[:,:,None]+.5,0,255)
    for bird in path(t,k,coda):
        left,top,buf=shutter(bird,k)
        paint(left,top,buf,1.)
        d=bird[0]
        mirror=round(878+2*2.8*F/d-top-buf.shape[0])
        if mirror<636 and mirror+buf.shape[0]>463:
            yy,xx=np.mgrid[:buf.shape[0],:buf.shape[1]].astype('f')
            rip=1.55*np.sin(yy*2.36+stamp*9.)+.8*np.sin(.61*yy+xx*.19-stamp*7.3)
            reflected=remap(buf[::-1],xx+rip*1.9,yy+rip,INTER_LINEAR)
            paint(left,mirror,reflected,.5)
