"""A collapsible, sample-aligned intonation editor for Sound detail."""
from copy import deepcopy

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QSignalBlocker
from PySide6.QtGui import QFont, QPainter, QPainterPath, QPen, QColor, QPixmap
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QSlider, QDoubleSpinBox,
                               QSizePolicy)

from ..native import require
from ..voice import RATE
from . import intonation
from .charts import LEFT, RIGHT, pixel
from .widgets import Dropdown, button


def nodes(plan):
    """One shared node per boundary, including each outer edge."""
    start,end = plan["sampleRange"]
    slots = plan["wordEstimates"]
    for lane,points in plan["layers"].items():
        for j,(t,_) in enumerate(points):
            if lane=="sentence":
                name = ("Sentence start" if not j else "Sentence end" if j==len(points)-1
                        else f"Sentence · {j}")
                edge = j in (0,len(points)-1)
            else:
                n = start+t
                names = [w["word"] for w in slots if w["sampleRange"][0]<=n<=w["sampleRange"][1]]
                edge = len(names)>1 or n in (start,end)
                name = " → ".join(names)
                if n in (start,end):
                    name += " · start" if n==start else " · end"
                elif not edge:
                    name += f" · {t/RATE:.3f} s"
            yield (lane,j),name,edge


class Phrase:
    def __init__(self,plan):
        self.plan = plan
        self.a,self.b = plan["sampleRange"]
        self.nodes = list(nodes(plan))
        self.point = ("sentence",1)
        self.layers = deepcopy(plan["layers"])
        track = np.asarray(plan["measured"],dtype=float)
        self.times,self.measured = track.T
        self.update()

    def curve(self,lane,n):
        return intonation.curve(self.layers[lane],n-self.a,self.plan["voiceOffsets"])

    def update(self):
        self.dirty = self.layers!=self.plan["layers"]
        offsets = sum(self.curve(lane,self.times) for lane in self.layers)
        self.target = self.measured*np.exp2(offsets/12)

    def value(self,key):
        lane,j = key
        return self.layers[lane][j][1]


class PitchPlot(QWidget):
    def __init__(self,panel):
        super().__init__()
        self.panel = panel
        self.plot = panel.detail.plot
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName("Original pitch, target pitch, sentence and word offsets. Drag a node up or down.")
        self.setMinimumHeight(202)
        self.setMaximumHeight(314)
        self.drag = None
        self.backing = None

    def invalidate(self):
        self.backing = None
        self.update()

    def x(self,n):
        return pixel(n,self.plot.view,self.width()-LEFT-RIGHT)

    def band(self):
        return (self.height()-23)/3

    def y(self,lane,st):
        return 23+self.band()*((1.5 if lane=="sentence" else 2.5)-st*.116)

    def f0(self,hz):
        return 23+self.band()*(.5-.34*np.log2(hz/180))

    def handles(self):
        for item in self.panel.visible:
            for key,name,edge in item.nodes:
                lane,j = key
                t,st = item.layers[lane][j]
                n = item.a+t
                if self.plot.view[0]<=n<=self.plot.view[1]:
                    yield item,key,name,edge,QPointF(self.x(n),self.y(lane,st))

    def trace(self,p,x,y,color,width,dashed=False):
        path = QPainterPath()
        gap = True
        for u,v in zip(x,y):
            if np.isnan(v):
                gap = True
                continue
            if gap:
                path.moveTo(u,v)
            else:
                path.lineTo(u,v)
            gap = False
        pen = QPen(QColor(color),width)
        if dashed:
            pen.setDashPattern([3,3])
        p.setPen(pen)
        p.drawPath(path)

    def paintEvent(self,event):
        # Playback moves only the needle. Avoid rebuilding every visible
        # five-millisecond pitch path at the transport refresh rate.
        ratio = self.devicePixelRatioF()
        size = self.size()*ratio
        if self.backing is None or self.backing.size()!=size or self.backing.devicePixelRatio()!=ratio:
            self.backing = QPixmap(size)
            self.backing.setDevicePixelRatio(ratio)
            with QPainter(self.backing) as paint:
                self.paint(paint)
        p = QPainter(self)
        try:
            p.drawPixmap(0,0,self.backing)
            a,b = self.plot.view
            if a<=self.plot.playhead<=b:
                p.fillRect(QRectF(self.x(self.plot.playhead)-.6,23,1.2,self.height()-23),QColor("#ffffff"))
        finally:
            p.end()

    def paint(self,p):
        w,h = self.width(),self.height()
        right = w-RIGHT
        band = self.band()
        p.fillRect(self.rect(),QColor("#112d2b"))
        p.fillRect(QRectF(LEFT,23,right-LEFT,h-23),QColor("#0f2425"))
        font = QFont("Segoe UI")
        font.setPixelSize(12)
        p.setFont(font)
        item = self.panel.current
        if item is None:
            p.setPen(QColor("#b2d6c9"))
            p.drawText(self.rect(),Qt.AlignCenter,self.panel.message)
            return
        p.fillRect(QRectF(0,0,w,23),QColor("#20463f"))
        p.setPen(QColor("#f2f7e9"))
        note = f'{item.plan["cue"]+1:02}    '+("Unsaved edit    ·    " if item.dirty else "")+item.plan["reason"]
        p.drawText(QRectF(10,0,w-260,23),Qt.AlignVCenter,p.fontMetrics().elidedText(note,Qt.ElideRight,w-262))
        for x,name,color,dashed in ((w-240,"Original pitch","#b2d6c9",True),
                                    (w-116,"Target pitch","#9ce4c8",False)):
            self.trace(p,[x,x+23],[12,12],color,1.5 if dashed else 2.4,dashed)
            p.setPen(QColor("#f2f7e9"))
            p.drawText(QRectF(x+29,0,90,23),Qt.AlignVCenter,name)
        font.setPixelSize(11)
        p.setFont(font)
        def rule(y,title,strong=False):
            p.fillRect(QRectF(LEFT,y,right-LEFT,1),QColor("#396056") if strong else QColor(201,255,242,30))
            p.setPen(QColor("#f2f7e9" if strong else "#a3c4bf"))
            p.drawText(QRectF(1,y-8,LEFT-5,16),Qt.AlignCenter,title)
        for f in (100,180,320):
            rule(self.f0(f),f"{f} Hz")
        for lane in ("sentence","words"):
            for st in (-3,0,3):
                rule(self.y(lane,st),f"{st:+} st" if st else lane.title(),st==0)
        for j in (1,2):
            p.fillRect(QRectF(0,23+j*band,w,1),QColor("#275249"))
        p.setRenderHint(QPainter.Antialiasing)
        a,b = self.plot.view
        p.save()
        p.setClipRect(QRectF(LEFT,23,right-LEFT,h-23))
        for phrase in self.panel.visible:
            left,stop = max(a,phrase.a),min(b,phrase.b)
            if left>=stop:
                continue
            for word in phrase.plan["wordEstimates"][1:]:
                x = self.x(word["sampleRange"][0])
                p.fillRect(QRectF(x,23,1,h-23),QColor(201,255,242,35))
            for n in (phrase.a,phrase.b):
                p.fillRect(QRectF(self.x(n),23,1,h-23),QColor("#396056"))
            # Keep one real frame outside the viewport for sub-frame zoom.
            lo,hi = np.searchsorted(phrase.times,[left,stop])
            sl = slice(max(0,lo-1),hi+1)
            x = self.x(phrase.times[sl])
            p.save()
            p.setClipRect(QRectF(LEFT,23,right-LEFT,band))
            self.trace(p,x,self.f0(phrase.measured[sl]),"#b2d6c9",1.65,True)
            self.trace(p,x,self.f0(phrase.target[sl]),"#9ce4c8",2.2)
            p.restore()
            n = np.linspace(left,stop,max(2,round(self.x(stop)-self.x(left))+1))
            for lane in phrase.layers:
                if phrase.layers[lane]:
                    self.trace(p,self.x(n),self.y(lane,phrase.curve(lane,n)),"#9ce4c8",1.9)
                elif self.x(stop)-self.x(left)>200:
                    p.setPen(QColor("#b2d6c9"))
                    p.drawText(QPointF(self.x(left)+10,self.y(lane,0)-5),"No word timing for this phrase")
        p.restore()
        for phrase,key,_,edge,pos in self.handles():
            chosen = phrase is item and key==item.point
            p.setPen(Qt.NoPen)
            if chosen:
                p.setBrush(QColor(255,204,116,58))
                p.drawEllipse(pos,10,10)
            p.setBrush(QColor("#ffcc74" if chosen else "#abefce"))
            r = 5.5 if edge else 4.6
            if key[0]=="sentence":
                p.drawEllipse(pos,r,r)
            else:
                p.drawRoundedRect(QRectF(pos.x()-r,pos.y()-r,2*r,2*r),1.5,1.5)
            if edge:
                p.setBrush(QColor("#0f2425"))
                p.drawEllipse(pos,2.6,2.6)

    def hit(self,pos):
        best,dist = None,13
        for phrase,key,name,edge,center in self.handles():
            delta = pos-center
            radius = np.hypot(delta.x(),delta.y())
            if radius<dist:
                best,dist = (phrase,key,name),radius
        return best

    def mousePressEvent(self,e):
        pos = e.position()
        if self.plot.hand or e.button() in (Qt.MiddleButton,Qt.RightButton) or e.modifiers() & Qt.ShiftModifier:
            self.drag = ("pan",pos.x(),self.plot.view)
            self.setCursor(Qt.ClosedHandCursor)
        elif e.button()==Qt.LeftButton and (hit:=self.hit(pos)):
            item,key,_ = hit
            self.panel.choose(item,key)
            self.drag = ("pitch",pos.y(),item.value(key))
            self.setCursor(Qt.SizeVerCursor)

    def mouseMoveEvent(self,e):
        pos = e.position()
        if self.drag:
            mode,origin,base = self.drag
            if mode=="pitch":
                self.panel.change(base+(origin-pos.y())/(self.band()*.116))
            else:
                samples = (origin-pos.x())*(base[1]-base[0])/(self.width()-LEFT-RIGHT)
                self.plot.shift(samples+base[0]-self.plot.view[0])
            return
        hit = self.hit(pos)
        self.setCursor(Qt.OpenHandCursor if self.plot.hand else Qt.SizeVerCursor if hit else Qt.ArrowCursor)
        if hit:
            item,key,name = hit
            self.setToolTip(f"{name}   ·   {item.value(key):+.1f} st")
        else:
            self.setToolTip(self.panel.current.plan["reason"] if self.panel.current else "")

    def mouseReleaseEvent(self,e):
        if self.drag:
            self.mouseMoveEvent(e)
        self.drag = None
        self.unsetCursor()

    def wheelEvent(self,e):
        self.plot.wheelEvent(e)


class PitchPanel(QWidget):
    def __init__(self,detail):
        super().__init__()
        self.detail,self.desk = detail,detail.desk
        self.current = None
        self.cache,self.drafts,self.visible = {},{},[]
        self.message = ""
        self.graph = PitchPlot(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(4)
        layout.addWidget(self.graph,1)
        row = QHBoxLayout()
        row.setSpacing(6)
        layout.addLayout(row)
        self.original = button("Play original",lambda:self.desk.attempt(lambda:self.audition(False)))
        self.edited = button("Play edit",lambda:self.desk.attempt(lambda:self.audition(True)),True)
        self.point = Dropdown()
        self.point.setMinimumWidth(128)
        self.point.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.point.setAccessibleName("Intonation control point")
        self.point.activated.connect(lambda i:self.choose(self.current,self.current.nodes[i][0]))
        self.offset = QDoubleSpinBox()
        self.offset.setRange(-3,3)
        self.offset.setDecimals(1)
        self.offset.setSingleStep(.1)
        self.offset.setSuffix(" st")
        self.offset.setKeyboardTracking(False)
        self.offset.setFixedWidth(82)
        self.offset.setStyleSheet("QDoubleSpinBox {background:#fffefa;border:1px solid #c8d2c9;"
                                  "border-radius:5px;padding:5px 2px 5px 5px;min-height:21px}")
        self.offset.setAccessibleName("Pitch offset in semitones")
        self.offset.valueChanged.connect(self.change)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(-30,30)
        self.slider.setAccessibleName("Pitch offset in tenths of a semitone")
        self.slider.valueChanged.connect(lambda v:self.change(v/10))
        self.reset = button("Reset",self.revert)
        self.reset.setToolTip("Restore the saved curves for this phrase")
        self.save = button("Save take",lambda:self.desk.attempt(self.commit))
        self.save.setToolTip("Save this phrase’s edit in a new recording")
        self.edited.setToolTip("Hear this phrase with the current curves. Save take applies it to regular playback.")
        self.original.setToolTip("Hear this phrase before the pitch curves were applied")
        for widget in (self.original,self.edited,self.point,self.offset,self.slider,self.reset,self.save):
            row.addWidget(widget,1 if widget in (self.point,self.slider) else 0)
        self.hide()
        detail.plot.changed.connect(self.sync)
        detail.phrases.currentIndexChanged.connect(self.sync)

    def load(self):
        self.current = self.graph.drag = None
        self.cache.clear()
        self.visible.clear()

    def sync(self):
        if self.isHidden() or self.detail.plot.pcm is None:
            return
        plot = self.detail.plot
        a,b = plot.view
        self.visible = []
        self.message = "No phrase in this interval"
        for i,cue in enumerate(self.desk.info["cues"]):
            l,r = cue["sampleRange"]
            if a>=r or b<=l:
                continue
            if i not in self.cache:
                try:
                    plan = intonation.study(self.desk.engine.store,self.desk.info,plot.pcm,i,plot.words)
                    phrase = Phrase(plan)
                    if (plan["take"],i) in self.drafts:
                        phrase.layers = self.drafts[plan["take"],i]
                        phrase.update()
                    self.cache[i] = phrase
                except (ImportError,ValueError,RuntimeError) as exc:
                    self.cache[i] = str(exc)
            result = self.cache[i]
            if isinstance(result,str):
                self.message = result
            else:
                self.visible.append(result)
        i = self.detail.phrases.currentIndex()
        current = self.cache.get(i)
        if current not in self.visible:
            current = min(self.visible,key=lambda item:abs(item.a+item.b-a-b),default=None)
        if current is not self.current or not current:
            self.current = current
            self.graph.drag = None
            self.point.clear()
            if current:
                self.point.addItems([name for _,name,_ in current.nodes])
            self.controls()
        self.graph.invalidate()

    def controls(self):
        item = self.current
        for w in (self.point,self.original,self.edited,self.offset,self.slider):
            w.setEnabled(item is not None)
        self.reset.setEnabled(bool(item and item.dirty))
        self.save.setEnabled(bool(item and item.dirty))
        if item:
            self.point.setCurrentIndex(next(i for i,(key,_,_) in enumerate(item.nodes) if key==item.point))
            self.point.setToolTip(self.point.currentText())
            st = item.value(item.point)
            with QSignalBlocker(self.offset), QSignalBlocker(self.slider):
                self.offset.setValue(st)
                self.slider.setValue(round(st*10))
        self.graph.invalidate()

    def choose(self,item,key):
        self.desk.pause()
        item.point = key
        self.detail.phrases.setCurrentIndex(item.plan["cue"])
        self.controls()

    def change(self,value):
        item = self.current
        if item is None:
            return
        if self.desk.out.playing or self.desk.paused_segment:
            self.desk.pause()
        lane,j = item.point
        item.layers[lane][j][1] = round(max(-3.,min(3.,value)),1)
        self.changed()

    def changed(self):
        item = self.current
        item.update()
        key = item.plan["take"],item.plan["cue"]
        if item.dirty:
            self.drafts[key] = item.layers
        else:
            self.drafts.pop(key,None)
        self.controls()

    def revert(self):
        self.set_layers(self.current.plan["layers"])

    def set_layers(self,layers):
        intonation.validate(layers,self.current.plan["layers"])
        self.desk.pause()
        self.current.layers = deepcopy(layers)
        self.changed()

    def audition(self,edited):
        desk,item = self.desk,self.current
        require(item is not None,"Choose a visible phrase")
        desk.pause()
        a,b = item.a,item.b
        notice = f"Phrase {item.plan['cue']+1:02}   ·   "+("Pitch edit" if edited else "Original pitch")
        if edited and not item.dirty:
            desk.play(a,b)
            desk.notice.setText(notice)
            self.graph.setFocus()
            return
        store,info,pcm = desk.engine.store,desk.info,self.detail.plot.pcm
        def audio():
            dry = intonation.reference(store,info,pcm,item.plan["cue"])
            return intonation.render(dry,item.plan,item.layers) if edited else dry
        def ready(clip):
            desk.play(a,b,clip=clip)
            desk.notice.setText(notice)
            self.graph.setFocus()
        desk.background("Preparing the phrase…",audio,ready)

    def commit(self):
        desk,item = self.desk,self.current
        desk.check_draft()
        require(item and item.dirty,"Adjust the pitch first")
        take,i = item.plan["take"],item.plan["cue"]
        plot = self.detail.plot
        span,view,follow = plot.span,plot.view,plot.follow_phrases
        args = dict(take=take,cue=i,expectedAudio=item.plan["audioSha256"],layers=deepcopy(item.layers),
                    reason="Manual sentence and word pitch adjustment in Sound detail.")
        def ready(result):
            key = result["take"]
            self.drafts.pop((take,i),None)
            for (source,j),draft in list(self.drafts.items()):
                if source==take:
                    self.drafts[key,j] = deepcopy(draft)
            desk.refresh()
            desk.load(key)
            self.detail.phrases.setCurrentIndex(i)
            plot.select(span)
            plot.set_view(view,follow_phrases=follow)
            desk.seek(item.a)
            desk.notice.setText(f"Saved phrase {i+1:02} in a new take. The original is still in Recording.")
        desk.background("Saving the intonation edit…",lambda:desk.engine.call("tune",args),ready)
