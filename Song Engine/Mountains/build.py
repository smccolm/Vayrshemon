"""Render into a local staging folder and decode proof frames and the finished film."""
from performance import *
from alpine import Alpine
import verify, cv2
def build(n,mode):
    work=cache/n
    s=compile_take(n)
    dest=work/'master.mp4'
    if mode=='verify':
        s=read(work/'performance.json')
    else:
        f=Alpine(s,work)
        if mode=='proof':
            for frame,t in enumerate([5.,s['length']*.32,s['length']*.69,s['outro']+2]):
                cv2.imwrite(str(work/f'proof{frame}.png'),f.compose(t)[:,:,::-1])
            f.close()
            return
        R.encode(f,audio(n),dest,work)
        write(work/'performance.json',s)
    lib.frame(dest,150,work/'card.png')
    assert not verify.inspect_film(s,dest,audio(n),work/'check.json',n,audio(n).with_suffix('.mp4').name)
if __name__=='__main__':
    for n in sys.argv[2:] or seasons:build(n,sys.argv[1])
