from measurements import *
from PIL import Image
import unicodedata,itertools,re,difflib
def tsvin(name):
    with (home/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter='\t'))
def pictures():
    wave={}
    for k in ('mix','v','b'):
        x=sig(k)
        wave[k]=np.round(np.max(np.abs(x.reshape(-1,882,2)),axis=(1,2))*1024).astype(int).tolist()
        y=x.mean(1)
        freq=np.geomspace(45,16000,420)
        mats=[]
        # Three FFT lengths let the low register resolve and keep speech transients sharp.
        for n,left,right in [(8192,0,340),(4096,340,1800),(1024,1800,20000)]:
            fs=freq[(freq>=left)&(freq<right)]
            edges=np.geomspace(45,16000,420)
            r=np.sqrt(freq[1]/freq[0])
            grid=fft.rfftfreq(n,1/44100)
            lo=np.minimum(np.searchsorted(grid,fs/r),np.rint(fs*n/44100).astype(int))
            hi=np.maximum(np.searchsorted(grid,fs*r),lo+1)
            f=sliding_window_view(np.pad(y,n//2),n)[::882]
            win=signal.windows.hann(n,sym=False).astype('f')
            out=[]
            for part in np.array_split(f,90):
                amp=np.abs(fft.rfft(part*win,n,axis=1))*4/n
                out.append(np.stack([amp[:,a:b].max(1) for a,b in zip(lo,hi)],axis=1))
            mats.append(np.concatenate(out))
        m=np.concatenate(mats,axis=1)[:,::-1].T
        q=np.clip((20*np.log10(m+1e-12)+88)/79,0,1)
        pal=np.array([[6,18,31],[11,27,46],[19,52,78],[30,99,118],[51,163,164],[147,211,186],[249,211,126],[255,246,198]])
        pix=np.stack([np.interp(q,np.linspace(0,1,len(c)),c) for c in pal.T],axis=-1)
        Image.fromarray(pix.astype('uint8')).save(home/f'{k}-spectrum.jpg',quality=91,subsampling=0)
    (cache/'wave.json').write_text(json.dumps(wave))
def evidence():
    out=[]
    for k in ['mix','v']:
        q=np.load(cache/f'ctc-{k}.npz'); d=q['logits'].argmax(1)
        for a,b in [(31,48),(63,80),(79.5,96.2),(124,144),(258,269)]:
            ref=''.join(w['text'] for r in rows for w in r['words'] if a<=w['a']<b)
            ref=re.sub('[^A-Z]','',unicodedata.normalize('NFD',ref.upper()))
            guess=''.join(q['labels'][c] for c,_ in itertools.groupby(d[int(a*50):int(b*50)]) if c>1)
            out.append(dict(layer=k,a=a,b=b,reading=ref,greedyLetters=guess,ratio=round(difflib.SequenceMatcher(None,ref,guess,autojunk=False).ratio(),3)))
    tsv('Alignment test.tsv',out)
    rv=[]
    for k in ['mix','v','b']:
        raw=dict(np.load(cache/('sig-'+k+'.npz')))
        flux=raw['flux']
        for label,fn in [('low',flux[:2].sum(0)),('middle',flux[2:5].sum(0)),('high',flux[5:].sum(0))]:
            j=signal.find_peaks(fn,distance=16,prominence={'high':8,'middle':5,'low':1.2}[label])[0]
            for ix in j:
                rv.append(dict(layer=k,band=label,at=round(ix/200,3),position=metric(ix/200),flux=round(float(fn[ix]),3)))
    tsv('Attacks.tsv',rv)
    # Check clock alignment after mp3 encoding, and reconstruction in the original domain.
    m=sig('mix');summ={}
    for k,label in [('v','Voices'),('b','Backing')]:
        q=measure.pcm(home/(label+'.mp3'),44100)
        ref=load(k)
        assert len(q)==len(m)
        pt=[12.3,54,126,165,213,246,263]
        offsets=[]
        for t in pt:
            a=cut(q,t,t+1.7).mean(1);b=cut(ref,t,t+1.7).mean(1)
            offsets.append(int(signal.correlate(a,b).argmax()-len(b)+1))
        summ[k]={'samples':len(q),'codecOffsetsSamples':offsets}
    summ['floatResidualMax']=float(np.max(abs(m-load('b')-load('v'))))
    summ['anchorSeconds']=pt
    write('Checks.json',summ);print(summ)
    assert all(max(abs(i) for i in summ[k]['codecOffsetsSamples'])<=3 for k in ['v','b'])
def page():
    import markdown
    report=(home/'Listening report.md').read_text(encoding='utf-8')
    report=markdown.markdown(report,extensions=['tables','sane_lists'])
    def pair(m):
        return m[0]+'<audio controls preload="none" src="'+m[1]+'"></audio>'
    report=re.sub(r'<a href="([^"/]+\.mp3)">[^<]*</a>',pair,report)
    css="""body{margin:auto;max-width:900px;padding:3rem 5vw 7rem;color:#142d3c;background:#faf8f2;font:17px/1.65 system-ui,sans-serif}h1,h2,h3{font:normal 2.2rem/1.25 Georgia,serif;margin:1.6em 0 .5em}h1{font-size:clamp(3rem,8vw,5.6rem);letter-spacing:-.05em;margin:0}h2{border-top:2px solid #83ada2;padding-top:1em}h3{font-size:1.5rem;color:#096865}a{color:#00615f}td,th{padding:10px;border-bottom:1px solid #ced8d6;vertical-align:top;text-align:left}th{background:#113849;color:white}td:first-child{min-width:145px}table{width:100%;border-collapse:collapse;font-size:.91em}audio{display:block;max-width:250px;height:35px;margin-top:8px}li{margin:12px 0}code{overflow-wrap:anywhere}p:first-of-type{color:#496962}@media(max-width:600px){table{display:block;overflow:auto}audio{max-width:156px}body{font-size:16px}}@media print{audio{display:none}body{font-size:11pt;background:white}h2,h3{break-after:avoid}tr{break-inside:avoid}}"""
    (home/'Listening report.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Wake the Day · A close hearing</title><style>'+css+'</style><body>'+report+'<p><a href="Vibrato comparison.tsv">Vibrato comparison data</a> · <a href="Open Wake the Day.html">Return to the listening desk</a></p></body></html>',encoding='utf8')
    traces=tsvin('Partial tracks.tsv')
    data=dict(wave=json.loads((cache/'wave.json').read_text()),rows=json.loads((home/'Reading.json').read_text(encoding='utf-8')),
      beats=[[float(t['time']),float(t['localBPM']),t['vocals'],t['backing'],t['mixDb']] for t in tsvin('Beat grid.tsv')],
      track={k:[[float(t['sec']),float(t['partialHz'])] for t in traces if t['layer']==k and 246.91<=float(t['sec'])<=250.52] for k in ['mix','v']},
      score=score,lyrics=(home.parent/'Suno lyrics.txt').read_text(encoding='utf-8'),style=(home.parent/'Style.txt').read_text(encoding='utf-8'))
    template=(home/'reader.template').read_text(encoding='utf8')
    assert template.count('/*DATA*/')==1
    (home/'Open Wake the Day.html').write_text(template.replace('/*DATA*/',json.dumps(data,separators=(',',':'),ensure_ascii=False)),encoding='utf-8')
if __name__=='__main__':
    if not (cache/'wave.json').exists():pictures()
    if not (home/'Checks.json').exists():evidence()
    if (home/'reader.template').exists():page()
