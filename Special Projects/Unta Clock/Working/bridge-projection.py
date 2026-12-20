"""Run from the saved Platinum.blend to compare SVG tangencies with mesh vertices."""
import bpy, json, re
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from xml.etree import ElementTree as ET
from mathutils import Vector
root=Path(__file__).resolve().parent
s=bpy.context.scene
mesh=s.objects['Platinum']
g=ET.parse(root.parent/'Meridian.svg').find('.//{*}g[@data-platinum]')
def check(path,k):
    nodes=[]
    for op,coords in re.findall(r'([MAHL])([^MAHLZ]+)',path.get('d')):
        vals=list(map(float,coords.split()))
        nodes.append((vals[-1],nodes[-1][1]) if op=='H' else tuple(vals[-2:]))
    assert nodes[0]==nodes[-1] and len(nodes)==13
    probes=[]
    for j in range(6):
        for off in (0,24):
            world=mesh.matrix_world @ mesh.data.vertices[k+25*j+off].co
            ndc=world_to_camera_view(s,s.camera,world)
            coord=Vector(((ndc.x-.5)*1440,(.5-ndc.y)*720))
            error=min((coord-Vector((2*x,2*y))).length for x,y in nodes)
            probes.append({'blenderPxFromCentre':list(coord),'distancePx':error})
    worst=max(q['distancePx'] for q in probes)
    assert worst<.005
    return {'samples':probes,'maxOffsetPx':worst}
# Outer lip at the foot and central plateau.
test={'outer':check(g[5],len(mesh.data.vertices)-150),'flat':check(g[-1],0)}
print({k:v['maxOffsetPx'] for k,v in test.items()})
(root/'bridge-projection.json').write_text(json.dumps(test,indent=2)+'\n')
