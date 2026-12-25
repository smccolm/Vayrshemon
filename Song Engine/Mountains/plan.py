"""Orthographic layout of three 1920 x 636 animated title fields, Blender 5.3."""
from pathlib import Path
import bpy, math, random, json
from mathutils import Vector
d=Path(__file__).resolve().parents[2]/'.local/Mountains-25'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=2
s.cycles.use_denoising=False
s.view_settings.view_transform='Standard'
s.render.resolution_x=1920
s.render.resolution_y=1908
s.render.resolution_percentage=100
s.world=bpy.data.worlds.new('World')
s.world.color=(.36,.36,.36)
bpy.ops.object.camera_add(location=(960,-5200,954),rotation=(math.pi/2,0,0))
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=1920
cam.data.clip_end=10000
bpy.ops.object.light_add(type='SUN')
light=bpy.context.object
light.rotation_euler=Vector((1,.43,-.85)).to_track_quat('-Z','Y').to_euler()
light.data.energy=2.1
light.data.angle=.06
def material(name,value,flat=False):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(value,)*3+(1.,)
    shader.inputs['Roughness'].default_value=1
    if flat:
        shader.inputs['Base Color'].default_value=(0,0,0,1)
        shader.inputs['Emission Color'].default_value=(value,value,value,1)
        shader.inputs['Emission Strength'].default_value=1
    return m
def obj(name,points,faces,mat):
    me=bpy.data.meshes.new(name)
    me.from_pydata(points,[],faces);me.update()
    ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob
def plane(name,y,u,v,material):
    return obj(name,[(0,y,u),(1920,y,u),(1920,y,v),(0,y,v)],[(0,1,2,3)],material)
def refine(pts,amp):
    out=[]
    for (x,p),(z,q) in zip(pts,pts[1:]):
        out.append((x,p))
        if z-x>5:
            mid=(x+z)/2
            r=(p+q)/2+rng.uniform(-1,1)*(z-x)**.78*amp
            out+=refine([(x,p),(mid,r),(z,q)],amp)[1:-1]
    return out+[pts[-1]]
def ridge(label,anchors,level,dist,mat,noise):
    pts=refine(anchors,noise)
    V=[];F=[]
    rows=18
    for k,(x,h) in enumerate(pts):
        for j in range(rows):
            r=j/(rows-1)
            V.append((x,dist-(h*.71+33)*r+math.sin(x/28+.45*math.sin(x/6)+r*4)*18+rng.uniform(-3,3),level+max(0,h*(1-r)+rng.uniform(-5,5)*math.sin(r*math.pi))))
            b=len(V)-1
            if k*j:F.extend([(b-rows-1,b-1,b),(b,b-rows,b-rows-1)])
    obj(label,V,F,mat)
    return pts
landmarks={}
for i,name in enumerate(['Summer','Winter','Spring']):
    rng=random.Random(261+i)
    base=636*(2-i);level=base+176
    plane(name+' sky',1800,base,base+636,material(name+' sky',.62,True))
    plane(name+' lake',-80,base,level,material(name+' water',.16,True))
    x,h=[(567,322),(493,393),(627,349)][i]
    ridge(name+' far',[(0,187),(159,222),(360,180),(770,218),(898,264),(1100,160),(1440,135),(1782,212),(1920,189)],level,1340,material(name+' air',.48),.55)
    summits=[[(0,140),(125,208),(247,110),(395,248),(485,208),(x,h),(626,276),(696,282),(759,173),(900,127),(1082,64)],[(0,254),(147,162),(309,250),(x-85,277),(x,h),(528,351),(571,306),(640,309),(793,161),(856,191),(1082,107)],[(0,168),(187,133),(321,312),(424,241),(472,270),(525,237),(x,h),(781,197),(886,212),(1100,107)]][i]
    peaks=ridge(name+' crags',summits+[(1357,169),(1482,128),(1681,181),(1920,123)],level,910,material(name+' rock',.34),.45)
    ridge(name+' valley',[(0,172),(255,163),(433,83),(597,45),(824,116),(972,163),(1322,77),(1707,116),(1920,182)],level,520,material(name+' valley',.15),.17)
    ridge(name+' forest',[(0,132),(127,75),(415,21),(622,4),(830,47),(1088,94),(1340,76),(1522,60),(1742,103),(1920,159)],level,250,material(name+' pine',.045),.11)
    landmarks[name]=dict(summit=[x,460-h],waterline=460,contour=[[a,460-b] for a,b in peaks])
(d/'landmarks.json').write_text(json.dumps(landmarks))
def export(name):
    s.render.filepath=str(d/(name+'.png'))
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(d/'plan.blend'))
export('plan')
cam.location=(2250,-5200,1570)
cam.rotation_euler=(Vector((960,620,954))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=2500
s.render.resolution_percentage=50
export('angle')
