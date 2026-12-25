"""Bake three orthographic skyline profiles from local Mapzen Skadi HGT tiles."""
from pathlib import Path
import gzip
import numpy as np
from scipy.ndimage import map_coordinates
D=Path(__file__).resolve().parents[2]/'.local/Mountains-25/real'
def tile(name):
    raw=gzip.decompress((D/(name+'.hgt.gz')).read_bytes())
    return np.frombuffer(raw,'>i2').reshape(3601,3601).astype('f')

def field(dem,left,width,base,front,back,w=1888,h=580):
    # Geographic lat/lon coordinates. The observer looks west in Wyoming
    # and Montana, south in Alaska. Distances are in metres.
    lat,lon=int(dem[1:3]),-int(dem[-3:])
    t=tile(dem)
    if lat==63:
        t=np.hstack((t[:,:-1],tile('N63W151')))
    xx=left+np.linspace(0,width,w)
    z=np.linspace(front,back,h)[:,None]
    if lat==63:
        x=(xx-lon)*3600
        y=(lat+1-z)*3600
    else:
        y=(lat+1-xx)*3600
        x=(z-lon)*3600
    m=map_coordinates(t,np.broadcast_arrays(y,x),order=1,mode='nearest')
    return m
# Geographical extent along the picture, datum, nearest and farthest section.
views=[
 ('N48W114',48.642,.335,1450,-113.378,-113.682),
 ('N63W152',-151.696,1.66,450,63.436,63.003),
 ('N43W111',43.606,.383,1940,-110.662,-110.944),
]
if __name__=='__main__':
    import json
    crests=[]
    for i,v in enumerate(views):
        m=field(*v,w=1889,h=421)
        lat=int(v[0][1:3])
        depth=(v[4]-v[5])*111100*np.cos(np.deg2rad(v[1]+v[2]*.5) if lat!=63 else 0)
        # Small camera depression across the range. Datum = the far shore.
        m=m-v[3]+(depth*np.tan(np.deg2rad([.25,.15,.38][i]))*np.linspace(0,1,len(m))[:,None])
        m=m*([98,106,106][i]/m.max())
        span=111100*v[2]*(1 if lat!=63 else np.cos(np.deg2rad(63.2)))
        scale=depth*1888/span
        data=dict(view=v,depth=scale,crest=m.max(axis=0).tolist(),peak=int(m.max(axis=0).argmax()))
        (D/f'profile{i}.json').write_text(json.dumps(data))
        np.save(D/f'dem{i}.npy',m.astype('f'))
        crests.append(np.round(m.max(axis=0),2).tolist())
    Path(__file__).with_name('ridges.json').write_text(json.dumps(crests,separators=(',',':'))+'\n','utf8',newline='\n')
