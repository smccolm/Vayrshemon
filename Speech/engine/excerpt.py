"""Local evidence for a listening report. Never write to the manuscript or recording."""
from hashlib import sha256
import os

from ..native import require
from ..voice import RATE
from .library import dump
from .ranges import checked_span, guides, selection_info, bounds, WINDOWS
from .sound import pack, unpack_wav


def ensure_application():
    """A long-running client can request pictures after it has used the player pipe."""
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication(["Speech Engine","-platform","offscreen"])
        if os.name=="nt":
            QFontDatabase.addApplicationFont("C:/Windows/Fonts/segoeui.ttf")
    return app


def picture(pcm, view, words, window, selected):
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QPainter
    from PySide6.QtWidgets import QApplication
    from .charts import chart, highlight
    app = ensure_application()
    require(isinstance(app,QApplication),"Use a desktop or standalone export process for pictures")
    base = chart(pcm,view,words,window,1440,560)
    p = QPainter(base)
    try:
        highlight(p,selected,view,base.width(),base.height())
    finally:
        p.end()
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    require(base.save(buf,"PNG"),"Could not encode the spectrogram")
    return bytes(buf.data())


def detail(store, take, sampleRange=None, viewRange=None, windowMs=10, contextMs=180,
           export=False, expectedAudio=None):
    info,raw = store.take(take)
    require(not expectedAudio or info["audioSha256"]==expectedAudio,"Recording has changed")
    require(windowMs in WINDOWS and type(windowMs) is int,"Invalid analysis window")
    require(type(contextMs) is int and 0<=contextMs<=2000,"Invalid listening margin")
    pcm = unpack_wav(raw)
    words = guides(info,store,pcm)
    span = checked_span(sampleRange,len(pcm)) if sampleRange is not None else None
    require(span or not export,"Select a range to export")
    view = checked_span(viewRange,len(pcm)) if viewRange is not None else None
    if span:
        a,b = span
        margin = round(contextMs*RATE/1000)
        heard = [max(0,a-margin),min(len(pcm),b+margin)]
        if not view:
            view = bounds(len(pcm),(a+b)/2,max(b-a+2*margin,(b-a)*1.25))
    view = view or [0,len(pcm)]
    result = dict(take=take,audioSha256=info["audioSha256"],bookSha256=info["bookSha256"],
                  rateHz=RATE,samples=len(pcm),viewRange=view,windowMs=windowMs,
                  wordEstimates=[w for w in words if w["sampleRange"][0]<view[1]
                                 and w["sampleRange"][1]>view[0]])
    if span:
        result.update(selection=selection_info(info,pcm,span,words),contextRange=heard)
    if export:
        require(view[0]<=a<b<=view[1],"Include the whole selection in the exported view")
        folder = store.folder/"exports"
        folder.mkdir(exist_ok=True)
        require(folder.resolve().parent==store.folder.resolve(),"Unexpected export directory")
        files = {"wav":pack(pcm[a:b]),"context.wav":pack(pcm[slice(*heard)]),
                 "png":picture(pcm,view,words,windowMs,span),
                 "json":(dump(result)+"\n").encode()}
        stem = "range-"+sha256(files["json"]+files["png"]).hexdigest()[:20]
        paths = {}
        for ext,data in files.items():
            path = folder/(stem+"."+ext)
            try:
                with path.open("xb") as out:
                    out.write(data)
            except FileExistsError:
                require(path.resolve().parent==folder.resolve() and path.stat().st_size==len(data)
                        and path.read_bytes()==data,"Existing excerpt differs")
            paths[ext] = str(path)
        result["files"] = paths
    return result
