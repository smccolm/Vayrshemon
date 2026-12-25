"""Audit the complete trajectory of each bird before and after the vocal."""
from analyse import *
from flight import F, path
from render import opening
import math

def audit(k,end):
    n=list(seasons)[k-10]
    s=read(folder(n)/'performance.json')
    last=s['screenEnd']-s['outro'] if end else sum(opening(s))
    active=last-.90 if end else last-1.55
    missing=[];pops=[];seen={};traces={}
    for f in range(math.ceil(last*30)):
        t=f/30
        live={}
        for d,g,i,loc,v,r,b,u in path(t,k,end):
            x=960+F*loc[0]/d
            y=439-(loc[2]-2.8)*F/d
            live[g,i]=(x,y,d)
            if f and (g,i) not in seen and 0<x<1140 and 0<y<636:pops.append(('appear',round(t,1),g,i,round(x),round(y)))
            if 0<x<1040 and 0<y<636 and (not end or t>1.55) and t<active:
                traces.setdefault((g,i),[]).append([t,x,y,d])
        for (g,i),(x,y,d) in seen.items():
            if (g,i) not in live and 0<x<1140 and 0<y<636:pops.append(('leave',round(t,1),g,i,round(x),round(y)))
        if not any(80<x<1020 and 15<y<608 for x,y,d in live.values()):missing.append(round(t,2))
        seen=live
    flight=np.asarray(traces[1,0])
    duration=flight[-1,0]-flight[0,0]
    travel=float(np.ptp(flight[:,1]))
    print(n,end,'missing',len(missing),missing[:3],'pops',pops[:9],
          'lead',np.round([duration,travel,flight[0,3],flight[-1,3]],2))
    return dict(frames=math.ceil(last*30),pop=pops,missing=missing,
                travelPixels=round(travel,2),seconds=round(float(duration),2),
                startDepth=round(flight[0,3],2),endDepth=round(flight[-1,3],2))
def audit_all():
    report={n:[audit(10+k,end) for end in (False,True)] for k,n in enumerate(seasons)}
    assert all(not cut['pop'] and not cut['missing'] and cut['travelPixels']>400
               and cut['startDepth']>cut['endDepth'] for pair in report.values() for cut in pair)
    return report

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    write(D/'Flight checks.json',audit_all())
