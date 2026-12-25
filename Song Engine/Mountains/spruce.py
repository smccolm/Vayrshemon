"""Subalpine conifers, saplings and scree. Build reusable crowns in Blender."""
import bpy
import numpy as np
from mathutils import Vector as V
from math import sin,cos,pi
Z=V((0,0,1))

def populate(g):
    globals().update({a:g[a] for a in ('s','k','LIB','U','rng','rand','mesh','solid','material','tex','node','vec','mix','bump')})
    # Leave understory and old wood in the shadows. Sunlight reaches the ends.
    mats=[]
    colors=[(.008,.028,.025),(.018,.063,.037),(.037,.104,.059),(.103,.166,.054),
            (.121,.17,.054),(.091,.052,.03),(.63,.733,.91),(.91,.947,.996)]
    for j,c in enumerate(colors):
        m=material('Fir / '+('Inner','Fir','Spruce','Larch','New tips','Core','Rime','Snow')[j])
        solid((*c,1),transmit=.18 if j<5 else .04)
        mats.append(m)
    pts=np.load(LIB/f'{k}trees.npy')
    x,y=pts[:,:2].T
    # The shore has stands of mixed ages with bare gaps above runoff channels.
    field=np.sin(x*.031+np.cos(y*.019))+np.cos(y*.022+k+x*.009)*.75
    gap=np.sin(x/y*21.+.8*k+.6*np.cos(y*.013))
    pts[:,3]*=np.clip(2.21-.00064*y,1.52,2.15)*np.clip(.88+field*.25+gap*.16,.41,1.21)
    pts=pts[(field+gap*.67>-.84)|(y>1400.)|(rand.random(len(x))<.11)]
    print('Conifers',len(pts),flush=True)
    height=pts[:,3]*1580/pts[:,1]
    for lod,idx in enumerate([height<17,(height>=17)&(height<38),height>=38]):
        group=pts[idx]
        rand.shuffle(group)
        for u,part in enumerate(np.array_split(group,[6,9,12][lod])):
            if not len(part):continue
            name='Spruce %d.%02d'%(lod,u)
            template=conifer(name,lod,u,mats)
            plant(name,template,part)
    # Lodgepole seedlings and little stands between the large trees.
    h=np.load(LIB/f'{k}hill.npy')
    z=h[:,:,2]
    yy,xx=np.where((z>.64)&(z<8)&(h[:,:,1]<600))
    block=h[yy,xx]
    rngA=np.random.default_rng(972+k)
    size=rngA.uniform(.4,2.72,len(block))
    keep=rngA.random(len(block))<(.232+.193*np.cos(block[:,0]*.243+block[:,1]*.073))
    bed=np.c_[block[keep],size[keep]]
    bed[:,2]-=.091
    for j,bank in enumerate(np.array_split(bed,3)):
        name='Saplings '+str(j)
        plant(name,conifer(name,1,j+2,mats),bank)
    print('Saplings',len(bed),flush=True)
    shore()

def plant(name,template,part):
    # Point attributes drive single-user silhouettes with shared branch meshes.
    # Keep the prototypes outside the camera frustum, hidden from the renderer.
    template.hide_render=True
    template.hide_set(True)
    o=mesh('Stand '+name,part[:,:3].tolist(),[],[])
    n=len(part)
    values=part[:,3,None]*np.stack((rand.uniform(.78,1.15,n),rand.uniform(.78,1.15,n),np.ones(n)),1)
    angles=rand.normal(0,.019,(n,3))
    angles[:,2]=rand.uniform(0,2*pi,n)
    for tag,a in [('growth',values),('lean',angles)]:
        q=o.data.attributes.new(tag,'FLOAT_VECTOR','POINT')
        q.data.foreach_set('vector',np.ascontiguousarray(a,dtype='f').ravel())
    mod=o.modifiers.new('Branch instances','NODES')
    group=bpy.data.node_groups.new(name,'GeometryNodeTree')
    mod.node_group=group
    for t in ('INPUT','OUTPUT'):group.interface.new_socket(name='Geometry',in_out=t,socket_type='NodeSocketGeometry')
    link=group.links.new
    def add(t,x,y):
        v=group.nodes.new(t);v.location=(x,y);return v
    src=add('NodeGroupInput',0,300)
    dest=add('NodeGroupOutput',675,270)
    obj=add('GeometryNodeObjectInfo',0,100)
    obj.inputs['Object'].default_value=template
    inst=add('GeometryNodeInstanceOnPoints',385,270)
    link(src.outputs[0],inst.inputs['Points'])
    link(obj.outputs['Geometry'],inst.inputs['Instance'])
    for j,(name,socket) in enumerate([('growth','Scale'),('lean','Rotation')]):
        a=add('GeometryNodeInputNamedAttribute',0,-190-j*165)
        a.data_type='FLOAT_VECTOR'
        a.inputs['Name'].default_value=name
        link(a.outputs['Attribute'],inst.inputs[socket])
    link(inst.outputs['Instances'],dest.inputs[0])

def conifer(name,lod,var,mats):
    # Each arm has a bowed stem, sloping lateral combs and upward growing tips.
    # Different species, bare lower whorls, storm gaps and partial snow loading.
    v=[];faces=[];mi=[]
    def tri(a,b,c,m):
        j=len(v);v.extend((a,b,c));faces.append((j,j+1,j+2));mi.append(m)
    def spray(a,b,w,width,m):
        p=a.lerp(b,.52)+Z*(.38*width)
        lo=p-w*width;hi=p+w*width
        tri(a,lo,hi,m);tri(lo,b,hi,m)
        if lod>0:tri(a,p-Z*width*.98,b,m)
    bark=.0048
    for j in range(6):
        def edge(u):return V((bark*cos(u*pi/3),bark*sin(u*pi/3),-.05))
        tri(edge(j),edge(j+1),Z*1.005,5)
    levels=[12,21,32][lod]
    slender=U(.087,.147)
    base=U(.06,.24) if var%4 else U(.23,.40)
    hue=[1,1,2,2,1,3,2,1,2,2,3,1][var]
    load=U(.35,.87) if k==1 else -1.
    twist=U(0,6.28)
    for j in range(levels):
        h=1-(1-base)*(j+U(.64,1.18))/levels
        size=slender*(1.045-h)**U(.59,.99)
        if j>3 and rng.random()<.08:continue
        count=[4,5,6][lod]+rng.randint(-1,1)
        for i in range(count):
            a=twist+j*2.39+2*pi*(i+U(-.17,.17))/count
            if rng.random()<.13:continue
            R=V((cos(a),sin(a),0));W=Z.cross(R)
            l=size*U(.66,1.38)
            sag=U(-.63,-.19)+.58*h-(.21 if k==1 else 0)
            b=Z*(h+U(-.006,.006))
            def arm(t):
                return b+R*(l*t)+Z*l*(sag*t-.12*sin(t*pi)+.19*t**5)
            t=arm(1);fresh=min(4,hue+int(rng.random()<.32))
            w=U(.124,.213)
            dust=rng.random()<load
            if lod==0:
                spray(b,t,W,l*.5,hue if not dust else 6)
                continue
            spray(b,arm(.62),W,l*w,0)
            spray(arm(.52),t,W,l*w*.65,6 if dust else hue)
            for side in (-1,1):
                count2=[0,4,7][lod]
                for f in range(count2):
                    u=(f+U(.24,.93))/count2
                    a0=arm(u)
                    r=l*U(.67,1.3)*(1-u*.7)
                    end=a0+(W*side*U(.22,.51)+R*.22+Z*(sag*.26+U(-.41,.13)))*r
                    m=rng.choice([hue,hue,fresh,0])
                    spray(a0,end,R,r*U(.119,.202),m)
                    if dust and rng.random()<.84:
                        spray(a0+Z*.045*r,end+Z*.058*r,R,r*.205,rng.choice([6,7,7]))
                    if lod==2:
                        for tt in (.33,.58,.87):
                            a1=a0.lerp(end,tt)
                            tip=a1+(W*side*.087+R*U(-.17,.23)+Z*U(-.25,.08))*r
                            spray(a1,tip,R,.057*r,hue if tt<.58 else fresh)
    return mesh(name,np.array(v,'f'),np.array(faces,'i'),mats,np.array(mi,'i'))

def shore():
    # Weathered boulders break up the terrain-water seam.
    m=material('Wet quartzite')
    p=node('NewGeometry').outputs['Position']
    detail=tex('mossy_rock',vec(p,.44))
    solid(mix(.72,detail,(.23,.35,.49,1),'MULTIPLY'),bump(tex('mossy_rock',vec(p,.64),'disp'),.77,.075),rough=.32)
    snow=material('Snow cap');solid((.82,.92,1.,1))
    data=np.load(LIB/f'{k}hill.npy')
    h=data[:,:,2]
    verts=[];faces=[];inds=[]
    yy,xx=np.where((h>-.64)&(h<1.5)&(data[:,:,1]<530))
    for a,b in zip(yy,xx):
        if rng.random()>.08:continue
        x,y,z=data[a,b]
        r=U(.105,1.04)**2
        d=U(.47,.95)
        j=len(verts)
        for row,(rad,elev) in enumerate([(1,-.52),(1,.21),(.72,.67),(.21,.95),(0,1)]):
            for l in range(7):
                theta=2*pi*l/7
                rr=r*rad*U(.82,1.23)
                verts.append((x+rr*cos(theta),y+rr*sin(theta)*.76,z+r*d*(elev+U(-.09,.09))-.09))
                if row:
                    i=j+(row-1)*7+l
                    nxt=j+(row-1)*7+(l+1)%7
                    faces.append((i,nxt,nxt+7,i+7))
                    inds.append(int(row>=3 and k==1))
    mesh('Shore gravel',verts,faces,[m,snow],inds,True)
