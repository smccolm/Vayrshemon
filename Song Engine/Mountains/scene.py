"""Blender Cycles. Build the mountain, shoreline, sky, forest and close botanical layer."""
import bpy,sys,json,math,random,os
import numpy as np
from math import pi,cos,sin
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
LIB=ROOT.parents[1]/'.local/Mountains-25/cg'
ART=ROOT/'Lakes'
ART.mkdir(exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:]
k=int(args[0]); mode=args[1]
prod='full' in mode
renderFore='fore' in mode
gray='clay' in mode
P=LIB/str(k)
P.mkdir(exist_ok=True)
rng=random.Random(1656+43*k)
U=rng.uniform
rand=np.random.default_rng(107+k)
s=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
pref=bpy.context.preferences.addons['cycles'].preferences
for dev in ['OPTIX','CUDA']:
    try:
        pref.compute_device_type=dev;pref.get_devices()
        if any(d.type==dev for d in pref.devices):
            for d in pref.devices:d.use=d.type==dev
            s.cycles.device='GPU';print('GPU',dev,flush=True);break
    except Exception as e:print(e)
s.cycles.samples=32 if prod else (12 if mode=='test' else 5)
s.cycles.max_bounces=3 if prod else 1
s.cycles.diffuse_bounces=2
s.cycles.glossy_bounces=1
s.cycles.use_denoising=True
s.cycles.sample_clamp_indirect=8
s.cycles.use_adaptive_sampling=False
s.render.resolution_percentage=200 if prod else (100 if mode in ('test','foretest') else 66)
s.render.resolution_x=1920
s.render.resolution_y=636
s.render.film_transparent=True
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.file_format='PNG'
s.render.use_persistent_data=True
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=[.14,-.08,.12][k]
s.world=bpy.data.worlds.new('Blue skylight')
s.world.color=[(.238,.42,.72),(.34,.5,.948),(.32,.532,.817)][k]
bpy.ops.object.camera_add(location=(0,0,2.8),rotation=(pi/2,0,0))
camera=s.camera=bpy.context.object
camera.name='Low camera at the lake'
camera.data.sensor_fit='HORIZONTAL'
camera.data.sensor_width=36
camera.data.lens=36*1580/1920
camera.data.shift_y=(439-318)/1920
camera.data.clip_start=.05
camera.data.clip_end=160000
# Desired incident light casts the foreground branches onto themselves.
bpy.ops.object.light_add(type='SUN',location=(-900,200,350))
sun=bpy.context.object
sun.data.angle=[.019,.07,.023][k]
sun.rotation_euler=Vector([(1,-.286,-.325),(-1,-.16,-.29),(.98,-.377,-.42)][k]).to_track_quat('-Z','Y').to_euler()
sun.data.color=[(1,.727,.419),(1,.72,.52),(1,.778,.545)][k]
sun.data.energy=[13.45,7.04,11.4][k]
if not renderFore:
    bpy.ops.object.light_add(type='SUN',location=(500,-300,230))
    fill=bpy.context.object
    fill.name='Open sky'
    fill.data.angle=.53
    fill.data.energy=[1.71,1.34,1.5][k]
    fill.data.color=(.41,.682,1)
    fill.rotation_euler=Vector((-.35 if k!=1 else .32,.58,-.56)).to_track_quat('-Z','Y').to_euler()
def material(name):
    global tree
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    tree=m.node_tree
    tree.nodes.clear()
    return m
def node(ty,**kw):
    q=tree.nodes.new('ShaderNode'+ty)
    for key,v in kw.items():setattr(q,key,v)
    return q
def link(n,socket,val):
    if hasattr(val,'node'):tree.links.new(val,n.inputs[socket])
    else:n.inputs[socket].default_value=val
def mathn(op,a,b,clamp=False):
    q=node('Math',operation=op,use_clamp=clamp)
    link(q,0,a);link(q,1,b)
    return q.outputs[0]
def mul(a,b):return mathn('MULTIPLY',a,b)
def add(a,b):return mathn('ADD',a,b)
def bias(a,t,r):return mathn('MULTIPLY',add(a,-t),r,True)
def mix(f,a,b,op='MIX'):
    q=node('MixRGB',blend_type=op)
    for i,v in enumerate([f,a,b]):link(q,i,v)
    return q.outputs[0]
def ramp(x,colors):
    q=node('ValToRGB');el=q.color_ramp.elements
    for j,(p,c) in enumerate(colors):
        pt=el[j] if j<2 else el.new(p)
        pt.position=p;pt.color=(*c,1.)
    link(q,0,x)
    return q.outputs[0]
def finish(f):
    q=node('OutputMaterial')
    link(q,0,f)
    # Make the shader graphs readable in the native scene.
    depth={}
    def visit(t,d):
        if depth.get(t,-1)>=d:return
        depth[t]=d
        for i in t.inputs:
            if i.is_linked:visit(i.links[0].from_node,d+1)
    visit(q,0)
    rows={}
    for ob,d in depth.items():
        ob.location=(-320*d,-rows.get(d,0));rows[d]=rows.get(d,0)+420
def xyz(v,c=2):
    q=node('SeparateXYZ');link(q,0,v)
    return q.outputs[c]
def vec(a,c):
    q=node('VectorMath',operation='SCALE');link(q,0,a);link(q,'Scale',c)
    return q.outputs[0]
def noise(x,r,detail=5,rough=.62):
    q=node('TexNoise');link(q,'Vector',x);link(q,'Scale',r)
    link(q,'Detail',detail);link(q,'Roughness',rough)
    return q.outputs[0]
def tex(name,v,channel='diff'):
    im=bpy.data.images.load(str(LIB/'assets'/f'{name}_{channel}_2k.jpg'),check_existing=True)
    if channel=='disp':im.colorspace_settings.name='Non-Color'
    q=node('TexImage',image=im,projection='BOX',projection_blend=.27)
    link(q,'Vector',v)
    return q.outputs[0]
def bump(v,strength,distance):
    q=node('Bump')
    link(q,'Height',v);link(q,'Strength',strength);link(q,'Distance',distance)
    return q.outputs[0]
def solid(color,normal=None,haze=True,transmit=0.,rough=.82):
    b=node('BsdfPrincipled')
    link(b,'Base Color',color)
    link(b,'Roughness',rough)
    link(b,'Specular IOR Level',.24)
    if normal:link(b,'Normal',normal)
    val=b.outputs[0]
    if transmit:
        t=node('BsdfTranslucent');link(t,0,color)
        m=node('MixShader');link(m,0,transmit);link(m,1,val);link(m,2,t.outputs[0]);val=m.outputs[0]
    if haze:
        geo=node('NewGeometry')
        pos=geo.outputs['Position']
        dist=xyz(pos,1)
        z=xyz(pos)
        # Haze gathers near the valley floor and thins with altitude.
        fac=add(mul(.094,bias(dist,220,.00066)),add(mul(.208,bias(dist,1050,.000046)),mul(.26,mul(bias(dist,600,.00032),bias(z,554,-.00225)))))
        fog=node('Emission')
        link(fog,'Color',[(.246,.472,.778,1),(.413,.604,.983,1),(.56,.72,.927,1)][k])
        m=node('MixShader');link(m,0,fac);link(m,1,val);link(m,2,fog.outputs[0]);val=m.outputs[0]
    finish(val)
def plain(name,c):
    m=material(name);solid((*c,1),haze=False)
    return m
def mesh(label,v,faces,mats,indices=None,smooth=False):
    me=bpy.data.meshes.new(label)
    if isinstance(v,np.ndarray) and isinstance(faces,np.ndarray):
        v=v.reshape(-1,3);faces=np.ascontiguousarray(faces,dtype='i')
        me.vertices.add(len(v));me.vertices.foreach_set('co',np.ascontiguousarray(v,dtype='f').ravel())
        me.loops.add(faces.size);me.loops.foreach_set('vertex_index',faces.ravel())
        me.polygons.add(len(faces));me.polygons.foreach_set('loop_start',np.arange(0,faces.size,faces.shape[1],dtype='i'))
        me.update()
    else:me.from_pydata(v,[],faces);me.update()
    ob=bpy.data.objects.new(label,me);s.collection.objects.link(ob)
    for m in mats:me.materials.append(m)
    if indices is not None:me.polygons.foreach_set('material_index',np.asarray(indices,dtype='i').ravel())
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
    return ob

def earth(hill):
    mat=material('Shore and meadow' if hill else 'Mountain strata and snow line')
    g=node('NewGeometry');p=g.outputs['Position']
    slope=xyz(g.outputs['Normal'])
    elevation=xyz(p)
    varied=add(noise(p,.0032),mul(noise(p,.046),.52))
    col=tex('rock_face',vec(p,.0026))
    quartz=tex('cliff_side',vec(p,.0092))
    stone=mix(.34,col,quartz)
    # Broken bedding planes across the actual 3D slope. Surface texture is
    # independent of camera distance and cuts through the snow boundary.
    layer=add(add(elevation,mul(.294,xyz(p,0))),mul(215.,noise(p,.0085)))
    rift=mathn('SINE',mul(layer,.174),0.)
    grit=noise(p,.035,4,.635)
    tectonic=add(mul(rift,.021),add(noise(p,.0062,6,.67),mul(grit,.7)))
    granite=ramp(tectonic,[(.56,(.025,.028,.041)),(.71,(.091,.093,.102)),(.872,(.233,.194,.169)),(.945,(.324,.325,.326)),(1.,(.545,.49,.366))])
    flake=tex('rock_06',vec(p,.00136))
    stone=mix(.42,stone,granite)
    stone=mix(.43,stone,flake)
    stone=mix(.64,stone,ramp(layer,[(0,(.52,.65,.75)),(1,(.75,.86,.97))]),'MULTIPLY')
    stone=mix(.57,stone,(.54,.64,.88,1),'MULTIPLY')
    meadow=ramp(mul(.68,varied),[(.14,(.006,.022,.014)),(.43,(.039,.088,.027)),(.56,(.158,.231,.046)),(.83,(.415,.375,.16))])
    zone=bias(add(elevation,mul(varied,412)),[1140,548,1220][k],-.004)
    if hill:zone=1.
    cover=mul(zone,bias(add(slope,mul(varied,.44)),.91,4.))
    if hill:
        soil=tex('forrest_ground_01',vec(p,.024))
        shingle=tex('rocky_terrain',vec(p,.049))
        meadow=mix(.40,meadow,soil,'OVERLAY')
        meadow=mix(.27,meadow,shingle,'OVERLAY')
        meadow=mix(bias(elevation,2.68,-.58),meadow,shingle)
        moss=tex('mossy_rock',vec(p,.076))
        meadow=mix(.33,meadow,moss,'OVERLAY')
    ground=mix(cover,stone,meadow)
    snow=bias(add(elevation,mul(varied,624)),[2290,251,1280][k],.004)
    broken=mul(1.16,add(tectonic,-.845))
    edge=add(slope,broken)
    blanket=mul(snow,bias(edge,[.72,.478,.603][k] if not hill else .08,8.6))
    snowcol=mix(.10,(.92,.963,1.,1.),quartz,'MULTIPLY')
    surface=mix(blanket,ground,snowcol)
    if k==1:surface=mix(.54,surface,(.386,.66,1.,1.),'MULTIPLY')
    relief=tex('cliff_side',vec(p,.0092),'disp')
    lith=add(mul(.71,tectonic),add(mul(.83,relief),mul(1.49,tex('rock_06',vec(p,.00136),'disp'))))
    if not hill:
        cracks=ramp(noise(p,.027,5,.643),[(.30,(.06,.065,.072)),(.41,(.18,.196,.299)),(.498,(.44,.51,.61)),(.62,(.965,.967,.972))])
        surface=mix(mul(.59,add(1.,mul(-.67,blanket))),surface,cracks,'OVERLAY')
    if hill:lith=add(tex('rocky_terrain',vec(p,.049),'disp'),mul(.32,noise(p,.34)))
    n=bump(lith,mul(.77,add(1,mul(-.89,blanket))),.31 if hill else 20)
    solid(surface,n)
    return mat

def make_heightfield(code):
    v=np.load(LIB/f'{k}{code}.npy')
    h,w=v.shape[:2]
    i=np.arange(w*h,dtype='i').reshape(h,w)[:-1,:-1].ravel()
    f=np.stack([i,i+1,i+w+1,i+w],-1)
    return mesh(code,v,f,[earth(code=='hill')],smooth=True)

def forest():
    from spruce import populate
    populate(globals())

def backdrop():
    # A real distant light field viewed through the same lens as the terrain.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=65000.)
    ob=bpy.context.object
    ob.name='Sky dome'
    for flag in ['visible_diffuse','visible_glossy','visible_transmission','visible_shadow']:setattr(ob,flag,False)
    mat=material('Sky radiance')
    if gray:
        q=node('Emission')
        link(q,0,(.8,.8,.8,1))
    else:
        im=bpy.data.images.load(str(LIB/'assets'/(['rocky_ridge_puresky','kloofendal_28d_misty','kloppenheim_01_puresky'][k]+'_4k.hdr')),check_existing=True)
        env=node('TexEnvironment',image=im)
        rot=node('VectorRotate',rotation_type='EULER_XYZ')
        link(rot,'Vector',node('NewGeometry').outputs['Position'])
        link(rot,'Rotation',[[.106,.0,.45],[.13,0.,-2.65],[.157,0.,-2.71]][k])
        link(env,'Vector',rot.outputs[0])
        q=node('Emission');vx=node('NewGeometry').outputs['Position']
        h=mul(xyz(vx),1/65000)
        sky=mix(.88,env.outputs[0],[(.044,.425,1.11,1),(.56,.73,1.21,1),(.73,.785,1.,1)][k],'MULTIPLY')
        if k:
            clouds=noise(vec(vx,1/65000),[0,4,6][k],8,.645)
            tone=ramp(clouds,[(.28,(.065,.26,.64) if k==2 else (.065,.116,.32)),(.48,(.31,.49,.865) if k==2 else (.47,.65,1.08)),(.565,(2.,1.58,1.16)),(.71,(.63,.66,.826))])
            sky=mix(.66,sky,tone,'MULTIPLY')
        sky=mix(mul(.47,bias(h,.278,-4.4)),sky,[(2.,1.65,.864,1),(2.89,2.24,2.36,1),(2.21,1.756,1.,1)][k])
        link(q,0,sky);link(q,1,[1.35,.182,.575][k])
    finish(q.outputs[0]);ob.data.materials.append(mat)
def lake_mask():
    mat=material('Water boundary')
    finish(node('Holdout').outputs[0])
    obj=mesh('Lake', [(-32000,-30,0),(32000,-30,0),(32000,45000,0),(-32000,45000,0)],[(0,1,2,3)],[mat])
    obj.visible_shadow=False
    return obj
def take(label):
    s.render.filepath=str(P/(label+('-2x' if prod else '')+'.png'))
    bpy.ops.render.render(write_still=True)
    if prod:
        import subprocess
        subprocess.run(['ffmpeg','-v','error','-y','-i',s.render.filepath,
            '-vf','format=gbrap,premultiply=inplace=1,scale=iw/2:ih/2:flags=lanczos,unpremultiply=inplace=1,format=rgba',
            '-frames:v','1','-update','1',str(P/(label+'.png'))],check=True)

def main():
    if renderFore:
        from botany import framing
        branch=framing(globals())
        # Reflected light from the sky and the lake on the shaded bark and petals.
        bpy.ops.object.light_add(type='AREA',location=(-2.,3.3,3.25))
        bounce=bpy.context.object
        bounce.data.size=4
        bounce.data.energy=[239,79,148][k]
        bounce.data.color=(.77,.855,1.)
        bounce.rotation_euler=(Vector((-3.,6.4,3.4))-bounce.location).to_track_quat('-Z','Y').to_euler()
        sun.data.energy*=.82
        if k==2:sun.rotation_euler=Vector((.94,.52,-.49)).to_track_quat('-Z','Y').to_euler()
        camera.data.dof.use_dof=True
        camera.data.dof.focus_distance=6.35
        camera.data.dof.aperture_fstop=1.25
    else:
        for key in ('rock','hill'):make_heightfield(key)
        backdrop()
        if 'forest' in globals() and not gray:forest()
        water=lake_mask()
    if gray:
        clay=plain('Clay',(.27,.32,.35))
        for ob in s.objects:
            if ob.type=='MESH' and ob.name not in ['Lake','Sky dome']:
                for j in range(len(ob.data.materials)):ob.data.materials[j]=clay
        take('clay')
        camera.location.x-=520
        camera.location.z+=170
        camera.rotation_euler=(Vector((-1840,8800,650))-camera.location).to_track_quat('-Z','Y').to_euler()
        take('side')
        return
    if renderFore:
        if not prod:
            take('botany')
            return
        s.render.use_border=True;s.render.use_crop_to_border=True
        s.render.border_min_x=0;s.render.border_max_x=560/1920
        s.render.border_min_y=0;s.render.border_max_y=1
        s.cycles.samples=16
        # Seven evaluated meshes for a continuous, very small wind load.
        # Weight changes with distance to the support and the age of the limb.
        base=np.empty(len(branch.data.vertices)*3,dtype='f')
        branch.data.vertices.foreach_get('co',base)
        x,y,z=base.reshape(-1,3).T
        px=960+x*1580/y;py=439-(z-2.8)*1580/y
        arm=np.clip((px+75.-.06*py)/485.,0.,1.15)**1.45
        sgn=np.where(py<378,1.,-.68)
        bend=np.stack((arm*1.87,arm*4.3,arm*sgn*4.8),axis=-1)
        if k==0:
            herb=(y<6.05)*np.clip((670-py)/175,0,1.15)
            bend[:,0]+=3.3*herb
        bend[(py>420)&(y>=6.04)&(y<6.74)]*=.06
        bpy.ops.wm.save_as_mainfile(filepath=str(P/'Shore.blend'),compress=True)
        for step in [0,-3,-2,-1,1,2,3]:
            coords=base.reshape(-1,3)+bend*(.00405*step/3.)
            branch.data.vertices.foreach_set('co',coords.astype('f').ravel())
            branch.data.update()
            take('wind'+str(step+3))
        return
    if prod:
        bpy.ops.wm.save_as_mainfile(filepath=str(P/'Terrain.blend'),compress=True)
    take('land')
    if prod:
        water.hide_render=True
        camera.location.z*=-1.
        take('mirror')
sys.path.insert(0,str(ROOT))
main()
