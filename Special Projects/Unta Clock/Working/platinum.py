"""The Meridian bridge. Orthographic 0.1 mm/dial unit, 20 pixels/mm in the reference."""
from pathlib import Path
from math import radians, pi, atan2, cos, sin, tan
import bpy, json, sys
from mathutils import Vector

root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=12
s.cycles.use_denoising=True
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
for device in prefs.get_devices_for_type('OPTIX'): device.use=(device.type=='OPTIX')
s.cycles.device='GPU'
s.unit_settings.system='METRIC'
s.unit_settings.scale_length=.001
s.render.resolution_x,s.render.resolution_y=1440,720
s.render.resolution_percentage=100
s.render.image_settings.color_mode='RGB'
s.render.image_settings.file_format='PNG'
s.render.film_transparent=False
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Studio')
s.world.use_nodes=True
amb=s.world.node_tree.nodes.get('Background').inputs['Color']
amb.default_value=(.3,.32,.35,1)
def coat(name,rgb,metal=0,roughness=.45):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',roughness)]:
        bs.inputs[k].default_value=v
    return mat

# Round the six plan corners. The concentric arcs stay parallel even on the
# sloping ends. Extrude outwards from the tabletop through two tangent rolls.
corners=[(31.8,0),(30.2,7),(-30.2,7),(-31.8,0),(-30.2,-7),(30.2,-7)]
def rim(R):
    for i,p in enumerate(corners):
        pt=Vector(p)
        a=(pt-Vector(corners[i-1])).normalized()
        b=(Vector(corners[(i+1)%6])-pt).normalized()
        a=Vector((a.y,-a.x))
        b=Vector((b.y,-b.x))
        centre=pt-(a+b)*R/(1+a.dot(b))
        lo,hi=atan2(a.y,a.x),atan2(b.y,b.x)
        if hi<lo:hi+=2*pi
        for k in range(25):
            t=lo+(hi-lo)*k/24
            yield centre,Vector((cos(t),sin(t)))

angle=radians(33)
inner,outer,run,wall=1.36,1.03,.535,.14
ring=[(0,0,0)]
for i in range(1,17):
    t=angle*i/16
    ring.append((inner*sin(t),inner*(1-cos(t)),t))
x,h,_=ring[-1]
x,h=x+run,h+run*tan(angle)
ring.append((x,h,angle))
for i in range(1,25):
    t=angle+(pi/2-angle)*i/24
    ring.append((x+outer*(sin(t)-sin(angle)),h+outer*(cos(angle)-cos(t)),t))
width,height,_=ring[-1]
height+=wall
ring.append((width,height,pi/2))
print('Profile width and height',width,height,flush=True)
R=width+.46
plan=list(rim(R))
pts,norms,faces=[],[],[]
n=len(plan)
for k,(offset,drop,t) in enumerate(ring):
    for j,(c,v) in enumerate(plan):
        pts.append((*(c+v*(R-width+offset)),height-drop))
        norms.append((v.x*sin(t),v.y*sin(t),cos(t)))
        if k:
            a=(k-1)*n+j
            b=(k-1)*n+(j+1)%n
            faces.append([a,a+n,b+n,b])
faces.extend([list(range(n)),list(reversed(range(len(pts)-n,len(pts))))])
mesh=bpy.data.meshes.new('Rolled bevel')
mesh.from_pydata(pts,[],faces)
assert not mesh.validate()
mesh.update()
for f in mesh.polygons:f.use_smooth=True
mesh.normals_split_custom_set([norms[l.vertex_index] if l.index<len(mesh.loops)-n else (0,0,-1) for l in mesh.loops])
bridge=bpy.data.objects.new('Platinum',mesh)
s.collection.objects.link(bridge)
mesh.materials.append(coat('Clay',(.44,.44,.44)))
bpy.ops.mesh.primitive_cube_add(location=(0,0,-.5),scale=(100,100,.5))
ground=bpy.context.object
ground.name='Dial'
ground.data.materials.append(coat('Base',(.14,.14,.14)))
def aim(o):
    o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(loc,w,h,power):
    bpy.ops.object.light_add(type='AREA',location=loc)
    o=bpy.context.object
    o.data.energy=power
    o.data.shape='RECTANGLE'
    o.data.size=w
    o.data.size_y=h
    aim(o)
    return o
main=lamp((-20,32,44),50,18,35000)
fill=lamp((25,-18,15),26,5,4500)
bpy.ops.object.camera_add(location=(0,0,80))
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=72
def render(key):
    s.render.filepath=str(root/(key+'.png'))
    bpy.ops.render.render(write_still=True)
if '--light' not in sys.argv:
    render('bridge-gray')
    cam.location=(13,-62,27)
    aim(cam)
    cam.data.ortho_scale=76
    render('bridge-side')
    cam.location=(0,0,80)
    cam.rotation_euler=(0,0,0)
    cam.data.ortho_scale=72

# Shaped reflection cards. The gradient is on the light, not the surface.
main.hide_render=True
fill.hide_render=True
amb.default_value=(.035,.055,.09,1)
ground.data.materials[0]=coat('Midnight enamel',(.006,.021,.054),.1,.45)
mesh.materials[0]=coat('Platinum',(.68,.674,.655),1,.10)
def reflector(name,loc,size,rotation,stops):
    bpy.ops.mesh.primitive_plane_add(size=2,location=loc,rotation=tuple(radians(a) for a in rotation))
    panel=bpy.context.object
    panel.scale=(*size,1)
    panel.visible_camera=False
    panel.name=name
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    panel.data.materials.append(mat)
    nodes=mat.node_tree.nodes
    nodes.clear()
    link=mat.node_tree.links.new
    uv=nodes.new('ShaderNodeTexCoord')
    xyz=nodes.new('ShaderNodeSeparateXYZ')
    tone=nodes.new('ShaderNodeValToRGB')
    send=nodes.new('ShaderNodeEmission')
    terminal=nodes.new('ShaderNodeOutputMaterial')
    tone.color_ramp.elements.remove(tone.color_ramp.elements[1])
    for i,(pos,intensity,*tint) in enumerate(stops):
        stop=tone.color_ramp.elements.new(pos) if i else tone.color_ramp.elements[0]
        stop.position=pos
        rgb=tint[0] if tint else (1.,1.,1.)
        stop.color=(*(v*intensity for v in rgb),1)
    link(uv.outputs['Generated'],xyz.inputs[0])
    link(xyz.outputs['X'],tone.inputs['Fac'])
    link(tone.outputs[0],send.inputs['Color'])
    link(send.outputs[0],terminal.inputs[0])
cool=(.72,.84,1)
warm=(1,.95,.84)
reflector('Overhead silk',(0,0,42),(44,18),(0,0,-25),[
    (0,.11,cool),(.16,.225,cool),(.29,1.7,cool),(.33,5.7),(.398,8.8,warm),
    (.406,.88),(.57,.61,cool),(.62,.32,cool),(.70,2.1),(.77,6.1),(.79,.43,cool),(1,.15,cool)])
reflector('Upper bank',(0,34,15),(48,11),(90,0,0),[
    (0,.1,cool),(.15,.6),(.26,9),(.4,3),(.42,.35,cool),(.71,1.2),(.84,12,warm),(.95,1.8)])
reflector('Lower bank',(0,-34,18),(49,7),(90,0,0),[
    (0,.12),(.19,.3,cool),(.31,1.3,cool),(.4,.12),(.66,.05),(.78,.82),(.89,4.6),(.95,.29)])
for i in (-1,1):
    reflector('End window',(i*47,0,7.5),(15,6),(90,0,90),[
        (0,.08),(.21,.11,cool),(.37,4),(.53,.22,cool),(.7,.59),(.79,10),(.92,.08)])
reflector('Rim window',(0,28,37),(45,12),(0,0,0),[(0,.12),(.24,8),(.53,6),(.81,3),(.93,.8)])
reflector('Bounce',(0,-28,32),(45,12),(0,0,0),[(0,.3),(.22,1.9),(.63,.56),(.86,.15),(.93,.41)])
reflector('Foot line',(0,-36,3),(45,1.8),(90,0,0),[(0,.4),(.35,14),(.77,4),(.97,.31)])
reflector('Back kick',(0,34,1.6),(45,1.6),(90,0,0),[(0,.14),(.22,4),(.42,.15),(.76,.65),(.98,1)])
for i in (-1,1):
    reflector('Side return',(i*45,0,25),(17,10),(90,0,90),[(0,3),(.26,.32),(.55,.2),(.69,4),(.99,.18)])
s.cycles.samples=64
render('bridge-polished')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Platinum.blend'))
