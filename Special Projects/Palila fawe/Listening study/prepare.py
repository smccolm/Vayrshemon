"""Reuse the identical signal path and model from the three reference recordings."""
from pathlib import Path
import sys, json, shutil, subprocess as sp, hashlib, difflib, os
home=Path(__file__).resolve().parent
os.chdir(home)
root=home.parents[2]
prev=home.parents[1]/'Three Suno recordings'
sys.path.insert(0,str(prev))
import measure as m
from scipy.io import wavfile
import numpy as np
import scipy.signal as signal
cache=root/'.local'/'palila-audio'
cache.mkdir(exist_ok=True)
m.cache=cache
media=home/'Media'
media.mkdir(exist_ok=True)
ids=['b8630329-8f89-4cd3-8fcf-22dbd86f17b3','b81c3dae-0162-40c2-9269-f9b3c3a2e786']
orig=[Path('D:/Music/Suno/Favorites/Palila fāwe.mp3'),Path('D:/Music/Suno/V6-mini/Palila Fāwe II.mp3')]
paths=[media/f'{i}mix.mp3' for i in range(2)]
original=(home.parent/'Suno lyrics.txt').read_text(encoding='utf8').strip()
def copy():
    for i,p in enumerate(orig):
        dest=paths[i]
        if not dest.exists():
            assert ids[i] in m.tags(p)['comment']
            shutil.copyfile(p,dest)
        if p.exists():assert hashlib.sha256(dest.read_bytes()).digest()==hashlib.sha256(p.read_bytes()).digest()
        info=m.tags(dest)
        assert ids[i] in info['comment']
        words=info['lyrics-eng'].strip()
        (home/f'Take {i+1} - embedded lyrics.txt').write_text(words+'\n',encoding='utf8')
        diff='\n'.join(difflib.unified_diff(original.splitlines(),words.splitlines(),fromfile='Submitted',tofile=f'ID3 take {i+1}',n=0))
        (home/f'Take {i+1} - text changes.diff').write_text(diff+'\n',encoding='utf8')
        print(i,diff)
        sp.run(['ffmpeg','-v','error','-y','-i',str(dest),'-map','0:v:0','-c:v','copy','-frames:v','1',str(cache/f'{i}art.jpg')],check=True)
def prep():
    copy()
    for i,p in enumerate(paths):
        m.analyse(i,p)
    m.cache=root/'.local'/'listening-3'
    import isolate
    m.cache=cache
    import parts
    import media as export
    out=[]
    for i,p in enumerate(paths):
        raw=m.pcm(p,44100)
        v=isolate.separate(raw)
        assert np.isfinite(v).all()
        for letter,x in [('v',v),('b',raw-v)]:
            wavfile.write(cache/f'{i}{letter}.wav',44100,x)
        print('separated',i,raw.shape)
        parts.part(i)
        print('notes',i)
        out.append(export.prepare(i,p))
    (cache/'songs.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':prep()
