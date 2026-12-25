"""Lake gulls. Camera space in metres, with the same lens and water plane as Cycles."""
from math import sin,cos,pi,atan2,exp,sqrt
import numpy as np


F=1580.
def unit(x):
    return x/np.linalg.norm(x)
def smooth(x):
    u=max(0,min(1,x))
    return u*u*(3-2*u)

def path(t,k,coda):
    """Return each visible bird with its position, velocity and signed bank.

    The lower pass follows the lake surface, the closer bird banks across the
    mountains. Smaller groups follow their own arcs through the valley.
    """
    season=k-10
    sign=(-1 if season==1 else 1)*(-1 if coda else 1)
    lead=2.47 if coda else 4.96
    if season==1:lead=2.88 if coda else 5.32
    if coda and season==2:lead=3.25
    # Time at the left third, range, height above water, course, velocity,
    # vertical speed, turn rate, members, separation, spacing in depth.
    passes=[
      (1.65,108.,25.45,-sign,10.6,-.49,-.108,5,.43,4.2),
      (lead,25.7+season*1.9,8.75+season*.16,sign,11.55,1.23,.38,2,.72,6.3),
      (lead+1.48,66.,15.8,-sign,11.45,.27,.064,3,.63,3.8),
      (9.5,49.,1.58,-sign,12.45,-.31,.227,2,.77,6.6),
      (12.45,105.,24.2,sign,12.6,-.416,.084,5,.53,4.7),
      (15.60,30.,9.02,-sign,11.5,-.58,.349,3,.63,7.3),
      (19.5,69.,12.8,sign,12.17,1.32,-.144,3,.59,3.2)]
    if coda:passes=passes[:3]+[(8.5,43.,1.77,sign,11.27,.10,.156,3,.58,4.7),passes[4]]
    visible=[]
    for group,(time,dist,h,direction,speed,lift,omega,count,delay,dz) in enumerate(passes):
        for i in range(count):
            phase=group*4.42+i*1.89+season*.97+int(coda)*.62
            age=t-time-delay*i
            if abs(age)>min(9.0,1.36*dist/speed+1.46):continue
            # Heading from the forward axis. The turn carries the bird
            # through a change in range and a change in silhouette.
            angle=direction*([2.11,2.44,1.42,1.68,1.19,2.34,1.51][group]-.054*i)
            rate=direction*omega
            theta=angle+rate*age
            dx=speed*(cos(angle)-cos(theta))/rate
            dy=speed*(sin(theta)-sin(angle))/rate
            d0=dist+i*dz
            x=-(.247+.025*season)*d0+dx
            d=d0+dy
            if d<10:continue
            if h<3:
                a=h+.225*i+.23*sin(age*1.88+phase)+lift*age*.26
                vz=.23*1.88*cos(age*1.88+phase)+lift*.26
            else:
                a=h+i*dz*.19+lift*age+.59*sin(.83*age+phase)+1.07*sin(2.35*i)
                vz=lift+.49*cos(.83*age+phase)
            if group==1 and season==1 and not coda:a+=1.22
            xpix=960+F*x/d
            ypix=439-F*(a-2.8)/d
            span=F*.82/d
            if xpix< -span-18 or xpix>1170+span or ypix< -span-18 or ypix>652+span:continue
            velocity=np.array([speed*sin(theta),speed*cos(theta),vz])
            turn=atan2(speed*rate,9.81)+.13*sin(2.18*age+phase)
            beat=2*pi*(2.74+.13*sin(phase))*age+phase+.37*sin(age*2.03)
            # Short bouts of powered flight interrupted by long gliding strokes.
            if group==1:beat+=1.09-season*.53
            drive=.095+.905*smooth((.52+sin(age*2.39+phase))*.98)
            if group==1 and season<2:
                drive=.10+.9*smooth(.54+sin(age*2.39+phase+2.7))
                beat+=.98 if season==0 else .67
            if h<3:drive*=.44
            a+=.038*drive*sin(beat-.67)
            loc=np.array((x,d,a))
            visible.append((d,group,i,loc,velocity,turn,beat,drive))
    return sorted(visible,reverse=True,key=lambda q:q[0])

def gull():
    """Single jointed 1.48 m gull. Chord sections, primaries, tail, breast and bill."""
    vertices=[];faces=[];paint=[]
    def skin(rows,material,wing=0,closed=False):
        m=len(rows[0]);p=len(vertices)
        for r in rows:
            for x,y,z in r:vertices.append((x,y,z,float(wing)))
        for j in range(len(rows)-1):
            for i in range(m-1+int(closed)):
                a=p+j*m+i;b=p+j*m+(i+1)%m
                faces.extend(((a,b,a+m),(a+m,b,b+m)))
                color=material(j,i) if callable(material) else material
                paint.extend((color,color))
    white=(233,235,233);back=(149,167,182);silver=(182,196,202);tip=(28,37,46)
    def body(sections,mat):
        skin([[(w*cos(i*pi/6),y,z+h*sin(i*pi/6)) for i in range(12)] for y,z,w,h in sections],mat,closed=True)
    body([(-.199,.012,.015,.019),(-.139,.008,.053,.048),(-.031,0,.074,.074),(.062,0,.066,.071),
          (.125,.009,.049,.059),(.164,.026,.036,.036),(.19,.032,.025,.026)],
          lambda j,i:back if i<6 and j<3 else white)
    body([(.135,.041,.021,.021),(.16,.047,.046,.042),(.198,.049,.042,.04),
          (.218,.044,.032,.03),(.231,.041,.016,.017)],white)
    body([(.211,.037,.016,.013),(.268,.031,.008,.011),(.284,.024,.002,.002)],(239,168,54))
    for sign in [-1.,1.]:
        x=sign*.043
        skin([[(x,.19,.064),(x*1.06,.202,.058)],[(x,.187,.055),(x,.20,.052)]],tip)
    for i in range(11):
        a=(i-5)*.017
        skin([[(a*.29+.014,-.104,.016),(a*.29-.014,-.104,.016)],
              [(a+.013,-.295+abs(a)*.33,.026),(a-.013,-.295+abs(a)*.33,.026)],
              [(a+.006,-.309+abs(a)*.36,.025),(a-.006,-.309+abs(a)*.36,.025)]],silver)
    for side in (-1.,1.):
        rows=[]
        for w,front,chord in [(0.,.081,.231),(.095,.094,.233),(.174,.096,.222),
                              (.259,.116,.185),(.342,.132,.163),(.421,.133,.14),
                              (.495,.107,.136),(.576,.047,.105),(.64,-.025,.081),
                              (.687,-.086,.062),(.728,-.148,.014)]:
            rows.append([(side*w,front-u*chord,.008+chord*(.077*sin(pi*u)-.034*u)) for u in (0,.19,.52,.87,1.)])
        skin(rows,lambda j,i:tip if j>=8 else (white if i==3 or i==0 else (silver if j<6 else back)),side)
        # Overlapping pennants, dark primaries finishing in white mirrors.
        for j in range(10):
            w=.368+.027*j
            x=w+.046+.0069*j
            y=-.12-.0046*j
            root=.082-.003*j
            skin([[(side*(w-.028),root,.006),(side*(w+.026),root,.006)],
                  [(side*(x-.026),y+.042,-.008),(side*(x+.019),y+.04,-.008)],
                  [(side*(x-.019),y+.011,-.013),(side*(x+.01),y+.012,-.014)],
                  [(side*(x-.008),y,-.014),(side*x,y+.002,-.015)]],
                  lambda row,i:white if row==2 else (tip if j>4 else back),side)
    return np.array(vertices),np.array(faces,dtype=np.int32),np.array(paint,dtype=np.float64)
MODEL=gull()

def frame(velocity,bank):
    fwd=unit(velocity)
    side=unit(np.array([fwd[1],-fwd[0],0.]))
    up=np.cross(side,fwd)
    return np.array([side*cos(bank)-up*sin(bank),fwd,up*cos(bank)+side*sin(bank)])
