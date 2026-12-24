"""Song Engine. Render timed performances to 1080p H.264 and retain the four-column hit regions."""
from align import *
from sea import *
from sunset import SKY_TOP,SPECTRUM_TOP,SPECTRUM_H,PLOT_END,Sunset
import subprocess as sp,time,hashlib,os,cv2
from PIL import Image,ImageDraw
import numpy as np
from functools import lru_cache
cv2.setNumThreads(3)
W,H,rate=1920,1080,30
navy='#092732';dark='#0c3541';ink='#102e34';pale='#f9f5e8';gold='#ffcd80';mint='#85e4cd'
X=48;DX=1824
def tm(t):
    sec=math.floor(t+1.e-6)
    return f'{sec//60}:{sec%60:02d}'
TRACK_END=444
# Crop the spare sky and foreground evenly to keep the sailboat and constellation at full scale.
ART_Y=TRACK_END-37
TOP=498
BOTTOM=958
def song_frames(s):return round(s['screenEnd']*rate)
def centered(d,x,y,t,face,size,color):
    f=font(face,size);l,u,r,v=d.textbbox((0,0),t,font=f)
    d.text((x-l,y-round((u+v)/2)),t,font=f,fill=color)
def sung(d,x,y,t,face,size,color):
    f=font(face,size);l=f.getbbox(t,anchor='ls')[0]
    d.text((x-l,y),t,font=f,fill=color,anchor='ls')
def design(s):
    if 'design' in s:return s['design']
    # Historical timing files predate project manifests.
    return load(engine/'Song.json')
def fit(face,size,text,width):
    while size>12 and font(face,size).getlength(text)>width:size-=1
    if font(face,size).getlength(text)>width:raise ValueError('Title does not fit: '+text)
    return size
def opening(s):
    first=s['pages'][0]['a']
    if first>=2.15:return first-2.15,1.55
    # Short lead-ins can start directly on the lyrics. Never cover a syllable.
    return 0.,max(0.,first-.6)
def shotlist(s):
    # Keep the last page on view through instrumental spaces, including the vocal decay.
    scenes=[dict(start=0,page=-1,name='Overture')]
    prev=0.
    for j,p in enumerate(s['pages']):
        start=max(prev,p['a']-.50)
        scenes.append(dict(start=round(start,4),page=j,name=p['name']))
        prev=p['b']
    default=next((t.get('outro',s['length'])for t in design(s).get('takes',[]) if t['id']==s['roman']),s['length'])
    release=round(max(prev,s.get('outro',default)),4)
    scenes.append(dict(start=release,page=-2,name='Coda'))
    s['screenEnd']=math.ceil(max(s['length']+.9,release+4.65)*rate)/rate
    for q,nxt in zip(scenes,scenes[1:]+[dict(start=s['screenEnd'])]):q['end']=nxt['start']
    return scenes
def prepare_top(i,s,background=navy,header=dark):
    im=Image.new('RGB',(W,TRACK_END),background);d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,90),fill=header)
    meta=design(s);title=meta['artist']+' - '+meta['title']
    label(d,15,51,title,fit('georgia',43,title,1605),pale,'georgia','ls')
    label(d,1755,52,'/',24,'#aec9c9','consola','ls')
    label(d,1777,52,tm(s['length']),24,'#aec9c9','consola','ls')
    for hz,a in [(10000,'10k'),(1000,'1k'),(100,'100')]:
        t=SPECTRUM_TOP+round(SPECTRUM_H*math.log(16000/hz)/math.log(16000/45))
        label(d,41,t,a,15,'#b1c9cc','consola','rm')
    for t in range(0,math.ceil(s['length'])-5,15):
        x=round(X+t*DX/s['length'])
        d.line((x,PLOT_END,x,PLOT_END+10),fill='#7eaaa9')
        if t%30==0 and t<s['length']-10:label(d,x,413,tm(t),20,'#b0ceca','consola','mm' if t else 'lm')
    label(d,1872,413,tm(s['length']),20,'#b0ceca','consola','rm')
    d.rectangle((X,435,X+DX,439),fill='#29515b')
    return im
def tokens_for(row,col):
    ws=row['words'];order=list(range(len(ws)))
    if col==3:order.sort(key=lambda j:ws[j]['order'])
    items=[]
    for j in order:
        w=ws[j]
        txt=w['cols'][col]
        if col in w.get('shared',[]) and items and items[-1][0]==txt:
            items[-1][1].append(j)
        else:items.append((txt,[j]))
    return items
def layout(nr,y):
    return (round(TOP+(BOTTOM-TOP)*y/nr),round(TOP+(BOTTOM-TOP)*(y+1)/nr))
def compose_cells(pg,s):
    # Line breaks are specific to a column. Baselines and selection bands belong to the entire row.
    nr=len(pg['rows']);families=['native','georgia','segoeui','georgia']
    cells=[]
    for y,rid in enumerate(pg['rows']):
        row=s['rows'][rid];lo,hi=layout(nr,y)
        sizes=[52,30,27,30] if nr<6 else [48,30,27,30]
        for adjust in range(14):
            slots=[[],[]];ok=True
            for col in range(4):
                face=families[col];left=X+col*456+18
                gap=[13,10,20,10][col]
                size=round(sizes[col]*(1-adjust*.032))
                preferred=size
                while True:
                    f=font(face,size);x=left;run=[[]]
                    for txt,ids in tokens_for(row,col):
                        l,a,r,b=f.getbbox(txt,anchor='ls');tw=r-l
                        if x+tw>left+419 and run[-1]:
                            run.append([]);x=left
                        run[-1].append((rid,ids,col,txt,x,tw,face,size,a,b,len(run[-1])>0))
                        x+=tw+gap
                    if len(run)==2 and size==preferred and sum(item[5]+gap for line in run for item in line)-gap < 432:
                        size-=1;continue
                    if len(run)<=2 and all(e[5]<=419 for line in run for e in line):break
                    size-=1;assert size>=16,(rid,col)
                for ix,ln in enumerate(run):slots[ix]+=ln
            spans=[(min(min(t[8] for t in ln),-17),max(max(t[9] for t in ln),5)) for ln in slots if ln]
            ht=sum(b-a+8 for a,b in spans)+2*(len(spans)-1)
            if ht<=hi-lo-3:break
        assert ht<=hi-lo-2,(row,spans)
        yp=(hi+lo-ht)//2
        for items,(asc,desc)in zip(slots,spans):
            base=yp+4-asc
            for rid,ids,col,txt,x,tw,face,size,a,b,bullet in items:
                rect=[x-5,yp,x+tw+5,base+desc+4]
                assert rect[1]<=base+a and rect[3]>=base+b
                cells.append((rid,ids,col,txt,x,base,face,size,rect,bullet))
            yp=base+desc+6
    return cells
def fixed_page(i,s,scene,footer=None):
    pg=s['pages'][scene['page']];nr=len(pg['rows'])
    pic=Image.new('RGB',(W,H),pale);d=ImageDraw.Draw(pic)
    d.rectangle((0,TRACK_END,W,TOP-1),fill='#cfe4dc')
    for c,title in enumerate([design(s)['language'],'Transliteration','Construction gloss','English']):
        xx=X+c*456
        if c:d.line((xx,TRACK_END+1,xx,BOTTOM),fill='#bdcec5',width=2)
        label(d,xx+18,478,title,24,'#154948','seguisb','ls')
    for y in range(1,nr):
        yy=layout(nr,y)[0];d.line((48,yy,1871,yy),fill='#d3ded2',width=1)
    d.rectangle((0,BOTTOM+5,W,1080),fill=dark if footer is None else footer)
    cells=compose_cells(pg,s)
    for rid,ids,col,txt,x,base,face,size,rect,bullet in cells:
        sung(d,x,base,txt,face,size,ink)
        if col==2 and bullet:d.ellipse((x-12,base-9,x-8,base-5),fill='#7d9a8c')
        for j in ids:
            boxes=s['rows'][rid]['words'][j].setdefault('boxes',[None]*4)
            boxes[col]=rect
    return pic,cells
def light(pic,cells,active,pg):
    im=pic.copy();d=ImageDraw.Draw(im)
    for k,(rid,j) in enumerate(active):
        yy,yy1=layout(len(pg['rows']),pg['rows'].index(rid))
        accent='#77dfbc' if k==0 else '#ffc97b'
        d.rounded_rectangle((31,yy+7,39,yy1-7),4,fill='#058568' if not k else '#c67922')
        for row,ids,col,txt,x,cy,face,size,rect,_ in cells:
            if row==rid and j in ids:
                # Tint behind the glyphs without changing their outline or position.
                d.rounded_rectangle(tuple(rect),radius=5,fill=accent)
                sung(d,x,cy,txt,face,size,'#062f33')
    return im
def art(i,s,scene):
    im=Image.new('RGB',(W,H));im.paste(night(i),(0,ART_Y))
    d=ImageDraw.Draw(im)
    meta=design(s);x=1095;intro=scene['page']==-1
    cap='T A K E    '+s['roman']+'      /      '+('O V E R T U R E' if intro else 'C O D A')
    label(d,x,566,cap,fit('segoeuib',21,cap,740),mint,'segoeuib')
    if intro:
        script_title=meta.get('scriptTitle','');title=meta['title'];subtitle=meta.get('subtitle','')
        centered(d,x,681,script_title,'native',fit('native',138,script_title,740),gold)
        label(d,x,802,title,fit('georgia',83,title,740),pale,'georgia')
        label(d,x,902,subtitle,fit('georgiai',34,subtitle,740),'#c3deda','georgiai')
    else:
        last=s['rows'][-1]
        for c,y,size in [(0,681,124),(1,802,74),(3,902,34)]:
            txt=' '.join(t for t,_ in tokens_for(last,c));face=['native','georgia','','georgiai'][c]
            size=fit(face,size,txt,740)
            centered(d,x,y,txt,face,size,[gold,pale,'','#c3deda'][c])
    d.line((x,960,1818,960),fill='#668984')
    artist=' '.join(meta['artist'].upper())
    label(d,x,1002,artist,fit('segoeuib',20,artist,740),mint,'segoeuib')
    return im
def events(s):
    for scene in s['scenes']:
        ids=scene['page']
        if ids<0:
            yield scene,(),scene['start'],scene['end'];continue
        pg=s['pages'][ids]
        terms={(r,j):(w['a'],w['b'])for r in pg['rows']for j,w in enumerate(s['rows'][r]['words'])}
        boundaries=sorted(set([scene['start'],scene['end']]+[a for ab in terms.values()for a in ab]))
        assert boundaries[0]>=scene['start']-.001 and boundaries[-1]<=scene['end']+.001,(scene,boundaries)
        for a,b in zip(boundaries,boundaries[1:]):
            if a>=b:continue
            active=tuple(k for k,(p,q) in terms.items()if p<=a<q)
            assert len(active)<=2,(active,scene)
            yield scene,active,a,b
def make_base(i,s,theme=None):
    top=theme.chart(i,s) if theme else prepare_top(i,s)
    card,page=(theme.art,theme.page) if theme else (art,fixed_page)
    s['scenes']=shotlist(s)
    bank=[]
    for scene in s['scenes']:
        pic,cells=(card(i,s,scene),[]) if scene['page']<0 else page(i,s,scene)
        pic.paste(top,(0,0))
        bank.append((pic,cells))
    return bank
def bases(i,s,bank):
    for scene,active,a,b in events(s):
        base,cells=bank[s['scenes'].index(scene)]
        frame=light(base,cells,active,s['pages'][scene['page']]) if active else base
        yield frame,scene,active,a,b
def write_outputs(i,s):
    (here/f'{i}.json').write_text(json.dumps(s,ensure_ascii=False,indent=1),encoding='utf8')
def energy(i,s,work=None):
    z=np.load((work or cache)/f'{i}.npz')
    def tseries(a):
        x=ndimage.gaussian_filter1d(a,3)
        return np.clip(np.power(np.maximum(x/max(1e-12,np.quantile(x,.96)),0),.38),0,1)
    from scipy import ndimage
    return np.stack([tseries(a) for a in z['band']])
def smooth(t):
    t=min(1.,max(0.,t));return t*t*(3.-2.*t)
def dissolves(s):
    # Every outgoing word stays at full opacity to its release. The next first line
    # enters from above while the previous last line and highlight can still sing.
    transitions=[]
    for ix,(u,v) in enumerate(zip(s['scenes'],s['scenes'][1:])):
        if ix==0 or v['page']<0:
            start,span=opening(s) if ix==0 else (v['start'],1.55)
            end=start+span
            transitions.append((start,end,ix,[]))
            continue
        a,b=s['pages'][u['page']],s['pages'][v['page']]
        spans=[];ends=[];begin=b['a']-1.85
        u['depart']=[];v['arrive']=[]
        for j,rid in enumerate(a['rows']):
            y,z=layout(len(a['rows']),j)
            t=max(s['rows'][rid]['b']+.035,begin+.96*j/max(1,len(a['rows'])-1))
            spans.append((y,z,t,t+.51,False));ends.append((y,z,t+.51))
            u['depart'].append(round(t+.255,3))
        for j,rid in enumerate(b['rows']):
            y,z=layout(len(b['rows']),j)
            t=max(h for y1,z1,h in ends if min(z,z1)>max(y,y1))-.07
            assert t+.57<=s['rows'][rid]['a']-.20,(ix,j,t,s['rows'][rid]['a'])
            spans.append((y,z,t,t+.57,True));v['arrive'].append(round(t+.285,3))
        transitions.append((begin,max(h for _,_,_,h,_ in spans),ix,spans))
    assert all(a[1]<b[0] for a,b in zip(transitions,transitions[1:]))
    return transitions
class Film:
    def __init__(self,i,s,work=None,theme=None):
        self.s=s;self.i=i
        self.theme=theme
        self.bank=make_base(i,s,theme);self.levels=energy(i,s,work)
        self.transitions=dissolves(s)
        self.images=[np.asarray(b) for b,_ in self.bank]
        self.paper=self.images[1].copy()
        self.paper[TOP:BOTTOM]=[249,245,232]
        for c in range(1,4):self.paper[TOP:BOTTOM,X+c*456:X+c*456+2]=[189,206,197]
        self.sky=(theme.tracker if theme else Sunset)(i,s,work)
        self.cacheKey=None;self.rgb=np.empty((H,W,3),np.uint8)
        self.timeline=np.array([sc['start']for sc in s['scenes']])
        self.cues=list(events(s));self.edges=np.array([q[3] for q in self.cues])
        self.clock=None
        verify(i,s)
    def compose(self,t):
        s=self.s;rgb=self.rgb
        j=min(len(self.cues)-1,self.edges.searchsorted(t+1.e-6,side='right'))
        scene,active,_,_=self.cues[j];ix=self.timeline.searchsorted(t+.000001,side='right')-1
        if self.cacheKey!=j:
            pic,cells=self.bank[ix]
            self.current=np.asarray(light(pic,cells,active,s['pages'][scene['page']])) if active else self.images[ix]
            self.cacheKey=j
        # The opening dissolve ends before the scene index changes. Keep the
        # first sheet visible through that gap, even for a zero-length fade.
        held=ix==0 and t>=self.transitions[0][1]
        np.copyto(rgb,self.images[1] if held else self.current)
        for first,last,old,spans in self.transitions:
            if not first<=t<last:continue
            u=self.current if old==ix else self.images[old]
            v=self.current if old+1==ix else self.images[old+1]
            if not spans:
                alpha=smooth((t-first)/(last-first))
                cv2.addWeighted(u[TRACK_END:],1-alpha,v[TRACK_END:],alpha,0,dst=rgb[TRACK_END:])
            else:
                for y,z,start,end,incoming in spans:
                    alpha=smooth((t-start)/(end-start))
                    if not incoming:
                        cv2.addWeighted(u[y:z],1-alpha,self.paper[y:z],alpha,0,dst=rgb[y:z])
                    elif alpha>0:
                        cv2.addWeighted(rgb[y:z],1-alpha,v[y:z],alpha,0,dst=rgb[y:z])
            break
        lt=min(t,s['length']);bins=self.levels[:,min(self.levels.shape[1]-1,round(lt*100))]
        rgb[SKY_TOP:PLOT_END,16:1904]=self.sky.frame(t,float(bins.mean()))
        # Clock, gold navigation notch and a small band meter. No line through either plot.
        cx=X+round(lt/s['length']*(DX-1))
        if self.clock!=tm(lt):
            patch=self.bank[0][0].crop((1640,20,1750,66));self.clock=tm(lt)
            label(ImageDraw.Draw(patch),101,32,self.clock,24,pale,'consola','rs')
            self.timepiece=np.asarray(patch)
        rgb[20:66,1640:1750]=self.timepiece
        cv2.fillConvexPoly(rgb,np.array([[cx-10,PLOT_END-15],[cx+10,PLOT_END-15],[cx,PLOT_END+2]],'i'),(68,48,36),cv2.LINE_AA)
        cv2.fillConvexPoly(rgb,np.array([[cx-8,PLOT_END-14],[cx+8,PLOT_END-14],[cx,PLOT_END]],'i'),(255,243,178),cv2.LINE_AA)
        rgb[435:440,X:cx+1]=(241,190,116)
        # Other movements supply their own card overlay and meter.
        if self.theme is None and scene['page']<0:
            first,span=opening(s)
            a=1.-smooth((t-first)/max(span,.001)) if ix==0 else smooth((t-scene['start'])/1.55)
            if a>0:
                fly_gulls(rgb,ART_Y,t-scene['start'],a,self.i,ix!=0)
            if a>.05:
                for k,(x,y) in enumerate([(452,ART_Y+80),(701,ART_Y+157)]):
                    rr=int(a*(17+15*bins[k*2]))
                    pts=[(round(x+math.cos(j*math.pi/4)*rr*(1 if j%2==0 else .24)),round(y+math.sin(j*math.pi/4)*rr*(1 if j%2==0 else .24)))for j in range(8)]
                    cv2.fillPoly(rgb,[np.array(pts,'i')],(255,253,231),cv2.LINE_AA)
                for j in range(30):
                    x=round(465+j*13+9*math.sin(1.1*t+j));y=round(ART_Y+524+4*math.sin(1.4*t+j*.21)+(j%5)*9)
                    cv2.line(rgb,(x,y),(x+int(a*(6+bins[j%5]*10)),y),(253,228,165),1,cv2.LINE_AA)
        elif self.theme is None:
            for a in range(-15,16):
                h=round(2+17*bins[abs(a)%5]*(1-abs(a)/20));x=960+a*12
                cv2.line(rgb,(x,1018-h),(x,1018+h),(255,205,128) if not a else (133,228,205),6,cv2.LINE_AA)
        if t>s['screenEnd']-.90:
            cv2.convertScaleAbs(rgb,dst=rgb,alpha=smooth((s['screenEnd']-t)/.90))
        return rgb
    def close(self):self.sky.close()
def verify(i,s):
    seen=set()
    for sc,active,a,b in events(s):
        if math.ceil(a*rate-1e-5)<math.ceil(b*rate-1e-5):seen.update(active)
    for k,row in enumerate(s['rows']):
        for j,w in enumerate(row['words']):
            assert len(w['boxes'])==4 and all(w['boxes']) and (k,j) in seen
            for col,(x,y,right,bottom) in enumerate(w['boxes']):
                assert X+col*456<x<right<X+(col+1)*456 and TOP<=y<bottom<=BOTTOM,(w,col)
    print('Verified',len(seen),'timed tokens in four columns.',flush=True)
def render(i,mode):
    t0=time.time();s=compile_song(i)
    film=Film(i,s)
    write_outputs(i,s)
    if mode=='proof':
        times=[[0,5,10.3,15.5,31,52.21,63.42,82.6,83.95,94.45,103.1,129,136,178.28,208.85,211.98,262.1,280,288,310.43,332.44,335],[4,20.5,45.4,62.45,111.01,181.53,214.03,219.5,233.85,251.99,270.5,274]][i]
        for t in times:
            Image.fromarray(film.compose(t)).save(cache/f'dusk-{i}-{t}.png')
        film.close()
        return
    orig=media/f'{i}mix.mp3'
    assert hashlib.sha256(orig.read_bytes()).hexdigest()==s['audioHash']
    encode(film,orig,cache/f'dusk-{i}.mp4',cache,mode)
def encode(film,orig,fn,work,mode='release'):
    t0=time.time();s=film.s;i=film.i
    # Render video to the cache first, then combine it with the full-resolution original.
    tmp=work/f'se-{i}-movie.mp4'
    count=0
    opts=['-c:v','h264_nvenc','-preset','p5','-tune','hq','-rc','vbr','-cq','15','-b:v','0','-g','45','-bf','2','-profile:v','high']
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s','1920x1080','-r',str(rate),'-i','pipe:0',*opts,'-color_range','tv','-colorspace','smpte170m','-color_trc','bt709','-color_primaries','bt709',str(tmp)]
    proc=sp.Popen(cmd,stdin=sp.PIPE,bufsize=4*1024*1024)
    nf=song_frames(s)
    buf=np.empty((H*3//2,W),'uint8')
    try:
        with proc,proc.stdin:
            for j in range(450 if mode=='bench' else nf):
                rgb=film.compose(j/rate)
                cv2.cvtColor(rgb,cv2.COLOR_RGB2YUV_I420,dst=buf)
                proc.stdin.write(buf.data)
                count=j+1
                if count%1500==0:print(f'{i} {count}/{nf} · {count/(time.time()-t0):.1f} fps',flush=True)
    finally:
        film.close()
    if proc.returncode:raise RuntimeError('Video encoder failed')
    print('Encoded',i,count,'frames in',round(time.time()-t0,1),'s',flush=True)
    if mode=='bench':return
    assert count==nf
    sp.run(['ffmpeg','-v','error','-y','-i',str(tmp),'-i',str(orig),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-metadata','title='+s['title'],'-metadata','artist='+design(s)['artist'],'-metadata','album=Song Engine','-c:v','copy','-c:a','aac','-b:a','320k','-ar','48000','-movflags','+faststart',str(fn)],check=True)
    print('Completed',fn,fn.stat().st_size,flush=True)
if __name__=='__main__':
    for i in ([0,1] if sys.argv[1]=='both' else [int(sys.argv[1])]):
        render(i,sys.argv[2])
