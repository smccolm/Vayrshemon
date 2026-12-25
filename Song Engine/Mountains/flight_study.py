"""Editable Cycles gulls. Use the same camera positions and arm lengths as the films."""
import sys,math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).parent))
from gulls import MODEL,path,frame

def build_bird(scene):
    verts,faces,paint=MODEL
    me=bpy.data.meshes.new("Lake gull")
    me.from_pydata(verts[:,:3].tolist(),[],faces.tolist());me.update()
    colors,inds=np.unique(paint,axis=0,return_inverse=True)
    for c in colors:
        m=bpy.data.materials.new("Flight / "+" ".join(map(str,c.astype(int))))
        m.diffuse_color=tuple((c/255.)**2.2)+(1.,)
        me.materials.append(m)
    me.polygons.foreach_set('material_index',np.asarray(inds,'i').ravel())
    ob=bpy.data.objects.new("Gull",me)
    scene.collection.objects.link(ob)
    ob.rotation_mode='QUATERNION'
    ob.shape_key_add(name='Rest')
    def shape(name,motion):
        key=ob.shape_key_add(name=name)
        key.slider_min=-2.
        key.slider_max=2.
        key.data.foreach_set('co',np.ascontiguousarray(verts[:,:3]+motion,'f').ravel())
    x,y,z,side=verts.T
    w=np.abs(x)
    a=side!=0
    zero=x*0.
    for name,dist in [('Shoulder',np.minimum(w,.255)),('Wrist',np.clip(w-.255,0,.21)),('Primaries',np.maximum(0,w-.465))]:
        shape(name+' span',np.array([side*dist,zero,zero]).T)
        shape(name+' lift',np.array([zero,zero,a*dist]).T)
    shape('Sweep',np.array([zero,-a.astype(float)*(.008+.152)*(w/.74)**2,zero]).T)
    shape('Twist',np.array([zero,zero,a*(y-.012)*(.15*w/.74)]).T)
    return ob

def position(ob,f,state):
    d,g,i,loc,vel,roll,beat,drive=state
    ob.location=loc
    rot=Matrix(frame(vel,roll).T.tolist()).to_quaternion()
    rot.make_compatible(ob.rotation_quaternion)
    ob.rotation_quaternion=rot
    for key in ['location','rotation_quaternion']:
        ob.keyframe_insert(key,frame=f)
    up=.178+.735*drive*math.sin(beat)
    wrist=.034+drive*.98*math.sin(beat-.69)
    tips=-.188+drive*1.03*math.sin(beat-1.09)
    values=[]
    for angle in (up,wrist,tips):values.extend([math.cos(angle)-1,math.sin(angle)])
    values.extend([(.008+.076*drive*(.5+.5*math.cos(beat)))/.16,drive*math.cos(beat-.61)])
    for b,val in zip(ob.data.shape_keys.key_blocks[1:],values):
        b.value=val
        b.keyframe_insert('value',frame=f)

def animate(scene,season):
    cuts=[(False,1,[18.41,20.02,8.31][season]),(True,651,[4.67,4.67667,12.44][season])]
    for coda,first,length in cuts:
        label='Return' if coda else 'Outbound'
        scene.timeline_markers.new(label,frame=first)
        tracks={}
        for n in range(math.ceil(length*30)):
            for state in path(n/30,10+season,coda):
                tracks.setdefault(state[1:3],[]).append((n+first,state))
        for (g,i),samples in tracks.items():
            ob=build_bird(scene)
            ob.name=f'{label} / Flight {g+1} / Gull {i+1}'
            for j,(f,state) in enumerate(samples):
                if j%2==0 or j==len(samples)-1:position(ob,f,state)
            last=-1
            for f,state in samples:
                if f>last+1:
                    for cut,hidden in [(last+1,True),(f-1,True),(f,False)]:
                        for attr in ['hide_render','hide_viewport']:
                            setattr(ob,attr,hidden);ob.keyframe_insert(attr,frame=cut)
                last=f
            for attr in ['hide_render','hide_viewport']:
                setattr(ob,attr,True);ob.keyframe_insert(attr,frame=last+1)
    scene.frame_end=650+math.ceil(cuts[1][2]*30)
    scene.frame_set(151)
