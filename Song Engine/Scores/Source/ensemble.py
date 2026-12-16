"""Assemble seven playable lines and infer a chord chart from the separated accompaniment."""
from transcribe import *
names=['Lead','Choir','Descant','Guitar','Strings','Bass','Drums']
short=['Ld.','Ch.','Dsc.','Gtr.','Str.','Bs.','Dr.']
programs=[53,52,73,25,48,33,0]
channels=[0,1,2,3,4,5,9]
volumes=[103,71,69,83,70,87,78]
pans=[64,51,85,37,77,64,64]
marks=[[0,7,27,40,47,62,69,81,87,99,109,119,123,131,139,148,163,176,180,185],
       [0,7,20,34,40,56,68,74,86,96,108,114,126,132,138,146,154]]
def sections(i,g,b):
    d={int(np.argmin(abs(g[b]-s['a']))):s['name'] for s in lyrics[i]['pages']}
    d[0]='Opening'
    d[marks[i][-1]]=['Last answer','Cut-off'][i]
    return {str(j):chr(65+k)+'   '+d[j] for k,j in enumerate(marks[i])}
def drum(p):
    if p<=36:return 36
    if p in [37,38,39,40]:return 38
    if p in [46,49,51,52,55,57]:return 46 if p==46 else 49
    if p in [41,43,45,47,48,50,64]:return 45
    return 42
def instruments(i,g,b):
    N=len(g)-1
    backing=list(raw_events(i,'b',g))
    mix=[n for n in raw_events(i,'mix',g) if n[4] not in ['Drums','voice']]
    val,hit=matrix(mix,N)
    bp,on=evidence(i,'b',g)
    def score(a,e,p,v):
        return v+16*float(bp[a:e,p].max())+float(val[a:e,p].max())*.18+8*float(on[a,p])
    groups=[collections.defaultdict(list)for _ in range(5)]
    # Independent sustained voices, so a repeated pluck doesn't cut off the chord behind it.
    sustained=np.zeros((N,128),dtype='f')
    for a,e,p,v,z,*_ in backing+[(a,e,p,v,'tutti')for a,e,p,v,z,*_ in mix if z=='string ensemble' and e-a>=5]:
        if z=='Drums':
            groups[4][a].append((v,drum(p),e,v))
            continue
        if not 25<=p<=91:continue
        sc=score(a,e,p,v)
        if z=='electric bass':
            if p<=55 and sc>46:
                groups[3][a].append((sc-.95*(p-36),p,e,v))
            continue
        if p<40:continue
        if sc<52:continue
        if e-a>=6 and 50<=p<=81 and (z!='tutti' or sc>=77):
            u=2*round(a/2);w=min(N,2*round(e/2))
            sustained[u:w,p]=np.maximum(sustained[u:w,p],sc)
            if z=='tutti':continue
        if z=='tutti':continue
        if z=='acoustic guitar':
            if p<=78 and (sc>=56 or e-a>=2):
                groups[1][a].append((sc,p,e,v))
        elif p>=55 and (sc>=63 or e-a>=3):
            if e-a<6 or p>=70:groups[0][a].append((sc+.64*(p-64),p,e,v))
            elif p<70 and e-a<8 and sc>=75:groups[0][a].append((sc,p,e,v))
    parts=[]
    for k,attacks in enumerate(groups):
        line=[]
        if k==2:
            # Reduce held tones to playable divisi, favoring connected harmony.
            for a in range(0,N,2):
                cand=sustained[a].argsort()[::-1];ps=[]
                for p in cand:
                    if sustained[a,p]==0:break
                    if any(abs(p-q)<=1 or abs(p-q)==12 for q in ps):continue
                    ps.append(p)
                    if len(ps)==3:break
                if ps:line.append(event(a,a+2,sorted(ps),np.mean(sustained[a,ps])*.66))
            line=combine(line,64)
        else:
            times=sorted(attacks)
            for a,nxt in zip(times,times[1:]+[N]):
                ns=sorted(attacks[a],reverse=True)
                if k==3:
                    # Discard octave doubles without losing true changes in register.
                    best=ns[0]
                    pool=[n for n in ns if n[1]%12==best[1]%12 and n[0]>=best[0]-44]
                    ns=[min(pool,key=lambda n:n[1])]
                if k==4:
                    ps={p for s,p,e,v in ns if v>=45}
                    if 49 in ps or 46 in ps:ps.discard(42)
                    if 49 in ps:ps.discard(46)
                    if not ps:ps={ns[0][1]}
                    end=min(nxt,a+4-a%4)
                    vel=ns[0][3]
                else:
                    ps=[];ends=[];vs=[]
                    for sc,p,e,v in ns:
                        if any(abs(p-q)<=1 for q in ps):continue
                        if k==0 and ps and (p<max(ps) or sc<ns[0][0]-24):continue
                        if k==1 and ps and max(ps+[p])-min(ps+[p])>24:continue
                        ps.append(p);ends.append(e);vs.append(v)
                        if len(ps)==[2,4,3,1][k]:break
                    end=min(nxt,max(ends))
                    if nxt-end==1 and nxt-a<=4:end=nxt
                    vel=max(vs)*.84+6
                line.append(event(a,end,sorted(ps),vel))
        parts.append(line)
    # The last cut-off has only a short ringing attack. Let the written eighth speak.
    if i:
        for part in parts[:2]:
            if part and part[-1]['t']==b[-2]:part[-1]['end']=int(b[-2])+2
    return parts
def harmony(i,g,b,parts):
    N=len(g)-1
    wt=np.zeros((N,12));low=np.zeros_like(wt)
    for k in [3,4,5,2]:
        for n in parts[k]:
            a,e=n['t'],n['end']
            for p in n['p']:
                wt[a:e,p%12]+=[0,0,.45,1,.8,2.3][k]*(n['v']/81)**.7
                if k==5:low[a:e,p%12]+=1.4
    roots=([7,5,0,2,9,4,11],[10,3,5,7,0,2,9])[i]
    choices=[(p,'major' if k<3 else 'minor')for k,p in enumerate(roots[:6])]
    if i==0:choices.extend([(2,'major'),(2,'power')])
    else:choices.append((5,'power'))
    def assess(r,q,x,y):
        third=(r+(4 if q=='major' else 3))%12
        v=x[r]*1.08+x[(r+7)%12]*.85+y[r]*1.5
        if q=='power':return v-.035*x.sum()
        v+=1.03*x[third]
        if x[third]<x.sum()*.035:v-=x.sum()*.055
        if q=='minor':v-=x.sum()*.075
        return v
    result=[];last=None
    for k in range(len(b)-1):
        for a in range(b[k],b[k+1],8):
            x=wt[a:a+8].sum(0);y=low[a:a+8].sum(0)
            scores=[assess(r,q,x,y)+(.085*x.sum() if last==(r,q) else 0)for r,q in choices]
            opt=choices[int(np.argmax(scores))]
            if x.sum()<.25:opt=None
            if opt is not None and opt!=last:
                result.append([int(a),*opt])
            if opt:last=opt
    return result
def dynamics(parts,b):
    # Derive phrase dynamics from attack strength and activity, with hysteresis.
    for k,part in enumerate(parts):
        last=None
        for j in range(0,len(b)-1,4):
            a,e=b[j],b[min(j+4,len(b)-1)]
            ev=[n for n in part if a<=n['t']<e]
            if not ev:continue
            measure=np.mean([n['v'] for n in ev])+.18*min(40,len(ev))
            v=int(np.searchsorted([60,72,82,94],measure))
            if last is None or abs(v-last)>=2 or (v!=last and j-lastj>=16):
                ev[0]['dyn']=['p','mp','mf','f','ff'][v]
                last=v;lastj=j
def compile_take(i):
    g,b=clock(i)
    parts=voices(i,g)+instruments(i,g,b)
    dynamics(parts,b)
    for k,line in enumerate(parts):
        assert all(n['t']<n['end']<=z['t'] for n,z in zip(line,line[1:]+[{'t':len(g)-1}]))
        print(names[k],len(line),'attacks,',sum(len(n['p']) for n in line),'notes,',min(min(n['p']) for n in line),max(max(n['p'])for n in line))
    chords=harmony(i,g,b,parts)
    print(len(chords),collections.Counter((pitch(p),q)for t,p,q in chords),chords[:12])
    d=dict(take=i,grid=g.tolist(),bars=b.tolist(),sections=sections(i,g,b),parts=parts,chords=chords)
    write(here/f'score-{i+1}.json',d)
    return d
def data(i):return load(here/f'score-{i+1}.json')
if __name__=='__main__':
    for i in range(2):compile_take(i)
