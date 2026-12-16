"""Validate the offline listening media and cross-check interpretation against the mixes."""
from prepare import *
from measure import ndimage,fft
from study import peakcurve
data=json.loads((home/'Measurements.json').read_text(encoding='utf8'))
def digest(b):return hashlib.sha256(b).hexdigest()
def check():
    records=[]
    for i,s in enumerate(data['fullTracks']):
        f=paths[i]
        assert digest(f.read_bytes())==s['sha256']
        now=orig[i]
        if not now.is_file():now=now.with_name('Naraphim - Palila Fāwe.mp3')
        h=digest(m.pcm(f).tobytes())
        live=None
        if now.exists():
            assert ids[i] in m.tags(now)['comment']
            assert digest(m.pcm(now).tobytes())==h
            assert m.tags(now)['lyrics-eng']==m.tags(f)['lyrics-eng']
            live={'file':now.name,'sha256':digest(now.read_bytes())}
        row=dict(id=ids[i],mp3_sha256=s['sha256'],library=live,stereo_float32le_48000_Hz_sha256=h,seconds={},vibrato=[],attack_profiles=[])
        for layer in ['v','b','mix']:
            path=media/f'{i}{layer}.mp3'
            x=m.pcm(path,44100)
            length=len(x)/44100
            assert abs(length-s['length'])<.002 and np.isfinite(x).all()
            row['seconds'][layer]=length
        for p in s['partials']:
            mix=peakcurve(x,p['start'],p['end'],p['reference_Hz'],p['focus'])
            record={'take':i+1,'note':p['focus']}
            for a,lab in [(p,'voices'),(mix,'full_mix')]:
                dev=np.array(a['deviations_cents'])[-125:]
                power=abs(fft.rfft(np.hanning(len(dev))*(dev-dev.mean()),10000))
                record[lab]={'early_cents':a['first_800ms_cents'],'late_cents':a['last_800ms_cents'],
                'dominant_fluctuation_Hz_in_final_1_25s_between_3_and_9_5Hz':round(float(300+np.argmax(power[300:950]))/100,2)}
            row['vibrato'].append(record);print(record)
        flux=np.load(cache/f'{i}.npz')['flux']
        for j,b in enumerate(s['period_checks']):
            t=b['peaks_s'][0]-(60/b['bpm']*3 if j==1 and i==0 else 0)
            ix=np.round((t+np.arange(64)*30/b['bpm'])*100).astype(int)
            pr={'downbeat_estimate_s':round(t,3),'bpm':b['bpm']}
            for k,name in [(0,'below_120Hz'),(3,'1800_4500Hz')]:
                strength=ndimage.maximum_filter1d(flux[k],size=15)[ix].reshape(-1,8).mean(0)
                pr[name]=(strength.astype(float)/strength.max()).round(3).tolist()
            row['attack_profiles'].append(pr)
        records.append(row)
    clips=[]
    for reel in data['clips']:
        f=home/reel['file']
        y=m.pcm(f,44100)
        duration=len(y)/44100
        assert abs(duration-reel['length'])<.001 and np.isfinite(y).all()
        clips.append({'file':f.name,'seconds':duration,'sha256':digest(f.read_bytes())})
    (home/'Audio checks.json').write_text(json.dumps(dict(tracks=records,clips=clips),indent=2,ensure_ascii=False),encoding='utf8')
    print('Both mixes, file IDs, six listening layers and',len(clips),'comparison clips verified.')
if __name__=='__main__':check()
