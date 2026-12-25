"""Run in Blender after elevations.py. One orthographic camera per landscape."""
import bpy, math, json
from pathlib import Path
import numpy as np
from mathutils import Vector

D=Path(__file__).resolve().parents[2]/'.local/Mountains-25/real'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=3
sc.cycles.use_denoising=False
sc.view_settings.view_transform='Standard'
sc.render.resolution_percentage=100
sc.render.resolution_x=1888
sc.render.resolution_y=264
sc.world=bpy.data.worlds.new('Overcast')
sc.world.color=(.93,.93,.93)

def land(j):
    p=json.loads((D/f'profile{j}.json').read_text())
    m=np.load(D/f'dem{j}.npy')
    # Seal near edge below the waterline. All three supports are continuous.
    m=np.vstack((np.full(m.shape[1],-80),m))
    h,w=m.shape
    y=np.r_[-0.1,np.linspace(0,p['depth'],h-1)]
    xyz=np.stack(np.broadcast_arrays(np.arange(w)-944,y[:,None],m),-1).astype('f')
    idx=np.arange(w*h,dtype='i').reshape(h,w)[:-1,:-1]
    q=np.stack([idx,idx+1,idx+w+1,idx+w],-1)
    mesh=bpy.data.meshes.new(p['view'][0])
    mesh.vertices.add(w*h)
    mesh.vertices.foreach_set('co',xyz.ravel())
    mesh.loops.add(q.size)
    mesh.loops.foreach_set('vertex_index',q.ravel())
    mesh.polygons.add(q.size//4)
    mesh.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i'))
    mesh.update()
    ob=bpy.data.objects.new(mesh.name,mesh)
    sc.collection.objects.link(ob)
    mat=bpy.data.materials.new('Terrain')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    factor=nodes.new('ShaderNodeSeparateXYZ')
    mat.node_tree.links.new(nodes.new('ShaderNodeTexCoord').outputs['Generated'],factor.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(.026,.031,.037,1)
    ramp.color_ramp.elements[1].color=(.48,.50,.53,1)
    mat.node_tree.links.new(factor.outputs['Y'],ramp.inputs['Fac'])
    mat.node_tree.links.new(ramp.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])
    mesh.materials.append(mat)
    return ob

terrain=[land(j) for j in range(3)]
bpy.ops.object.light_add(type='SUN',location=(-800,-60,550))
sun=bpy.context.object
sun.data.energy=2.1
sun.rotation_euler=Vector((1,.26,-.72)).to_track_quat('-Z','Y').to_euler()
sun.data.angle=.05
bpy.ops.object.camera_add()
cam=sc.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.clip_end=15000
for j,ob in enumerate(terrain):
    for b in terrain:
        b.hide_render=b!=ob
        b.hide_viewport=b!=ob
    for suffix,pos,width in [('side',(410,-4100,440),2110),('face',(0,-4100,132),1888)]:
        cam.location=pos
        cam.data.ortho_scale=width
        cam.rotation_euler=(Vector((0,680,132))-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(D/f'{suffix}{j}.png')
        bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'ranges.blend'))
