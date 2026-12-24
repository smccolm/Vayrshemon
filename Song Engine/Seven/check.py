from take import *
from session import movie_name
import verify
import cv2
from PIL import Image
def verify_one(n):
    folder=sub(n)
    s=read(folder/'performance.json')
    movie=folder/'master.mp4'
    name=movie_name(n)
    card=folder/'card.png'
    cap=cv2.VideoCapture(str(movie))
    frames=[]
    t0=max(0,min(5,s['pages'][0]['a']-2.4))
    for j,t in enumerate([t0,s['pages'][len(s['pages'])//2]['a']+.42,s['outro']+1.87]):
        cap.set(cv2.CAP_PROP_POS_FRAMES,round(30*t))
        ok,pic=cap.read();assert ok
        if not j:Image.fromarray(pic[:,:,::-1]).save(card)
        frames.append(cv2.resize(pic,(672,378),interpolation=cv2.INTER_AREA))
    cap.release()
    cv2.imwrite(str(folder/'check.jpg'),np.hstack(frames))
    assert not verify.inspect_film(s,movie,paths[n],folder/'check.json',n,name)
if __name__=='__main__':
    for n in sys.argv[1:] or editions:verify_one(n)
