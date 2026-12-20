"""Join the two original contours with an oriented, watertight bevel."""
from pathlib import Path
from math import dist
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
import json
from functools import lru_cache
work=Path(__file__).resolve().parent
f=TTFont(work.parents[2]/'data/runtime-fonts/Thimfora_79.ttf')
class Contours(BasePen):
    def __init__(self):
        super().__init__(None)
        self.parts=[]
    def _moveTo(self,p):
        self.part=[p]
    def _lineTo(self,p):
        if p!=self.part[-1]:self.part.append(p)
    def _qCurveToOne(self,a,b):
        p=self.part[-1]
        for t in (.25,.5,.75,1):
            self._lineTo(tuple(round(p[i]*(1-t)**2+2*a[i]*(1-t)*t+b[i]*t*t,4) for i in (0,1)))
    def _closePath(self):
        if self.part[0]==self.part[-1]:self.part.pop()
        self.parts.append(self.part)
def area(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
def poly(a):
    return sum(area((0,0),p,q) for p,q in zip(a,a[1:]+a[:1]))
def relief(char):
    p=Contours()
    f.getGlyphSet()[f.getBestCmap()[ord(char)]].draw(p)
    outer,inner=p.parts
    outer=outer[::-1]
    assert poly(outer)>poly(inner)>0
    n,m=len(outer),len(inner)
    # Solve a cyclic correspondence. Reject all folded or zero-area facets.
    def best(k):
        @lru_cache(None)
        def solve(i,j):
            if i==n and j==m:return 0,[]
            a,b=i%n,(k+j)%m
            u,v=(a+1)%n,(b+1)%m
            candidates=[]
            if i<n and area(outer[a],outer[u],inner[b])>1e-6:
                score,tail=solve(i+1,j)
                candidates.append((score+dist(outer[u],inner[b])**2,[[a,u,n+b]]+tail))
            if j<m and area(outer[a],inner[v],inner[b])>1e-6:
                score,tail=solve(i,j+1)
                candidates.append((score+dist(outer[a],inner[v])**2,[[a,n+v,n+b]]+tail))
            return min(candidates,default=(float('inf'),[]))
        return solve(0,0)
    score,facets=min(map(best,range(m)))
    assert score<float('inf') and len(facets)==n+m,char
    xy=outer+inner
    assert abs(sum(area(*(xy[j] for j in tri)) for tri in facets)-poly(outer)+poly(inner))<.001
    vertices=[[*q,6] for q in outer]+[[*q,16] for q in inner]+[[*q,0] for q in outer]
    sides=[[n+m+i,n+m+(i+1)%n,(i+1)%n,i] for i in range(n)]
    faces=facets+[list(range(n,n+m)),list(reversed(range(n+m,2*n+m)))]+sides
    oriented=[(a,b) for face in faces for a,b in zip(face,face[1:]+face[:1])]
    assert len(set(oriented))==len(oriented) and all((b,a) in oriented for a,b in oriented)
    return dict(points=vertices,faces=faces,bevels=len(facets),outer=n)
all_shapes=[relief(ch) for ch in '0123456789ÀÁ.']
print('Closed meshes',len(all_shapes),'bevel facets',sum(g['bevels'] for g in all_shapes))
(work/'relief.json').write_text(json.dumps(all_shapes,separators=(',',':')))
