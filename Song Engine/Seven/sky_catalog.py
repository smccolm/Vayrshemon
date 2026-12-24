"""Build a compact reference of HIP measurements for the northern sky vignettes."""
from session import D,sub,read,save
import numpy as np
from scipy.spatial import cKDTree

def vectors(ab):
    a,b=np.radians(np.array(ab)).T
    return np.column_stack((np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)))

def collect():
    cache=sub('12')/'Pole'
    catalog=read(cache/'stars.json')['features']
    groups={f['id']:f['geometry']['coordinates'] for f in read(cache/'figures.json')['features']}
    tree=cKDTree(vectors([f['geometry']['coordinates'] for f in catalog]))
    sources={}
    for name in ['Cas','Cyg','Lyr','Ori','Tau','Gem','Leo','CrB','Dra','UMa','UMi','Del']:
        print(name,end=' ')
        for points in groups[name]:
            ds,idx=tree.query(vectors(points))
            print(' '.join(str(catalog[n]['id'])for n in idx),end=' / ')
            for d,n in zip(ds,idx):
                if d>.0001:print('offset',round(d,4))
                rec=catalog[n];pr=rec['properties']
                sources[str(rec['id'])]=[*rec['geometry']['coordinates'],pr['mag'],float(pr['bv'] or .1)]
        print()
    from north import GROUPS
    used=sorted(set(i for *_,chains in GROUPS for chain in chains for i in chain))
    save(D/'north.json',{str(i):sources[str(i)] for i in used})
if __name__=='__main__':collect()
