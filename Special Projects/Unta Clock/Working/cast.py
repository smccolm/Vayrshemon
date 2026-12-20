"""Blender, orthographic millimetre relief. Read from the same mesh as the SVG dials."""
import bpy, json
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parent
shapes=json.loads((root/'relief.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=12
s.cycles.use_denoising=True
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
for device in p.get_devices_for_type('OPTIX'):device.use=(device.type=='OPTIX')
s.cycles.device='GPU'
s.unit_settings.system='METRIC'
s.unit_settings.scale_length=0.001
s.render.resolution_x=1440
s.render.resolution_y=1200
s.render.resolution_percentage=100
s.render.image_settings.color_mode='RGB'
s.render.image_settings.file_format='PNG'
s.render.film_transparent=False
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Ambient')
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.33,.36,.4,1)
def metal(label,col,rough=.35,met=.0):
    mat=bpy.data.materials.new(label)
    mat.use_nodes=True
    node=mat.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value=(*col,1)
    node.inputs['Metallic'].default_value=met
    node.inputs['Roughness'].default_value=rough
    return mat
gray=metal('Construction',(.42,.42,.42))
plate=metal('Dial',(.14,.14,.14))
gold=metal('Gold',(.92,.51,.095),.245,.92)
navy=metal('Blue enamel',(.006,.025,.065),.23,.28)
light=metal('Pale gold',(.98,.69,.31),.34,.72)
bpy.ops.mesh.primitive_cube_add(location=(0,0,-.5),scale=(65,65,.5))
ground=bpy.context.object
ground.data.materials.append(plate)
pieces=[]
for idx,d in enumerate(shapes):
    x=((idx%4)-1.5)*11
    y=(1-idx//4)*11.3+1
    ox,oy=134.5,159
    if idx==12:x,y,ox,oy=0,-15.3,63,47.5
    obj=bpy.data.meshes.new('Form %02d'%idx)
    obj.from_pydata([((a-ox)*.036,(b-oy)*.036,z*.036) for a,b,z in d['points']],[],d['faces'])
    assert not obj.validate()
    piece=bpy.data.objects.new(obj.name,obj)
    s.collection.objects.link(piece)
    piece.location=(x,y,0)
    obj.materials.append(gray)
    obj.materials.append(gray)
    obj.polygons[d['bevels']].material_index=1
    pieces.append(piece)
def aim(obj,point=(0,0,0)):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
def lamp(loc,size,power,color,height=None):
    bpy.ops.object.light_add(type='AREA',location=loc)
    a=bpy.context.object
    a.data.energy=power
    a.data.color=color
    a.data.shape='RECTANGLE'
    a.data.size=size
    a.data.size_y=height or size
    aim(a)
lamp((-31,28,32),31,34000,(1,.96,.89))
lamp((32,-16,16),30,9800,(.93,.95,1),6)
lamp((3,33,9),47,7700,(1,.91,.77),7)
lamp((-18,-12,48),56,6300,(1,1,1),13)
bpy.ops.object.camera_add(location=(0,0,72))
s.camera=bpy.context.object
s.camera.data.type='ORTHO'
s.camera.data.ortho_scale=48
s.camera.data.clip_end=300
def render(key):
    s.render.filepath=str(root/(key+'.png'))
    bpy.ops.render.render(write_still=True)
render('relief-control')
s.camera.location=(18,-63,41)
aim(s.camera)
s.camera.data.ortho_scale=56
render('relief-angle')
s.camera.location=(0,0,72)
aim(s.camera)
s.camera.data.ortho_scale=48
for i,o in enumerate(pieces):
    o.data.materials[0]=gold
    o.data.materials[1]=navy if i<6 else light
ground.data.materials[0]=metal('Ground',(.055,.09,.14),.4)
s.cycles.samples=24
render('relief-metal')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Numerals.blend'))
