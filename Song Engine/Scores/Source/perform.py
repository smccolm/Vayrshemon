"""Write the notated MIDI and a second take with unquantized instrumental attacks and vocal inflection."""
from ensemble import *
import mido
from mido import Message as M,MetaMessage as H
PPQ=960
U=PPQ//4
def seq(mid,events,end):
    t=mido.MidiTrack();mid.tracks.append(t)
    prev=0
    for tick,priority,msg in sorted(events,key=lambda x:x[:2]):
        assert prev<=tick<=end
        t.append(msg.copy(time=tick-prev))
        prev=tick
    t.append(H('end_of_track',time=end-prev))
def control(mid,d):
    g=d['grid'];i=d['take'];b=d['bars']
    ev=[(0,0,H('track_name',name=name(i))),(0,1,H('key_signature',key=['C','Bb'][i]))]
    for k,t in enumerate(b[:-1]):
        if k==0 or (k==1 and not i):
            ev.append((t*U,2,H('time_signature',numerator=(b[k+1]-t)//4,denominator=4)))
        if str(k) in d['sections']:ev.append((t*U,3,H('marker',text=d['sections'][str(k)])))
    for a,p,q in d['chords']:
        label=pitch(60+p)[:-1]+{'minor':'m','major':'','power':'5'}[q]
        ev.append((a*U,5,H('text',text=label)))
    for t in range(0,len(g)-1,4):
        us=round(g[t+4]*1e6)-round(g[t]*1e6)
        ev.append((t*U,4,H('set_tempo',tempo=us)))
    seq(mid,ev,b[-1]*U)
def pre(k,ch,name,prog,vol,pan,bend=False):
    e=[(0,0,H('track_name',name=name)),(0,1,M('program_change',channel=ch,program=prog))]
    for ctl,v in [(7,vol),(10,pan),(91,23)]+([(101,0),(100,0),(6,2),(38,0),(101,127),(100,127)] if bend else []):
        e.append((0,2,M('control_change',channel=ch,control=ctl,value=v)))
    return e
def note(ev,ch,a,e,p,v):
    assert e>a>=0 and 0<v<=127
    ev.append((a,7,M('note_on',channel=ch,note=p,velocity=v)))
    ev.append((e,4,M('note_off',channel=ch,note=p,velocity=0)))
def score(i):
    d=data(i);mid=mido.MidiFile(type=1,ticks_per_beat=PPQ,charset='utf8')
    control(mid,d)
    for k,part in enumerate(d['parts']):
        ch=channels[k];ev=pre(k,ch,names[k],programs[k],volumes[k],pans[k])
        for n in part:
            a=n['t']*U;e=n['end']*U
            for p in n['p']:note(ev,ch,a,e,p,n['v'])
            if 'word' in n:ev.append((a,3,H('lyrics',text=n['word']+' ')))
        seq(mid,ev,d['bars'][-1]*U)
    mid.save(out/(name(i)+'.mid'))
def performance(i):
    d=data(i);g=np.array(d['grid']);end=(len(g)-1)*U
    mid=mido.MidiFile(type=1,ticks_per_beat=PPQ,charset='utf8')
    control(mid,d)
    axis=np.arange(len(g))*U
    def tick(t):return int(round(np.interp(t,g,axis)))
    rawvo=[n for z in track(i,'v') if z['name']=='voice' for n in z['notes']]
    f=np.load(wav/f'{i}-voice.npz')['f0']
    ft=np.arange(len(f))*220/11025
    for k,line in enumerate(d['parts'][:2]):
        ev=pre(k,k,names[k],programs[k],volumes[k],pans[k],k==0)
        times=[]
        for j,n in enumerate(line):
            a,off=g[n['t']],g[n['end']]
            hits=[t for t,b,p,v in rawvo if p in n['p'] and abs(t-a)<.083 and v>40]
            s=min(hits,key=lambda t:abs(t-a)) if hits else n.get('actual',a)
            times.append(np.clip(s,a-.040,a+.040))
        for j,n in enumerate(line):
            a=times[j];b=g[n['end']]
            if j<len(line)-1 and n['end']==line[j+1]['t']:b=times[j+1]
            st=tick(a);off=tick(b)
            for p in n['p']:note(ev,k,st,off,p,n['v'])
            if 'word' in n:ev.append((tick(n['actual']),3,H('lyrics',text=n['word']+' ')))
            if k==0 and off-st>230:
                mask=(ft>=a)&(ft<b)&(f[:,1]>.104)&(f[:,2]>.009)
                ids=np.flatnonzero(mask)
                if not len(ids):continue
                delta=(f[ids,0]-n['p'][0]+6)%12-6
                # Follow only nearby well-supported ridges. A harmony is not a bend.
                delta[abs(delta)>.76]=0
                delta=ndimage.gaussian_filter1d(delta,.84)
                last=0
                for idx,diff in zip(ids,delta):
                    val=round(float(diff)*4096)
                    t=tick(ft[idx])
                    if abs(last-val)>85 and t<off:
                        ev.append((t,6,M('pitchwheel',channel=0,pitch=val)))
                        last=val
                if last:ev.append((off,5,M('pitchwheel',channel=0,pitch=0)))
        seq(mid,ev,end)
    for k,tr in enumerate(track(i,'b')):
        tag=tr['name']
        instr,prog,vol,pan={'acoustic guitar':('Plucked strings',25,77,39),'synth lead':('Descant',73,62,81),
            'electric bass':('Bass',33,72,64),'electric piano':('Keys',4,64,52),'electric guitar':('Upper strings',26,69,76),
            'Drums':('Percussion',0,74,64)}[tag]
        ch=9 if tr['perc'] else k+2
        ev=pre(k,ch,instr,prog,vol,pan)
        bypitch=collections.defaultdict(list)
        for a,b,p,v in sorted(tr['notes']):
            x,y=tick(a),tick(b)
            if v<36 or x>=y:continue
            ns=bypitch[int(p)]
            if ns and x-ns[-1][0]<50:
                ns[-1][1]=max(ns[-1][1],y)
                ns[-1][2]=max(ns[-1][2],int(v))
            else:ns.append([x,y,int(v)])
        for p,notes in bypitch.items():
            for (x,y,v),(nxt,*_) in zip(notes,notes[1:]+[[end]]):
                note(ev,ch,x,min(nxt,y),p,v)
        seq(mid,ev,end)
    mid.save(out/(name(i)+' - Performance.mid'))
if __name__=='__main__':
    for i in range(2):
        score(i);performance(i)
