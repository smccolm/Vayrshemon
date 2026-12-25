"""Hand-shaped branches, needles, blossoms and littoral rocks. Blender scene module."""
import numpy as np
import math
from math import pi,cos,sin
from mathutils import Vector
import bpy
V=Vector
def p(x,y,z=0):return V((x,636-y,z))
X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1))
def frame(v):
    a=v.normalized()
    b=a.cross(Z if abs(a.z)<.89 else X).normalized()
    return a,b,a.cross(b).normalized()

def face(points,mat):
    i=len(vs);vs.extend(points);fs.append(tuple(range(i,i+len(points))));ids.append(mat)
def patch(rows,mat,wrap=False):
    start=len(vs);m=len(rows[0])
    for row in rows:vs.extend(row)
    for i in range(len(rows)-1):
        j0=start+i*m
        for j in range(m if wrap else m-1):
            a=j0+j;b=j0+(j+1)%m
            fs.append((a,b,b+m,a+m))
            ids.append(mat if type(mat)==int else mat[i])
def stick(path,radii,mat=0,m=8):
    rings=[]
    for i,r in enumerate(path):
        t,b,c=frame(path[min(len(path)-1,i+1)]-path[max(0,i-1)])
        if i:
            b=(last-t*last.dot(t)).normalized()
            c=t.cross(b)
        last=b
        rings.append([r+(b*cos(j*2*pi/m)+c*sin(j*2*pi/m))*radii[i]*U(.94,1.06) for j in range(m)])
    patch(rings,mat,True)
    face(rings[0][::-1],mat)
    face(rings[-1],mat)
def orb(o,size,mat,N=9,H=6,rough=.02):
    rows=[]
    for i in range(H+1):
        r=pi*(i/H-.5)
        row=[]
        for j in range(N):
            a=2*pi*j/N
            row.append(o+V((cos(r)*cos(a)*size[0],sin(r)*size[1],cos(r)*sin(a)*size[2]))*U(1-rough,1+rough))
        rows.append(row[::-1])
    patch(rows,mat,True)
def shore_rocks(g):
    # Independent photogrammetry meshes. Camera-space targets specify the
    # contact at the top of each stone. No wind deformation on stone.
    bpy.ops.import_scene.gltf(filepath=str(g['LIB']/'stones/rock_moss_set_01_2k.gltf'))
    stones=sorted([o for o in bpy.context.selected_objects if o.type=='MESH'],key=lambda o:o.name)
    for ob,(x,y,depth,span,rot) in zip(stones,[
            (-15,445,6.83,335,.78),(111,514,6.79,238,-.48),
            (212,575,6.81,192,1.1),(25,564,6.28,255,-.24),
            (105,599,6.11,125,2.66),(198,608,6.41,153,-1.38)]):
        ob.rotation_euler=(U(-.3,.3),U(-.13,.13),rot)
        ob.scale*=span*depth/1580./max(ob.dimensions)
        bpy.context.view_layer.update()
        pts=np.array([ob.matrix_world.to_3x3()@v.co for v in ob.data.vertices])
        ob.location=((x-960)*depth/1580-.5*(pts[:,0].max()+pts[:,0].min()),
                     depth,2.8+(439-y)*depth/1580-pts[:,2].max())
    # One large rock beds the smaller stones and supports the tussocks.
    base=stones[4].copy()
    bpy.context.scene.collection.objects.link(base)
    base.scale*=3.74
    base.rotation_euler=(.14,.12,-.18)
    bpy.context.view_layer.update()
    pts=np.array([base.matrix_world.to_3x3()@v.co for v in base.data.vertices])
    base.location=((33-960)*7.55/1580-.5*(pts[:,0].max()+pts[:,0].min()),7.55,2.8+(439-528)*7.55/1580-pts[:,2].max())
    if k==1:
        m=stones[0].data.materials[0]
        n=m.node_tree.nodes;l=m.node_tree.links
        shader=next(q for q in n if q.type=='BSDF_PRINCIPLED')
        value=shader.inputs['Base Color'].links[0].from_socket
        def op(t,x,y):
            o=n.new('ShaderNode'+t);o.location=(x,y);return o
        geo=op('NewGeometry',-1680,800)
        xyz=op('SeparateXYZ',-1430,800)
        tex=op('TexNoise',-1440,530)
        tex.inputs['Scale'].default_value=14.
        l.new(geo.outputs['Normal'],xyz.inputs[0])
        l.new(geo.outputs['Position'],tex.inputs[0])
        add=op('Math',-1150,690);add.operation='ADD'
        l.new(xyz.outputs[2],add.inputs[0]);l.new(tex.outputs[0],add.inputs[1])
        ran=op('MapRange',-900,690)
        ran.inputs[1].default_value=.76;ran.inputs[2].default_value=.88
        l.new(add.outputs[0],ran.inputs[0])
        snow=op('MixRGB',-680,690)
        l.new(ran.outputs[0],snow.inputs[0]);l.new(value,snow.inputs[1])
        snow.inputs[2].default_value=(.84,.91,1.,1.)
        l.new(snow.outputs[0],shader.inputs['Base Color'])
        shader.inputs['Roughness'].default_value=.85

def cone(a):
    # Overlapping woody scales along a hanging cone.
    path=[a-Y*4*i+X*.91*i for i in range(9)]
    stick(path,[1.5,2,4,5,6,6,5,4,1],0,8)
    for j in range(56):
        u=j/56;phi=j*2.4
        d=X*cos(phi)+Z*sin(phi);w=d.cross(Y)
        p=path[2].lerp(path[-1],u)
        tip=p+d*(6+2*sin(3.14*u))-Y*4
        face([p,tip-2.35*w,tip+d-Y*2,tip+2.35*w],0)

def pine(a,b,lush):
    # Tufts on shoots, with secondary sprays dropping away under snow.
    t,n,o=frame(b-a)
    stick([a,b],[2,.42],0,5)
    for j in range(lush):
        u=U(0,1)
        pos=a.lerp(b,u)
        th=j*2.399
        along=(t*U(.23,1.35)+n*sin(th)+o*cos(th)).normalized()
        spread=along.cross(t).normalized()
        tip=pos+along*(U(8,23)*(1-u*.47))+Y*(U(-2,2) if season==1 else U(0,3))
        face([pos-.41*spread,pos+.41*spread,tip],rng.choice([3,4,4,5]))
    if season==1 and U(0,1)<.24:
        stick([a.lerp(b,j/5)+Y*(10-j*.24) for j in range(6)],[2,5,6,5,3,1],2,9)

def limb(points,radius):
    pts=[p(*q) for q in points]
    stick(pts,np.geomspace(radius,2.8,len(pts)),0,14)
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        if max(a.x,b.x)<-80:continue
        count=max(2,round((b-a).length/16))
        for j in range(count):
            origin=a.lerp(b,(j+U(.1,.91))/count)
            length=U(40,96)*(1-i/(len(pts)*1.75))
            v=V((U(.6,1.12),U(-1.05,.31) if season==1 else U(-.59,1.06),U(-.65,.65)))
            tip=origin+v*length
            mid=origin.lerp(tip,.5)+Y*(7 if season==1 else -6)
            stick([origin,mid,tip],[2.9,1.8,.83],0,7)
            for h in range(7):
                u=(h+.15)/7
                base=mid.lerp(tip,2*u-1) if u>.5 else origin.lerp(mid,2*u)
                q=V((U(.3,1),U(-1,.05) if season==1 else U(-.43,1.),U(-1,1)))
                pine(base,base+q*U(21,47),166)
            if season==1:
                stick([origin.lerp(tip,j/8)+Y*(11+5*sin(pi*j/8)) for j in range(9)],
                      [3,8,11,12,8,10,8,6,2],2,10)
    if season==1:
        stick([q+Y*(18+U(0,5)) for q in pts],[16]*(len(pts)-1)+[4],2,15)

def leaf(a,d,width,tint):
    t,x,y=frame(d);length=d.length
    axis=d.cross(V((U(-.66,.66),U(-.4,.4),1))).normalized()
    curve=d.cross(axis).normalized()
    rows=[]
    for i in range(12):
        u=i/11
        w=(sin(pi*u)**.71)*(1.07-u*.22)*width
        mid=a+d*u+curve*(.18*sin(pi*u)*length)
        rows.append([mid+axis*(v*w)+curve*(abs(v)*w*.28)+Y*U(-.35,.35) for v in (-1,-.21,0,.21,1)])
    patch(rows,tint)
    if width>4:stick([row[2]+Z*.5 for row in rows],[.47*(1-i/13) for i in range(12)],5,4)
def flower(c,n,r,gold=False):
    axis,x,y=frame(n)
    def spoke(a):return x*cos(a)+y*sin(a)
    count=10 if gold else 5
    start=U(0,1.25)
    for i in range(count):
        angle=2*pi*i/count+start+U(-.08,.08)
        d=spoke(angle);t=axis.cross(d)
        rows=[]
        rr=r*U(.84,1.09)
        curl=U(.16,.57)
        for j in range(11):
            u=j/10
            row=[]
            for l in range(-6,7):
                v=l/6
                w=sin(u*pi*.907)**.62*u**.21*(.242 if gold else .593)
                rip=.028*cos(12*v+2*angle)
                reach=u*(1-.12*v*v+(.04*abs(v)+rip)*u**3)
                h=(.075*sin(3.14*u)+curl*u*u+.28*w*v*v+rip*.39)
                row.append(c+rr*(d*reach+t*(v*w)+axis*h))
            rows.append(row)
        patch(rows,[8]*10 if gold else [6,6,7,7]+[rng.choice([7,9])]*6)
    orb(c+axis*(.09*r),(r*.226,r*.209,r*.232),10,11,7)
    for i in range(17):
        o=spoke(i*2.4)*U(.08,.24)
        tip=c+(axis*U(.24,.38)+o)*r
        stick([c,tip],[.29,.18],11,4)
        orb(tip,(.72,.66,.79),8,6,4)
def apple(points,r):
    pts=[p(*q) for q in points]
    stick(pts,np.geomspace(r,1.4,len(pts)),0,10)
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        count=max(1,round((a-b).length/51))
        for j in range(count):
            c=a.lerp(b,(j+.7)/count)
            q=V((U(.22,.86),U(-1.07,1),U(-.75,.8)))
            end=c+q*U(27,64)
            stick([c,end],[1.99,.85],0,6)
            for l in range(6):
                t=V((U(-.56,1.23),U(-1,1),U(-1,1)))
                leaf(c.lerp(end,U(.24,1)),t*U(24,42),U(5,12),rng.choice([3,4,4,5]))
            if (i+j)%3 or i==len(pts)-2:
                for b0 in range(rng.choice([2,3,4])):
                    head=end+V((U(-30,26),U(-26,27),U(13,49)))
                    stick([end,head],[.94,.68],4,6)
                    if b0!=1:flower(head,V((U(-.72,.72),U(-.28,.92),U(.53,1.))),U(13,21))
                    else:
                        orb(head,(4.4,6.3,4.),6,11,8)
                        for m in range(4):
                            angle=m*pi/2
                            off=X*cos(angle)+Z*sin(angle)
                            tip=head+Y*6+off*3
                            side=Y.cross(off)*3
                            patch([[head+off*2-Y*5+side*u*.6 for u in (-1,0,1)],
                                   [head+off*(5.2-.65*abs(u))+side*u for u in (-1,0,1)],
                                   [tip+side*u*.45 for u in (-1,0,1)]],7)
def framing(host):
    global vs,fs,ids,season,rng,U
    globals().update({s:host[s] for s in ['k','mesh','material','node','solid','vec','tex','bump','mix','rng','U','ramp','noise','add','mul']})
    season=k;vs=[];fs=[];ids=[]
    mats=[]
    for t,r in [('pine_bark',4.2),('rock_face',1.22)]:
        m=material(t)
        v=vec(node('NewGeometry').outputs['Position'],r)
        solid(mix(.73,tex(t,v),(.62,.785,.978,1) if t=='rock_face' else (.88,.736,.533,1),'MULTIPLY'),bump(tex(t,v,'disp'),.78,.041),False,rough=.62)
        mats.append(m)
    colors=[(.929,.955,1),(.016,.079,.037),(.069,.19,.037),(.196,.328,.049),
            (.698,.035,.153),(.973,.401,.561),(.98,.43,.022),(1.,.739,.805),(.358,.081,.021),(.759,.517,.15)]
    for j,c in enumerate(colors):
        m=material(['Powder','Deep foliage','Leaf','Leaf tip','Blush','Petal','Pollen','Silk','Heart','Filament'][j])
        pos=node('NewGeometry').outputs['Position']
        mod=noise(pos,31 if j else 68,4,.67)
        z=noise(pos,285,3,.57)
        if j==0:
            color=ramp(mod,[(.21,(.31,.485,.711)),(.5,(.79,.866,1)),(.84,(1,.999,.996))])
            solid(color,bump(z,.37,.0011),False,transmit=.085,rough=.82)
        else:
            color=ramp(mod,[(.28,tuple(q*.36 for q in c)),(.52,c),(.78,tuple(q*1.49 for q in c))])
            solid(color,bump(z,.28,.00047),False,transmit=.34 if j<4 else .49,rough=.67)
        mats.append(m)
    if k==0:
        limb([(-99,-4),(-10,76),(81,112),(147,127),(186,164),(264,178)],10)
        limb([(-85,-110),(41,-20),(125,16),(217,35),(279,68),(373,72)],12)
        limb([(-68,148),(-14,196),(57,216),(82,237),(134,265)],8)
        limb([(-37,35),(83,9),(176,-12),(241,-17)],7)
        cone(p(147,127));cone(p(279,68));cone(p(284,68,-4))
    if k==1:
        limb([(-63,-22),(-18,4),(61,8),(141,16),(183,23),(224,56),(278,61)],16)
        limb([(-60,118),(12,131),(62,171),(126,184),(174,208)],13)
        limb([(-56,207),(9,247),(53,265),(82,304),(129,316)],12)
        limb([(-64,276,-44),(-12,324,-36),(24,370,1),(88,394,-3)],12)
    if k==2:
        apple([(-45,413),(11,381),(46,319),(121,272),(174,252)],14)
        apple([(-62,458),(13,448),(84,417),(117,375),(186,365),(255,323)],12)
        apple([(-55,587),(41,529),(104,548),(159,521),(199,474),(293,466),(330,439)],15)
        apple([(-64,177),(20,96),(84,78),(109,35),(149,34),(233,-22)],15)
    shore_rocks(host)
    if k!=1:
        for j in range(290):
            c=p(U(-20,192),U(622,696),U(82,150))
            leaf(c,V((U(-52,83),U(45,148),U(-27,37))),U(.8,3.2),rng.choice([3,4,4,5]))
        if k==0:
            for j in range(23):
                a=p(U(-23,231),684,152)
                b=a+V((U(-45,73),U(68,200),U(5,22)))
                stick([a,a.lerp(b,.5)-X*9,b],[1.84,1.4,.87],4,7)
                flower(b,V((U(-1,1),U(.15,1.4),.68)),U(8,13),True)
    # In front of the eye, positive local z points back at the camera.
    q=np.asarray(vs,dtype='f')-[960,197,0]
    xyz=q[:,[0,2,1]]*np.array([1,-1,1])*6.4/1580+[0,6.4,2.8]
    obj=mesh('Near shore',xyz.tolist(),fs,mats,ids,True)
    return obj
