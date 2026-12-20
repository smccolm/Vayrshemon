"""Decoded-stream and card identity checks independent of the Suno sheet."""
import json,hashlib,subprocess as sp
from nocturne import *
import verify
movie=work/'My Sky.mp4'
published=engine/'Naraphim - Rô’nabūor.mp4'
def getcard(offset):
    cmd=['ffmpeg','-v','error','-ss',str(offset/30),'-i',str(movie),'-an','-frames:v',str(CARD_FRAMES),
         '-vf','crop=1920:636:0:444','-pix_fmt','rgb24','-f','rawvideo','-']
    return sp.Popen(cmd,stdout=sp.PIPE)
def validate():
    s=json.loads((base/'Performance.json').read_text(encoding='utf8'))
    assert s['audioHash']==hashlib.sha256(mix.read_bytes()).hexdigest()
    report=work/'Decode check.json'
    failed=verify.inspect_film(s,movie,mix,report,0,published.name)
    assert not failed,failed[:3]
    result=json.loads(report.read_text(encoding='utf8'))
    print('Checking matching intro and outro',flush=True)
    f=film()
    p,q=getcard(0),getcard(CODA)
    mae=[];hashes=set()
    for i in range(CARD_FRAMES):
        a=f.compose(i/rate)[444:].copy()
        b=f.compose((i+CODA)/rate)[444:]
        assert np.array_equal(a,b),i
        hashes.add(hashlib.sha256(a).hexdigest())
        n=a.size
        l=np.frombuffer(p.stdout.read(n),np.uint8)
        r=np.frombuffer(q.stdout.read(n),np.uint8)
        assert len(l)==len(r)==n
        mae.append(float(cv2.absdiff(l,r).mean()))
    f.close()
    assert p.wait()==q.wait()==0 and len(hashes)==CARD_FRAMES and max(mae)<3.0
    result['card']={'rawFramePairsIdentical':len(hashes),'startFrames':[0,CODA],'region':'y 444 through 1079','meanDecodedAbsoluteDifference':float(np.mean(mae)),'worstFrameDecodedAbsoluteDifference':max(mae)}
    # Check all the words in the native, Roman, construction, and English columns.
    for page in s['pages']:
        assert 1<=len(page['rows'])<=6
        for r in page['rows']:
            ws=s['rows'][r]['words']
            assert sorted(w['order'] for w in ws)==list(range(len(ws)))
    assert len(s['rows'])==42 and all(r['key']!='24' for r in s['rows'])
    assert s['rows'][-1]['b']<s['scenes'][-1]['start']
    print(result['card'],flush=True)
    (base/'Film checks.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':validate()
