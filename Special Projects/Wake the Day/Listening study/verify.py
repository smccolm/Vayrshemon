"""Offline integrity checks on reports, timecodes, notes and original recording."""
from measurements import *
from html.parser import HTMLParser
from urllib.parse import unquote
from publish import tsvin
import subprocess,re
class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.refs=[]
    def handle_starttag(self,t,attrs):
        for k,v in attrs:
            if k in ['src','href'] and not v.startswith(('https://','#')):
                assert (home/unquote(v)).resolve().is_file(),v
                self.refs.append(v)
if __name__=='__main__':
    p=Links()
    for f in ['Listening report.html','Open Wake the Day.html']:
        h=(home/f).read_text(encoding='utf-8')
        p.feed(h)
    print('Verified',len(p.refs),'local resources.')
    script=h.split('<script>')[1].split('</script>')[0]
    subprocess.run(['node','--check'],input=script.encode('utf-8'),check=True)
    payload=json.loads(script.split('const D=')[1].split(', $=id=>')[0])
    assert payload['rows']==json.loads((home/'Reading.json').read_text(encoding='utf8'))
    assert len(payload['beats'])==516 and len(payload['score'])==51
    for f in ['v','b','mix']:
        assert len(payload['wave'][f])==13842 and (home/(f+'-spectrum.jpg')).stat().st_size>100000
    for r in payload['rows']:
        assert 0<=r['a']<r['b']<=276.84
        assert all(r['a']<=w['a']<w['b']<=r['b'] for w in r['words'])
    assert sum(r['text'].lower().count('wake the day') for r in rows)==58
    assert len(tsvin('Words.tsv'))==437
    aud=tsvin('Line audit.tsv')
    assert [sum(int(x[f]) for x in aud) for f in ['writtenCalls','heardCalls']]==[60,58]
    assert all(float(y['time'])>float(x['time']) for x,y in zip(tsvin('Beat grid.tsv'),tsvin('Beat grid.tsv')[1:]))
    assert all(sum(r['a']<=q<r['b'] for r in rows)<=2 for q in np.arange(0,276.84,.01))
    assert hashid==hashlib.sha256(mp3.read_bytes()).hexdigest()
    for src in re.findall(r"['\x22]([^'\x22]+\.mp3)['\x22]",script.split('const urls=')[1].split('players={}')[0]):
        assert (home/src).is_file()
    print('Player script parses. Beat order, windows, hook ledger, audio references, spectra and SHA-256 pass.')
