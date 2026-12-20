"""Chapter-local view of measured samples. Scrolling never moves the voice."""
import numpy as np
from PySide6.QtCore import QLineF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..voice import RATE


class Waveform(QWidget):
    picked = Signal(list)

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(110)
        self.setMaximumHeight(190)
        self.setAccessibleName("Waveform")
        self.setToolTip("Click to seek · Drag to select · Wheel to zoom · Hold left Ctrl to pan · Double-click to fit")
        self.track = self.view = self.bounds = self.cache = None
        self.word = self.selection = self.drag = None
        self.cursor_sample = 0
        self.zoom = 1.
        self.hand = self.ctrl = False
        self.setCursor(Qt.CrossCursor)

    def clear(self):
        self.view = self.cache = self.bounds = self.selection = self.drag = None
        self.update()

    def mode(self, hand=None, ctrl=None):
        if hand is not None:
            self.hand = hand
        if ctrl is not None:
            self.ctrl = ctrl
        self.setCursor(Qt.OpenHandCursor if self.hand or self.ctrl else Qt.CrossCursor)

    def follow(self, track, pos, word, selection, moving):
        self.track, self.cursor_sample = track,pos
        self.word, self.selection = word,selection
        bounds = track.timeline.bounds(track.timeline.locate(pos)[0])
        if bounds!=self.bounds:
            self.bounds, self.view = bounds,None
        if not self.drag and (not self.view or (moving and not self.view[0]<=pos<self.view[1])):
            self.focus(pos)
        self.update()

    def focus(self, sample):
        a,b = self.track.timeline.window(sample)
        width = max(1,round((b-a)/self.zoom))
        self.set_view(min(b-width,max(a,sample-width//4)),width)

    def set_view(self, a, width):
        lo,hi = self.bounds
        width = min(hi-lo,width,60*RATE)
        a = min(hi-width,max(lo,a))
        self.view = (a,a+width)
        self.update()

    def fit(self):
        self.zoom = 1.
        if self.view:
            self.focus(self.cursor_sample)

    def sample(self,x):
        a,b = self.view
        return min(b-1,max(a,a+round(x/self.width()*(b-a))))

    def wheelEvent(self,event):
        if not self.view:
            return
        x = event.position().x()
        sample = self.sample(x)
        old = self.zoom
        self.zoom = min(1024.,max(1.,old*1.45**(event.angleDelta().y()/120)))
        if self.zoom==1.:
            self.focus(sample)
        else:
            width = round((self.view[1]-self.view[0])*old/self.zoom)
            self.set_view(sample-round(width*x/self.width()),width)
        event.accept()

    def mouseDoubleClickEvent(self,event):
        self.drag = None
        self.fit()

    def mousePressEvent(self,event):
        if self.view and event.button()==Qt.LeftButton:
            x = event.position().x()
            self.drag = x,self.sample(x),self.view,self.hand or self.ctrl
            if self.drag[-1]:
                self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self,event):
        if not self.drag:
            return
        x, start, (a,b), hand = self.drag
        here = event.position().x()
        if hand:
            self.set_view(a+round((x-here)*(b-a)/self.width()),b-a)
        else:
            self.selection = sorted([start,self.sample(here)])
            self.update()

    def mouseReleaseEvent(self,event):
        if self.drag:
            x,start,_,hand = self.drag
            self.drag = None
            self.mode()
            if not hand:
                here = event.position().x()
                end = self.sample(here)
                self.picked.emit(sorted([start,end]) if abs(x-here)>3 and start!=end else [start])

    def envelope(self):
        a,b = self.view
        w,h = self.width(), self.height()
        key = a,b,w,h
        if self.cache and key==self.cache[0]:
            return self.cache[1]
        samples = self.track.read(a,b)
        edges = np.linspace(0,len(samples),min(len(samples),w)+1,dtype=int)
        high = np.maximum.reduceat(samples,edges[:-1])
        low = np.minimum.reduceat(samples,edges[:-1])
        scale = h/60000
        trace = [QLineF(i*w/len(low),h/2-y1*scale,i*w/len(low),h/2-y2*scale+1)
                 for i,(y1,y2) in enumerate(zip(high,low))]
        self.cache = key,trace
        return trace

    def paintEvent(self,event):
        with QPainter(self) as p:
            w,h = self.width(),self.height()
            p.fillRect(self.rect(),QColor("#102727"))
            if not self.view:
                p.setPen(QColor("#b0ded1"))
                p.drawText(self.rect(),Qt.AlignCenter,"Waiting for prepared audio")
                return
            a,b = self.view
            def x(n):
                return round((n-a)*w/(b-a))
            for span in (self.word,self.selection):
                if span and span[0]<b and span[1]>a:
                    start,end = max(0,x(span[0])),min(w,x(span[1]))
                    p.fillRect(start,0,end-start,h,QColor(243,203,118,53 if span==self.selection else 33))
                    p.fillRect(start,h-3,end-start,3,QColor("#ffda90"))
            p.setPen(QColor("#31524c"))
            p.drawLine(0,h//2,w,h//2)
            p.setPen(QColor("#98e3cc"))
            try:
                p.drawLines(self.envelope())
            except (OSError,ValueError) as exc:
                p.drawText(self.rect(),Qt.AlignCenter,str(exc))
            p.setPen(QPen(QColor("white"),2))
            p.drawLine(x(self.cursor_sample),0,x(self.cursor_sample),h)
