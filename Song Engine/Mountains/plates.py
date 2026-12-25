"""Locked 1920 x 636 camera registration for the three panorama backgrounds."""
from pathlib import Path
from functools import lru_cache
import numpy as np
import cv2
D=Path(__file__).resolve().parent
# Render coordinates, observed artwork coordinates relative to each 418-row panel.
# Fit the summit, lake edge and top/bottom crop independently.
PINS=[(567,138,377,86,302),(493,67,321,35,299),(627,111,411,66,299)]
@lru_cache(3)
def plate(k):
    i=k-10
    x,y,a,b,c=PINS[i]
    full=cv2.imread(str(D/'panoramas.png'))
    assert full.shape[:2]==(1254,1254)
    mx=np.interp(np.arange(1920),[0,x,1919],[1,a,1252])
    my=np.interp(np.arange(636),[0,y,460,635],[2,b,c,415])
    return cv2.remap(full, *[p.astype('f') for p in np.meshgrid(mx,my+418*i)],cv2.INTER_CUBIC)[:,:,::-1].copy()
if __name__=='__main__':
    import json
    dest=D.parents[1]/'.local/Mountains-25'
    ref=cv2.imread(str(dest/'plan.png'))
    for j,(x,y,*_) in enumerate(PINS):
        cv2.imwrite(str(dest/f'control{j}.png'),ref[636*j:636*(j+1)])
        cv2.imwrite(str(dest/f'frame{j}.png'),plate(j+10)[:,:,::-1])
        (dest/f'points{j}.json').write_text(json.dumps({'rock':[x,y+82],'forest':[807,437],'lake':[636,572],'distant':[1701,337]}))
