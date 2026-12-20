"""Time-aligned PCM waveform, spectrogram and navigator for the desktop and AI exports."""
import math
import numpy as np
from scipy.fft import rfft
from PySide6.QtCore import QPointF, QRectF, Qt, QLineF
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPolygonF

from ..voice import RATE

LEFT = 54
RIGHT = 14
WORDS = 29
TOP = 53
NYQUIST = RATE/2

# Identical levels have identical colours across takes and zoom depths.
_COLORS = np.array([[10,22,35],[18,39,60],[23,64,86],[26,106,124],[69,175,165],
                    [188,219,149],[252,193,98],[255,246,194]])
PALETTE = np.column_stack([np.interp(np.linspace(0,1,256),np.linspace(0,1,len(col)),col)
                           for col in _COLORS.T]).astype(np.uint8)


def spectral_db(pcm, view, columns, window_ms):
    """Centered Hann frames. One timestamp per column, zero padded at file edges."""
    a,b = view
    count = round(RATE*window_ms/1000)
    fft = 1 << max(9,(count*2-1).bit_length())
    window = np.hanning(count).astype(np.float32)
    window *= 2/(32768*window.sum())
    centers = a+np.floor((np.arange(columns)+.5)*(b-a)/columns).astype(np.int64)
    centers,inv = np.unique(centers,return_inverse=True)
    offsets = np.arange(count)-count//2
    out = np.empty((len(centers),fft//2+1),dtype=np.float32)
    for first in range(0,len(centers),256):
        idx = centers[first:first+256,None]+offsets
        data = pcm[np.clip(idx,0,len(pcm)-1)]*window
        data[(idx<0)|(idx>=len(pcm))] = 0
        mag = np.abs(rfft(data,n=fft,axis=1))
        mag[:,[0,-1]] *= .5
        out[first:first+len(idx)] = mag
    np.maximum(out,1e-7,out=out)
    np.log10(out,out=out)
    return out[inv]*20


def spectrum(pcm, view, width, height, window_ms):
    db = spectral_db(pcm,view,min(2400,width),window_ms)
    # Square-root frequency axis gives more room to the lower harmonics.
    # Use the loudest bin in each screen row so narrow bands remain visible.
    edges = np.linspace(0,1,height+1)**2*(db.shape[1]-1)
    start = np.floor(edges[:-1]).astype(int)
    stop = np.ceil(edges[1:]).astype(int)
    rows = np.maximum.reduceat(db,start,axis=1)
    rows = np.maximum(rows,db[:,stop])
    indices = np.clip((rows[:,::-1].T+85)*(255/80),0,255).astype(np.uint8)
    rgb = np.ascontiguousarray(PALETTE[indices])
    return QImage(rgb.data,rgb.shape[1],height,rgb.strides[0],QImage.Format_RGB888).copy()


def frame(width,height):
    return max(1,width-LEFT-RIGHT), TOP+max(42,round((height-TOP)*.30))


def pixel(sample,view,width):
    return LEFT+(sample-view[0])*width/(view[1]-view[0])


def ruler(p, view, width, height):
    span = view[1]-view[0]
    # Step in samples at microscope scale, in multiples of 1 ms otherwise.
    samples = span<RATE*.016
    factor = 1 if samples else RATE//1000
    step = span/factor*90/width
    unit = 10**math.floor(math.log10(step))
    step = max(1,round(next(n*unit for n in (1,2,5,10) if n*unit>=step)))*factor
    p.setPen(QColor("#a3c4bf"))
    p.drawText(QRectF(0,WORDS,LEFT-6,TOP-WORDS),Qt.AlignCenter,"smp" if samples else "sec")
    for tick in range(-(-view[0]//step)*step,view[1]+1,step):
        x = pixel(tick,view,width)
        p.fillRect(QRectF(x,TOP-4,1,height-TOP),QColor(201,255,242,34))
        if x<LEFT+24 or x>LEFT+width-24:
            continue
        text = str(tick) if samples else f"{tick/RATE:.3f}"
        p.drawText(QRectF(x-44,WORDS-1,88,TOP-WORDS),Qt.AlignCenter,text)


def draw_wave(p, pcm, view, width, middle):
    x = pcm[slice(*view)]
    center,amp = (TOP+middle)/2,(middle-TOP)/2-2
    peak = max(1,abs(int(x.min())),abs(int(x.max())))
    gain = max(1,min(16,2**math.floor(math.log2(32768/peak))))
    amp *= gain
    p.fillRect(QRectF(LEFT,center,width,1),QColor("#396056"))
    p.setPen(QPen(QColor("#9ce4c8"),1))
    if len(x)>width:
        start = np.arange(width,dtype=np.int64)*len(x)//width
        hi = np.maximum.reduceat(x,start).astype(float)*amp/32768
        lo = np.minimum.reduceat(x,start).astype(float)*amp/32768
        p.drawLines([QLineF(LEFT+i,center-hi[i],LEFT+i,center-lo[i]+.6) for i in range(width)])
    else:
        p.setRenderHint(QPainter.Antialiasing)
        pts = QPolygonF([QPointF(LEFT+i*width/len(x),center-float(y)*amp/32768)
                         for i,y in enumerate(x)])
        p.drawPolyline(pts)
        if width/len(x)>4:
            p.setBrush(QColor("#abefce"))
            for point in pts:
                p.drawEllipse(point,1.75,1.75)
        p.setRenderHint(QPainter.Antialiasing,False)
    return gain


def chart(pcm,view,words,window_ms,width,height):
    """Static artwork. Selection, pointer and playhead are independent overlays."""
    w,middle = frame(width,height)
    bottom = height-7
    spec = spectrum(pcm,view,w,bottom-middle,window_ms)
    result = QImage(width,height,QImage.Format_RGB32)
    result.fill(QColor("#112d2b"))
    p = QPainter(result)
    try:
        p.drawImage(QRectF(LEFT,middle,w,bottom-middle),spec)
        p.fillRect(QRectF(LEFT,TOP,w,middle-TOP),QColor("#0f2425"))
        multiplier = draw_wave(p,pcm,view,w,middle)
        font = QFont("Segoe UI")
        font.setPixelSize(11)
        p.setFont(font)
        ruler(p,view,w,height)
        p.setPen(QColor("#b2d6c9"))
        amplitude = "PCM" if multiplier==1 else f"PCM\n×{multiplier}"
        p.drawText(QRectF(0,TOP,LEFT-6,middle-TOP),Qt.AlignCenter,amplitude)
        p.drawText(QRectF(0,0,LEFT,WORDS),Qt.AlignCenter,"≈ word")
        last_y = -20
        for hz in [12000,8000,4000,2000,1000,500,0]:
            y = bottom-(bottom-middle)*math.sqrt(hz/NYQUIST)
            if y-last_y < 14:
                continue
            last_y = y
            p.fillRect(QRectF(LEFT,y,w,1),QColor(178,224,231,40))
            title = f"{hz//1000} kHz" if hz>=1000 else f"{hz} Hz"
            p.drawText(QRectF(1,max(middle-3,y-8),LEFT-7,15),Qt.AlignRight|Qt.AlignVCenter,title)
        font.setPixelSize(14)
        p.setFont(font)
        visible = False
        for j,word in enumerate(words):
            a,b = word["sampleRange"]
            x0 = max(LEFT,pixel(a,view,w))
            x1 = min(LEFT+w,pixel(b,view,w))
            if x1<=x0:
                continue
            visible = True
            p.fillRect(QRectF(x0,0,x1-x0-1,WORDS),QColor("#275249" if j%2 else "#20463f"))
            if x1-x0>30:
                p.setPen(QColor("#f2f7e9"))
                name = p.fontMetrics().elidedText(word["word"],Qt.ElideRight,int(x1-x0)-10)
                p.drawText(QRectF(x0,0,x1-x0,WORDS),Qt.AlignCenter,name)
        if not visible:
            p.drawText(QRectF(LEFT+6,0,w-12,WORDS),Qt.AlignVCenter,"No word timing in this view")
    finally:
        p.end()
    return result


def highlight(p, span, view, width, height):
    if not span or span[1]<=view[0] or span[0]>=view[1]:
        return
    w,_ = frame(width,height)
    a,b = [pixel(n,view,w) for n in span]
    x0,x1 = max(LEFT,a),min(LEFT+w,b)
    p.fillRect(QRectF(x0,0,max(1,x1-x0),height),QColor(255,188,74,49))
    color = QColor("#ffcc74")
    for x,direction in [(a,1),(b,-1)]:
        if LEFT<=x<=LEFT+w:
            p.fillRect(QRectF(x-1,0,2,height),color)
            p.fillRect(QRectF(x if direction==1 else x-8,1,8,12),color)
            p.fillRect(QRectF(x if direction==1 else x-8,height-12,8,11),color)
    p.fillRect(QRectF(x0,0,max(1,x1-x0),2),color)
