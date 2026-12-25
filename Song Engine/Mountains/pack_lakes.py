"""Pack portable Cycles scenes. Run from Blender after scene.py full and forefull."""
from pathlib import Path
import bpy
import sys

root=Path(__file__).resolve().parent
src=root.parents[1]/'.local/Mountains-25/cg'
out=root/'Blender'
out.mkdir(exist_ok=True)
labels=['Summer','Winter','Spring']

def water_material():
    # A reflective preview in Blender. The final film uses the second camera
    # and the time-dependent water shader in lake.cu.
    m=bpy.data.materials.new('Lake preview')
    m.use_nodes=True
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    p=nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(.048,.197,.244,1)
    p.inputs['Metallic'].default_value=.64
    p.inputs['Roughness'].default_value=.097
    geo=nodes.new('ShaderNodeNewGeometry')
    scale=nodes.new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(.56,.96,1.)
    noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=1.5
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.034
    bump.inputs['Strength'].default_value=.48
    for i,v in enumerate([geo,scale,noise,bump]):v.location=((i-4)*235,0)
    link(geo.outputs['Position'],scale.inputs[0])
    link(scale.outputs[0],noise.inputs[0])
    link(noise.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],p.inputs['Normal'])
    return m

def validate():
    assert len(bpy.data.scenes)==3
    for s in bpy.data.scenes:assert s.camera and s.camera in s.objects[:]
    images=[im for im in bpy.data.images if im.source=='FILE' and im.type=='IMAGE']
    assert images and all(im.packed_file for im in images)
    assert not any(block.library for block in bpy.data.user_map()),'Linked asset'
    print('Packed',len(images),'images. Scenes:',list(bpy.data.scenes.keys()),flush=True)

def pack(i):
    d=src/str(i)
    path=out/(labels[i]+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(d/'Terrain.blend'))
    current=bpy.context.scene
    current.name='01  Lakeside study'
    with bpy.data.libraries.load(str(d/'Shore.blend'),link=False) as (source,dest):
        dest.scenes=source.scenes[:]
    close=dest.scenes[0]
    close.name='03  Near shore'
    land=current.copy()
    land.name='02  Terrain and lake matte'
    for s in [land,close,current]:
        s.render.resolution_percentage=100
        s.use_fake_user=True
        s.render.filepath='//frames/'+s.name+'-'
        s.render.fps=30
    matte=current.objects['Lake']
    lake=matte.copy()
    lake.data=matte.data.copy()
    lake.data.materials[0]=water_material()
    current.collection.objects.unlink(matte)
    lake.name='Water for the study'
    current.collection.objects.link(lake)
    for ob in close.objects:
        if ob.type=='MESH' or ob.type=='LIGHT' and ob.data.type=='AREA':
            current.collection.objects.link(ob)
    sys.path.insert(0,str(root))
    from flight_study import animate
    animate(current,i)
    current.cycles.use_denoising=True
    current.cycles.samples=24
    current.objects['Sky dome'].visible_glossy=True
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                space=a.spaces.active
                space.clip_end=160000
                space.clip_start=.25
                space.overlay.show_overlays=False
                space.region_3d.view_perspective='CAMERA'
                space.region_3d.view_camera_zoom=15
    bpy.ops.file.pack_all()
    for lib in list(bpy.data.libraries):
        if not any(block.library==lib for block in bpy.data.user_map()):bpy.data.libraries.remove(lib)
    validate()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    validate()
    assert len(bpy.context.scene.objects)>5 and bpy.context.scene.name==current_name
    scene=bpy.context.scene
    for prefix,f in [('Outbound',151),('Return',727 if i!=2 else 749)]:
        ob=scene.objects[prefix+' / Flight 2 / Gull 1']
        scene.frame_set(f)
        assert not ob.hide_render
        pos=ob.location.copy()
        lift=ob.data.shape_keys.key_blocks['Shoulder lift'].value
        scene.frame_set(f+3)
        assert (ob.location-pos).length>.87
        assert abs(lift-ob.data.shape_keys.key_blocks['Shoulder lift'].value)>.0001
    scene.frame_set(151)
    print('Verified outbound and return positions and wing deformation',flush=True)
    if '--test' in sys.argv:
        s=bpy.context.scene
        s.render.resolution_percentage=40
        s.cycles.samples=4
        s.render.filepath=str(d/'study.png')
        bpy.ops.render.render(write_still=True)

current_name='01  Lakeside study'
for i in range(3):pack(i)
