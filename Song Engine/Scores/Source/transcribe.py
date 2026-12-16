"""Meter, attack grid, transcription and orchestration of the two recorded performances."""
from common import *
from scipy.special import softmax
from scipy.interpolate import PchipInterpolator
def track(i,k):return load(cache/f'n{i}{k}.json')
def clock(i):
    # Pulse from spectral flux, integrated around the first accented low hit.
    length=meta[i]['length']
    tt=np.arange(0,length,.01)
    t,b=np.array(meta[i]['time_and_BPM']).T
    base=np.cumsum(np.interp(tt,t,b)/6000)
    base-=base[[8298,7150][i]]
    lead,tail=[(186,568),(160,460)][i]
    pos=np.arange(-lead,tail+1)
    # Phase from instrumental attacks. Unwrap from a quarter-note kick reference.
    off=[-.135,-.195][i]
    ons=np.array([n[0] for tr in track(i,'b') for n in tr['notes'] if n[3]>=48])
    at=np.interp(ons,tt,base)
    shifts=[]
    for q in pos:
        part=at[abs(at-q)<6]
        z=np.exp(8j*np.pi*(part-off)).mean() if len(part)>9 else 0
        shifts.append(off+np.angle(z)/(8*np.pi)*min(abs(z)*1.7,1))
    times=np.interp(pos+ndimage.gaussian_filter1d(shifts,3),base,tt)
    times[0]=0
    if i==0:
        # The last live pluck, final low chord and resonating chord release.
        times[-17:]=PchipInterpolator([552,556,560,564,568],[324.95,327.24,329.32,331.07,length])(pos[-17:])
        times[1:3]=[.43,.87]
        measures=[8]+[16]*188
    else:
        times[:5]=np.linspace(0,1.935,5)
        times[-5:]=np.linspace(271.58,length,5)
        measures=[16]*155
    assert sum(measures)==(len(times)-1)*4 and np.min(np.diff(times))>.33
    return np.interp(np.arange(sum(measures)+1)*.25,np.arange(len(times)),times),np.r_[0,np.cumsum(measures)]
def raw_events(i,layer,grid):
    for z in track(i,layer):
        for a,b,p,v in z['notes']:
            u,k=np.interp([a,b],grid,np.arange(len(grid)))
            j=int(round(u))
            if j>=len(grid)-1:continue
            e=min(len(grid)-1,max(j+1,round(k)))
            yield j,e,int(p),int(v),z['name'],a,b
def matrix(notes,N):
    hit=np.zeros((N,128),dtype='f');val=hit.copy()
    for a,b,p,v,*_ in notes:
        val[a:b,p]=np.maximum(v,val[a:b,p]);hit[a,p]=max(hit[a,p],v)
    return val,hit
def event(a,b,p,v,**kw):
    return dict(t=int(a),end=int(b),p=list(map(int,p)) if isinstance(p,(list,tuple)) else [int(p)],v=int(np.clip(v,25,118)),**kw)
def evidence(i,k,grid):
    z=np.load(cache/f'bp{i}{k}.npz')
    # Average over the inner 80 percent of each 16th, preserving the separate onset output.
    idx=np.clip(np.searchsorted(z['t'],grid),0,len(z['t'])-1)
    def mapdata(arr,on):
        u=np.zeros((len(grid)-1,128),'f')
        for j,(a,b) in enumerate(zip(idx,idx[1:])):
            u[j,21:109]=arr[max(a-2,0):b].max(0) if on else arr[a:b].mean(0)
        return u
    return mapdata(z['note'],False),mapdata(z['onset'],True)
def note_path(probs,lo,hi):
    # Viterbi path for the principal line. Allow leaps at attacks, resist octave toggles.
    vals=probs[:,lo:hi];idx=np.arange(lo,hi)
    d=abs(idx[:,None]-idx)
    trans=.051*np.minimum(d,12)+.36*(d>6)+.19*(d>9)+.115*(d>0)
    a=vals[0];edges=[]
    for v in vals[1:]:
        score=a[:,None]-trans
        edges.append(score.argmax(0))
        a=score.max(0)+v
    z=[a.argmax()]
    for link in reversed(edges):z.append(link[z[-1]])
    return np.array(z[::-1])+lo
def words(s,grid):
    # Two distinct words can coexist in the audible duet. Assign the short crossing to the other staff.
    lanes=[[],[]];last=[0,0];prev=0
    beat=np.arange(len(grid))
    for rid,r in enumerate(s['rows']):
        a,b=np.interp([r['a'],r['b']],grid,beat)
        lane=0
        if last[0]-a>2.05 and last[1]<=a+.55:
            lane=1
            if b>last[0]+5 and lanes[0] and lanes[0][-1]['kind']=='sound':
                # Keep the principal sung line on the upper staff when it follows an overlapping vocalise.
                before=[x for x in lanes[0] if x['row']==rid-1]
                if before and before[0]['t']>last[1]:
                    lanes[0]=lanes[0][:-len(before)];lanes[1]+=before;last[1]=before[-1]['end'];lane=0
        for w in r['words']:
            x,y=np.interp([w['a'],w['b']],grid,beat)
            j=max(round(x),lanes[lane][-1]['t']+1 if lanes[lane] else 0)
            end=max(j+1,round(y))
            if lanes[lane]:lanes[lane][-1]['end']=min(lanes[lane][-1]['end'],j)
            lanes[lane].append(dict(t=j,end=end,row=rid,word=w['cols'][1],kind=w['kind'],actual=w['a']))
        last[lane]=lanes[lane][-1]['end']
    return lanes
syllables='''Pa-li-la Pa-li-na Pa-lya Pa-la-li-la Pa-ni-la Pe-le-na fā-we mē-la Me-la Bū-o-rin Bū-o-rim Bū-o-ri-nun Et-ni I-jel Ki-no Ki-nos Kã-nib Lym’jong-lō-nil Lym’mar-jong Lym’mar Mer-jong Mer-jon-gun Na-bū-or’i Na-bū-o Na-tha-vim Nek-sus Rô’tem-bā Rô’trem-bār Thi-ril Thā-tus Thā-tu-sol Trem-bār-jel Za’jel Za’trem-bār-jel che-tib dri-gôl’i e-len e-ni-fe-le-now-ya hü-ŧhow-ya je-lun je-moi-e jong-ha-ren jong-lō-nil jzha-he ki-nem lym’yül-ye-mar na-bū-o-run oi-lum’en oj-zhow-ya o-mi ouv-lem-vã-he pô-ow-ya rô’mar-grel rô’me-la’i rô’o-mi se-zi-fã-jzhe tar-jzhė-row-ya tar-now-ya tar-zhe-ow-ya thi-rav thi-rav’i vel-jzhė-row-ya vesh-zar ves-na-pô-sō-lum yem-sē za’o-mi za’trem-bār za’vi-min-me-ran zü-re-lun āng-gif ū-lē-o-nun'''.split()
syl={a.replace('-','').lower():a.split('-') for a in syllables}
def underlay(notes,text):
    text=text.replace('...','…')
    key=text.rstrip('.,…')
    segs=syl.get(key.lower(),[key])
    boundaries=np.cumsum([len(x)for x in segs])
    segments=[key[:boundaries[0]]]+[key[a:b]for a,b in zip(boundaries,boundaries[1:])]
    segments[-1]+=text[len(key):]
    while len(segments)>len(notes):
        # Keep the lexical unit intact for quick, compressed turns.
        j=min(range(len(segments)-1),key=lambda k:len(segments[k])+len(segments[k+1]))
        segments[j:j+2]=[''.join(segments[j:j+2])]
    n=len(segments);k=len(notes)
    positions=[0]
    for m in range(1,n):
        target=notes[0]['t']+(notes[-1]['end']-notes[0]['t'])*m/n
        lo=positions[-1]+1;hi=k-n+m
        positions.append(min(range(lo,hi+1),key=lambda j:abs(notes[j]['t']-target)*.50+.50*abs(j-m)))
    for j,(q,seg) in enumerate(zip(positions,segments)):
        notes[q]['lyric']=seg
        notes[q]['syl']='single' if n==1 else 'begin' if j==0 else 'end' if j==n-1 else 'middle'
    notes[0]['word']=text
def voices(i,grid):
    N=len(grid)-1
    vnotes=[e for e in raw_events(i,'v',grid) if e[4]!='Drums' and e[3]>=25]
    val,hit=matrix(vnotes,N)
    mix,mhit=matrix([e for e in raw_events(i,'mix',grid) if e[4]=='voice'],N)
    bp,on=evidence(i,'v',grid)
    z=np.load(wav/f'{i}-voice.npz')
    f0=z['f0']
    kernel=np.arange(128)
    freq=np.zeros_like(val)
    for j,(a,b) in enumerate(zip(grid,grid[1:])):
        p=f0[round(a*11025/220):round(b*11025/220)]
        if len(p):
            freq[j]=np.average(np.exp(-.7*((p[:,0,None]-kernel)/.64)**2),axis=0,weights=p[:,2]+1.e-5)
    # Agreement with the full mix and F0 tracker reinforces the two independent estimators.
    pscore=.84*val/105+.32*mix/105+bp*.90+freq*.64
    pscore+=np.clip((kernel-62)*.017,-.08,.20)
    pscore[:,78:]-=.09
    # Checked ridges in the full mix, including the unvoiced-looking onset in II.
    fixes=([(11.58,12.58,71),(188.22,191.58,71),(261.59,264.40,74)] if not i else [(12.67,14.29,70),(228.94,231.36,75)])
    for a,b,p in fixes:pscore[(grid[:-1]>=a)&(grid[:-1]<b),p]+=2
    # Choir passages often double an octave. Prefer the upper line when both sounds occur.
    for n in range(53,63):
        pscore[:,n+12]+=np.maximum(0,pscore[:,n]-.42)*.33
    pscore[:,53:61]-=.22
    scales=[(0,2,4,5,7,9,11),(0,2,3,5,7,9,10)]
    for n in range(53,83):
        if n%12 not in scales[i]:pscore[:,n]-=.38
    melody=note_path(pscore,56,82)
    for k in range(1,N-1):
        if melody[k]>=63:continue
        if min(abs(melody[k]+12-melody[max(0,k-4):k+5]))==0 and pscore[k,melody[k]+12]>.40:
            melody[k]+=12
    if i==1:
        melody[(grid[:-1]>12.48)&(grid[:-1]<14.31)]=70
    else:
        melody[(grid[:-1]>329.40)&(grid[:-1]<332.25)]=71
    lanes=words(lyrics[i],grid)
    # Attach lyric boundaries to neighboring detected attacks when the initial
    # consonant precedes the musical onset. Keep every syllable in order.
    for line in lanes:
        for j,w in enumerate(line):
            a=w['t'];idx=np.arange(max(0,a-1),min(N,a+2))
            u=hit[idx].max(1)/110+on[idx].max(1)*.35-.29*abs(idx-a)
            dest=int(idx[u.argmax()])
            if dest==a or dest>=w['end'] or (j and dest<=line[j-1]['t']) or (j+1<len(line) and dest>=line[j+1]['t']):continue
            needed=lambda w:len(syl.get(w['word'].rstrip('.,…').lower(),[0]))
            if w['end']-dest<needed(w):continue
            if j and abs(line[j-1]['end']-a)<=1:
                if dest-line[j-1]['t']<needed(line[j-1]):continue
                line[j-1]['end']=dest
            w['t']=dest
    parts=[[],[]]
    used=np.zeros_like(val);locked=np.zeros(N,bool)
    for level,wordlist in enumerate(lanes):
        if level:melody=note_path(pscore-used*1.8,53,80)
        for ix,w in enumerate(wordlist):
            a=w['t'];b=w['end'];text=w['word']
            # Small consonant gaps resolve onto the next vowel. Leave space for larger breaths.
            if ix+1<len(wordlist) and wordlist[ix+1]['t']==b+1 and val[b].max()>58:b+=1
            if b-a>=4:
                while b-a>max(2,len(syl.get(text.rstrip('.,…').lower(),[0]))) and max(val[b-1].max(),bp[b-1].max()*100)<23 and grid[b]-w['actual']>.3:b-=1
            path=melody[a:b].copy()
            for q,idx in enumerate(range(a,b)):
                if val[idx].max()<34 and bp[idx].max()<.26:
                    path[q]=path[q-1] if q else path[min(q+1,len(path)-1)]
            # Do not turn weak inhalations and note tails into small grace notes.
            if len(path)>1:
                for q in [0,len(path)-1]:
                    p=path[q];j=a+q
                    if val[j,p]<50 and bp[j,p]<.36:path[q]=path[1 if q==0 else -2]
            if len(path)>=4 and path[-2]!=path[-1] and (b==N or path[-1]==melody[b]):path[-1]=path[-2]
            if len(path)>=4 and path[0]!=path[1] and (val[a,path[0]]<54 or abs(path[0]-path[1])>=9):path[0]=path[1]
            key=text.rstrip('.,…').lower();syll=len(syl.get(key,[0]))
            strikes=[a]
            for t in range(a+1,b):
                q=t-a;p=path[q]
                if path[q]!=path[q-1]:strikes.append(t)
                elif hit[t,p]>=62 and (t-strikes[-1]>=2 or syll>=3) and (syll>1 or on[t,p]>.47):
                    strikes.append(t)
            # Repeated attacked syllables at one pitch may be a single detected note.
            target=min(syll,b-a)
            while len(strikes)<target:
                span=max(zip(strikes,strikes[1:]+[b]),key=lambda pair:pair[1]-pair[0])
                if span[1]-span[0]<2:break
                mid=(span[1]+span[0])*.5
                k=max(range(span[0]+1,span[1]),key=lambda q:float(on[q].max())+.12*(q%2==0)-.14*abs(q-mid))
                strikes.append(k);strikes.sort()
            notes=[]
            for st,end in zip(strikes,strikes[1:]+[b]):
                p=path[st-a];used[st:end,p]=1
                vel=max(56,val[st:end,p].max(),mix[st:end,p].max())
                notes.append(event(st,end,p,vel*.79+11))
            underlay(notes,text)
            notes[0]['actual']=w['actual']
            parts[level].extend(notes)
            if level:locked[a:b]=True
    # Reduce double-tracked choir to at most three other sounding notes.
    for j in range(0,N,2):
        if locked[j:j+2].any() or not np.any(used[j:j+2]):continue
        strength=np.mean(val[j:j+2]*.85+mix[j:j+2]*.36+bp[j:j+2]*39,axis=0)
        strength[used[j:j+2].max(0)>0]=0
        active=np.where(used[j:j+2].max(0)>0)[0]
        tones=[]
        for p in strength.argsort()[::-1]:
            if strength[p]<64:break
            if not 47<=p<=76 or p>max(active)+10:continue
            if np.max(val[j:j+2,p])<43:continue
            if any(abs(p-q)<=1 for q in tones+list(active)):continue
            if any(abs(p-q)==12 for q in tones) and strength[p]<87:continue
            tones.append(p)
            if len(tones)==3:break
        if tones:
            tones.sort()
            if len(tones)==1 and abs(tones[0]-max(active))==12 and strength[tones[0]]<82:continue
            parts[1].append(event(j,j+2,tones,np.mean(strength[tones])*.54+9))
    parts[1].sort(key=lambda z:z['t'])
    parts[1]=combine(parts[1],16,lambda n: max(hit[n['t'],n['p']])<61)
    return parts
def combine(part,hold,retrigger=None):
    dst=[]
    for n in part:
        if dst and dst[-1]['p']==n['p'] and dst[-1]['end']==n['t'] and n['end']-dst[-1]['t']<=hold and not n.get('word') and not n.get('lyric') and (retrigger is None or retrigger(n)):
            dst[-1]['end']=n['end']
        else:dst.append(n)
    return dst
