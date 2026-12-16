from measure import *
import shutil
from scipy.io import wavfile
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import zoom
import base64
out=Path("Media"); out.mkdir(exist_ok=True)
palette=LinearSegmentedColormap.from_list('embers',['#0c111a','#131e32','#2b3256','#574075','#a54864','#e66852','#f6b754','#fff2a7','#ffffff'])(np.arange(256),bytes=True)[:,:3]
def spectro(y,sr):
    win=8192
    wind=np.hanning(win).astype('f')
    bins=np.geomspace(45,16000,321)
    indices=np.maximum(1,np.rint(bins*win/sr)).astype(int)
    split=round(.04*sr)
    z=[]
    for ch in y.T:
        view=frames(np.pad(ch,win//2),win)[::split]
        tiles=[]
        for st in range(0,len(view),256):
            spec=(abs(fft.rfft(view[st:st+256]*wind,axis=1))/wind.sum())**2
            tiles.append(np.maximum.reduceat(spec, indices,axis=1)[:,:-1])
        z.append(np.vstack(tiles))
    return (z[0]+z[1])*.5
def png(z,name):
    # Keep time alignment, limit simultaneous texture upload on mobile browsers.
    if len(z)>8100:
        z=z[:len(z)//2*2].reshape(-1,2,320).max(axis=1)
    im=Image.fromarray(np.clip((db(z.T[::-1])+91)*255/76,0,255).astype('uint8'),'P')
    im.putpalette(palette.tobytes())
    im.save(out/(name+'.png'),optimize=True)
def prepare(n,p):
    record=json.loads((cache/f'{n}.json').read_text(encoding='utf-8'))
    shutil.copyfile(cache/f'{n}art.jpg',out/f'{n}.jpg')
    z=np.load(cache/f'{n}.npz')
    by=np.load(cache/f'{n}-voice.npz')
    record['waves']=[]
    for typ in ['mix','v','b']:
        name=f'{n}{typ}'
        dest=out/(name+'.mp3')
        if typ=='mix':
            if not dest.is_file():shutil.copyfile(p,dest)
            assert hashlib.sha256(dest.read_bytes()).hexdigest()==record['sha256']
            peaks=z['peaks']
            spec=np.load(cache/f'{n}-spec.npy')
        else:
            path=cache/f'{n}{typ}.wav'
            sr,y=wavfile.read(path,mmap=True)
            assert sr==44100
            if not dest.is_file():
                sp.run(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-map_metadata','-1','-codec:a','libmp3lame','-b:a','192k','-metadata','title='+record['tags']['title']+' / '+('Vocal estimate' if typ=='v' else 'Backing estimate'),str(dest)],check=True)
            peaks=np.abs(y[:len(y)//441*441].reshape(-1,441,2)).max((1,2))
            spec=spectro(y,sr)
        png(spec,name)
        record['waves'].append(base64.b64encode(np.rint(255*np.clip(peaks,0,1)).astype('uint8').tobytes()).decode())
        print(name,len(peaks),len(spec))
    record['url']='https://suno.com/song/'+record['tags']['comment'].split('id=')[1]
    record['sheet']=record.pop('tags')['lyrics-eng']
    return record
if __name__=='__main__':
    songs=[prepare(i,p) for i,p in enumerate(paths)]
    (cache/'songs.json').write_text(json.dumps(songs,ensure_ascii=False),encoding='utf-8')
