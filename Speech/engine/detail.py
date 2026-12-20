"""An interactive view of the original PCM. Selection handles refer to sample boundaries."""
import math

from PySide6.QtCore import Qt, Signal, QRectF, QSize, QEvent, QSignalBlocker, QTimer
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import (QApplication, QWidget, QHBoxLayout, QVBoxLayout, QSizePolicy, QSplitter,
                               QSpinBox, QPlainTextEdit, QCheckBox, QStyle, QStyleOptionSpinBox,
                               QScrollArea, QToolButton)

from ..voice import RATE
from .charts import chart, frame, highlight, pixel, NYQUIST, LEFT, WORDS
from .ranges import bounds, checked_span, around, cue_at, duration, interval, timestamp, MIN_VIEW
from .widgets import label, button, Dropdown
from .controls import icon, RangeButton
from .progressive import Progressive
from .pitch_panel import PitchPanel


def left_control(event):
    """Windows exposes the extended scan code or a side-specific virtual key."""
    if event.key()!=Qt.Key_Control or event.isAutoRepeat():
        return False
    vk = event.nativeVirtualKey()
    if vk in (0xA2,0xA3):  # VK_LCONTROL, VK_RCONTROL
        return vk==0xA2
    # Left Ctrl is 0x1d. Right Ctrl is extended (0x11d). Qt can also
    # supply a generic modifier event with no native scan code.
    return event.nativeScanCode() in (0,0x1d)


class DetailPlot(QWidget):
    changed = Signal()
    moving = Signal()
    marked = Signal()
    seek = Signal(int)
    hover = Signal(str)

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Sound detail. Drag on waveform or spectrogram to mark a range.")
        self.setMinimumHeight(156)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.CrossCursor)
        self.hand = False
        self.follow_phrases = True
        self.pcm = self.span = self.view = self.cache = None
        self.words = []
        self.window = 10
        self.playhead = 0
        self.pointer = self.drag = None

    def load(self,pcm,words):
        self.pcm,self.words = pcm,words
        self.follow_phrases = True
        self.playhead = 0
        self.span = self.cache = self.drag = self.pointer = None
        self.view = [0,len(pcm)]
        self.setCursor(Qt.OpenHandCursor if self.hand else Qt.CrossCursor)
        self.update()

    def set_hand(self,active):
        if self.hand==active:
            return
        self.hand = active
        self.drag = self.pointer = None
        self.setCursor(Qt.OpenHandCursor if active else Qt.CrossCursor)
        self.setAccessibleName("Sound detail. Drag to pan." if active else
                               "Sound detail. Drag on waveform or spectrogram to mark a range.")
        self.update()

    def set_view(self,span,*,follow_phrases=False):
        a,b = checked_span(span,len(self.pcm))
        self.follow_phrases = follow_phrases
        self.view = bounds(len(self.pcm),(a+b)/2,b-a)
        self.cache = None
        self.changed.emit()
        self.update()

    def select(self,span,fit=False):
        self.span = checked_span(span,len(self.pcm)) if span is not None else None
        if self.span and fit:
            self.set_view(around(len(self.pcm),self.span))
        else:
            self.changed.emit()
            self.update()

    def zoom(self,factor,at=None):
        a,b = self.view
        if at is None:
            at = sum(self.span)/2 if self.span else (a+b)/2
            if not a<=at<=b:
                at = (a+b)/2
        width = min(len(self.pcm),max(MIN_VIEW,round((b-a)*factor)))
        self.set_view(bounds(len(self.pcm),at+(.5-(at-a)/(b-a))*width,width))

    def shift(self,n):
        a,b = self.view
        self.set_view(bounds(len(self.pcm),(a+b)/2+n,b-a))

    def at(self,x):
        w,_ = frame(self.width(),self.height())
        a,b = self.view
        return round(a+max(0,min(1,(x-LEFT)/w))*(b-a))

    def edge(self,x):
        if not self.span:
            return None
        w,_ = frame(self.width(),self.height())
        dist = [abs(x-pixel(n,self.view,w)) if self.view[0]<=n<=self.view[1]
                else math.inf for n in self.span]
        return dist.index(min(dist)) if min(dist)<8 else None

    def word(self,x):
        sample = self.at(x)
        return next((r for r in self.words if r["sampleRange"][0]<=sample<r["sampleRange"][1]),None)

    def paintEvent(self,event):
        if self.pcm is None:
            return
        if self.cache is None or self.cache.size()!=self.size():
            self.cache = chart(self.pcm,self.view,self.words,self.window,self.width(),self.height())
        p = QPainter(self)
        try:
            p.drawImage(0,0,self.cache)
            highlight(p,self.span,self.view,self.width(),self.height())
            w,mid = frame(self.width(),self.height())
            if self.view[0]<=self.playhead<=self.view[1]:
                x = pixel(self.playhead,self.view,w)
                p.fillRect(QRectF(x-.7,WORDS,1.5,self.height()-WORDS),QColor("#ffffff"))
            if self.pointer and not self.hand:
                x,y = self.pointer
                if x>=LEFT and y>=WORDS:
                    p.fillRect(QRectF(x,WORDS,1,self.height()-WORDS),QColor(255,255,255,155))
                    if y>=mid:
                        p.fillRect(QRectF(LEFT,y,w,1),QColor(255,255,255,112))
        finally:
            p.end()

    def mousePressEvent(self,event):
        if self.pcm is None:
            return
        x,y = event.position().toTuple()
        if ((self.hand and event.button()==Qt.LeftButton)
                or event.button() in (Qt.RightButton,Qt.MiddleButton)
                or event.modifiers() & Qt.ShiftModifier):
            self.drag = ("pan",x,self.view)
            self.setCursor(Qt.ClosedHandCursor)
            return
        if event.button()!=Qt.LeftButton or x<LEFT:
            return
        self.moving.emit()
        n = self.at(x)
        edge = self.edge(x)
        if edge is not None:
            self.drag = ("handle",x,self.span[1-edge])
        elif y<WORDS and self.word(x):
            self.select(self.word(x)["sampleRange"],True)
            self.marked.emit()
        else:
            self.drag = ("range",x,n)

    def drag_to(self,x):
        kind,origin,base = self.drag
        if kind=="pan":
            w,_ = frame(self.width(),self.height())
            width = base[1]-base[0]
            self.set_view(bounds(len(self.pcm),sum(base)/2+(origin-x)*width/w,width))
        elif kind=="handle" or abs(x-origin)>=2:
            end = self.at(x)
            if base!=end:
                self.select(sorted((base,end)))

    def mouseMoveEvent(self,event):
        x,y = self.pointer = event.position().toTuple()
        if self.drag:
            self.drag_to(x)
        elif self.hand:
            self.setCursor(Qt.OpenHandCursor)
        else:
            cursor = Qt.CrossCursor
            if self.edge(x) is not None:
                cursor = Qt.SizeHorCursor
            elif y<WORDS and self.word(x):
                cursor = Qt.PointingHandCursor
            self.setCursor(cursor)
        n = self.at(x)
        text = f"{timestamp(n,5)}   ·   sample {n:,}"
        _,mid = frame(self.width(),self.height())
        if y>=mid:
            hz = NYQUIST*max(0,1-(y-mid)/(self.height()-7-mid))**2
            text += f"   ·   {hz:,.0f} Hz"
        if self.hand:
            text += "   ·   Drag to pan."
        elif y<WORDS and self.word(x):
            text = self.word(x)["word"]+"   ·   Click to zoom to this estimated word"
        self.hover.emit(text)
        self.update()

    def mouseReleaseEvent(self,event):
        if self.drag:
            x = event.position().x()
            kind,origin,base = self.drag
            if kind=="range" and abs(x-origin)<2:
                self.seek.emit(base)
            else:
                self.drag_to(x)
                if kind!="pan" and self.span:
                    self.marked.emit()
            self.drag = None
            self.setCursor(Qt.OpenHandCursor if self.hand else Qt.CrossCursor)

    def leaveEvent(self,event):
        self.pointer = None
        self.hover.emit("")
        self.update()

    def wheelEvent(self,event):
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if delta:
            if event.modifiers() & Qt.ShiftModifier:
                self.shift((self.view[1]-self.view[0])*(.18 if delta<0 else -.18))
            else:
                self.zoom(.65 if delta>0 else 1/.65,self.at(event.position().x()))
        event.accept()

    def keyPressEvent(self,event):
        key = event.key()
        if event.modifiers() & Qt.ControlModifier:
            super().keyPressEvent(event)
            return
        if key in (Qt.Key_Plus,Qt.Key_Equal,Qt.Key_Minus):
            self.zoom(2 if key==Qt.Key_Minus else .5)
        elif key in (Qt.Key_Left,Qt.Key_Right):
            self.shift((self.view[1]-self.view[0])*(.2 if key==Qt.Key_Right else -.2))
        else:
            super().keyPressEvent(event)


class Boundary(QSpinBox):
    """Keep the single-sample buttons visible across Qt platform themes."""
    def paintEvent(self,event):
        super().paintEvent(event)
        option = QStyleOptionSpinBox()
        self.initStyleOption(option)
        painter = QPainter(self)
        try:
            for sub,mark in ((QStyle.SC_SpinBoxUp,"+"),(QStyle.SC_SpinBoxDown,"−")):
                box = self.style().subControlRect(QStyle.CC_SpinBox,option,sub,self)
                over = self.isEnabled() and self.underMouse() and box.contains(self.mapFromGlobal(self.cursor().pos()))
                painter.fillRect(box,QColor("#c4ddd0" if over else "#e4eee7"))
                painter.setPen(QColor("#1d594b" if self.isEnabled() else "#879994"))
                painter.drawText(box,Qt.AlignCenter,mark)
        finally:
            painter.end()


class ChartScroll(QScrollArea):
    def keyPressEvent(self,event):
        # Preserve the desk's Home and Ctrl+arrow transport shortcuts.
        if event.key() in (Qt.Key_Left,Qt.Key_Right,Qt.Key_Home):
            event.ignore()
        else:
            super().keyPressEvent(event)


class DetailPanel(QWidget):
    def __init__(self,desk):
        super().__init__()
        self.desk = desk
        self.plot = DetailPlot()
        main = QVBoxLayout(self)
        main.setContentsMargins(0,0,0,0)
        main.setSpacing(7)
        tools = QHBoxLayout()
        tools.setSpacing(5)
        main.addLayout(tools)
        tools.addWidget(label("Sound detail","heading"))
        self.phrases = Dropdown()
        self.phrases.setAccessibleName("Choose an occurrence")
        self.phrases.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.phrases.currentTextChanged.connect(self.phrases.setToolTip)
        self.phrases.activated.connect(lambda i:desk.attempt(lambda:desk.focus_phrase(i)))
        tools.addWidget(self.phrases,1)
        self.mode = Dropdown()
        for title,n in (("Voice · 10 ms",10),("Onsets · 4 ms",4),("Harmonics · 36 ms",36)):
            self.mode.addItem(title,n)
        self.mode.setToolTip("Spectrogram analysis window. Shorter windows show faster changes.")
        self.mode.currentIndexChanged.connect(self.switch_mode)
        tools.addWidget(self.mode)
        self.hand = button("Hand",lambda:self.plot.setFocus())
        self.hand.setIcon(icon("hand"))
        self.hand.setIconSize(QSize(18,18))
        self.hand.setCheckable(True)
        self.hand.setAccessibleName("Hand tool")
        self.hand.setToolTip("Hold Left Ctrl to pan temporarily. H toggles the hand tool.")
        self.hand_latched = self.hand_held = False
        self.hand.toggled.connect(self.switch_hand)
        tools.addWidget(self.hand)
        self.minus = button("−",lambda:self.plot.zoom(2))
        self.plus = button("+",lambda:self.plot.zoom(.5))
        self.minus.setToolTip("Zoom out")
        self.plus.setToolTip("Zoom in around the marked range")
        tools.addWidget(self.minus)
        tools.addWidget(self.plus)
        self.fit = button("Fit range",lambda:self.plot.select(self.plot.span,True))
        tools.addWidget(self.fit)
        tools.addWidget(button("Fit phrase",lambda:self.fit_phrase(self.phrases.currentIndex())))
        split = QSplitter(Qt.Vertical)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(7)
        split.setStyleSheet("QSplitter::handle {background:#f7f5ef} QSplitter::handle:hover {background:#b2cec1}")
        sound = QWidget()
        charts = QVBoxLayout(sound)
        charts.setContentsMargins(0,0,0,0)
        charts.setSpacing(0)
        charts.addWidget(self.plot,3)
        strip = QWidget()
        strip.setObjectName("more")
        strip.setAttribute(Qt.WA_StyledBackground,True)
        strip.setStyleSheet("#more {background:#112d2b} QToolButton {font: bold 14px 'Segoe UI'; "
                            "color:#a7cfc2; border:none; border-radius:4px; padding-bottom:5px} "
                            "QToolButton:hover, QToolButton:focus, QToolButton:checked {background:#275249;color:#f2f7e9}")
        bar = QHBoxLayout(strip)
        bar.setContentsMargins(0,0,0,0)
        self.more = QToolButton()
        self.more.setText("…")
        self.more.setFixedSize(48,17)
        self.more.setCursor(Qt.PointingHandCursor)
        self.more.setToolTip("Show intonation")
        self.more.setAccessibleName("Show or hide intonation")
        self.more.setCheckable(True)
        bar.addWidget(self.more,0,Qt.AlignCenter)
        charts.addWidget(strip)
        self.pitch = PitchPanel(self)
        charts.addWidget(self.pitch,2)
        self.more.toggled.connect(self.toggle_pitch)
        split.addWidget(sound)
        self.progressive = Progressive()
        self.progressive.marked.connect(lambda span:desk.attempt(lambda:desk.open_detail(span)))
        split.addWidget(self.progressive)
        split.setStretchFactor(0,1)
        split.setStretchFactor(1,0)
        split.handle(1).setToolTip("Drag to resize the progressive columns")
        self.scroll = ChartScroll()
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setWidget(split)
        self.scroll.setMinimumHeight(242)
        self.scroll.verticalScrollBar().rangeChanged.connect(self.reveal_pitch)
        main.addWidget(self.scroll,1)
        position = QHBoxLayout()
        main.addLayout(position)
        self.readout = label("","tag")
        self.readout.setMinimumWidth(295)
        position.addWidget(self.readout)
        position.addStretch()
        position.addWidget(label("Samples","sub"))
        self.edges = []
        for i,name in enumerate(("Start","End")):
            edit = Boundary()
            edit.setButtonSymbols(QSpinBox.PlusMinus)
            edit.setObjectName("boundary")
            edit.setKeyboardTracking(False)
            edit.setFixedWidth(108)
            edit.setAccelerated(True)
            edit.setAccessibleName(name+" sample")
            edit.setToolTip("Adjust by one sample with ↑ and ↓. End is exclusive.")
            edit.valueChanged.connect(lambda v,edge=i:self.adjust(edge,v))
            position.addWidget(label(name))
            position.addWidget(edit)
            self.edges.append(edit)
        actions = QHBoxLayout()
        main.addLayout(actions)
        self.play = RangeButton("playRange","Play range",lambda:desk.attempt(desk.toggle_range))
        self.repeat = RangeButton("repeatRange","Repeat range",lambda:desk.attempt(desk.repeat_range))
        self.repeat.setToolTip("Restart at the beginning of the marked range and play it once")
        self.context = button("With context",lambda:desk.attempt(lambda:desk.play_range(180)))
        self.context.setToolTip("Include 180 ms on each side")
        self.loop = QCheckBox("Loop range")
        self.loop.setToolTip("Repeat the next range audition until paused")
        self.loop.toggled.connect(lambda active:desk.stop_repeat() if not active and not desk.whole else None)
        self.clear = button("Clear range",lambda:desk.attempt(desk.clear_range))
        self.copy = button("Copy reference",lambda:desk.attempt(desk.copy_range))
        self.export = button("Export clip",lambda:desk.attempt(desk.export_range))
        for item in (self.play,self.repeat,self.context,self.loop,self.clear):
            actions.addWidget(item)
        actions.addStretch()
        actions.addWidget(self.copy)
        actions.addWidget(self.export)
        note_row = QHBoxLayout()
        main.addLayout(note_row)
        self.note = QPlainTextEdit()
        self.note.setFixedHeight(56)
        self.note.setPlaceholderText("Describe what sounds wrong in the marked range…")
        self.note.textChanged.connect(self.enable_save)
        self.note.installEventFilter(desk)
        note_row.addWidget(self.note,1)
        self.save = button("Save range note",lambda:desk.attempt(desk.submit_range),True)
        note_row.addWidget(self.save)
        self.plot.changed.connect(self.update_controls)
        self.plot.marked.connect(lambda:desk.attempt(self.align_selection))
        self.plot.seek.connect(lambda n:desk.attempt(lambda:desk.seek(n)))
        self.plot.moving.connect(lambda:desk.attempt(desk.pause))
        self.plot.hover.connect(self.hover)

    @property
    def hint(self):
        if self.hand_held and not self.hand_latched:
            return "Drag to pan. Release Left Ctrl to select again."
        if self.plot.hand:
            return "Hand tool on. Drag to pan, scroll to zoom. Press Esc to select again."
        return "Drag to mark a sound. Hold Left Ctrl to pan. H toggles the hand tool."

    def toggle_pitch(self,show):
        self.more.setToolTip("Hide intonation" if show else "Show intonation")
        self.pitch.setVisible(show)
        self.plot.setFocus()
        self.compact()
        self.pitch.sync()
        if show:
            QTimer.singleShot(0,self.reveal_pitch)
        else:
            self.scroll.verticalScrollBar().setValue(0)

    def compact(self):
        tight = self.more.isChecked() and self.height()<730
        self.layout().setSpacing(4 if tight else 7)
        self.plot.setMinimumHeight(145 if tight else 156)
        self.progressive.setMinimumHeight(76 if tight else 85)
        self.pitch.graph.setMinimumHeight(177 if tight else 202)
        self.note.setFixedHeight(44 if tight else 56)

    def reveal_pitch(self,*_):
        if self.more.isChecked():
            self.scroll.ensureWidgetVisible(self.pitch,0,2)

    def switch_hand(self,active):
        self.hand_latched = active
        self.update_hand()

    def hold_hand(self,active):
        if self.hand_held!=active:
            self.hand_held = active
            self.update_hand()

    def update_hand(self):
        active = self.hand_latched or self.hand_held
        with QSignalBlocker(self.hand):
            self.hand.setChecked(active)
        self.plot.set_hand(active)
        self.hover("")

    def showEvent(self,event):
        super().showEvent(event)
        QApplication.instance().installEventFilter(self)

    def hideEvent(self,event):
        QApplication.instance().removeEventFilter(self)
        self.hold_hand(False)
        super().hideEvent(event)

    def eventFilter(self,obj,event):
        # Observe the modifier without consuming Ctrl shortcuts. Focus may
        # move from another control to the plot between press and release.
        kind = event.type()
        if kind in (QEvent.KeyPress,QEvent.KeyRelease) and left_control(event):
            if kind==QEvent.KeyRelease:
                self.hold_hand(False)
            elif isinstance(obj,QWidget) and obj.window() is self.window():
                self.hold_hand(True)
        elif kind==QEvent.WindowDeactivate and obj is self.window():
            self.hold_hand(False)
        return super().eventFilter(obj,event)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.hand.setText("Hand" if event.size().width()>=930 else "")
        self.compact()

    def hover(self,text):
        if self.desk.in_detail():
            self.desk.notice.setText(text or self.hint)

    def switch_mode(self):
        self.plot.window = self.mode.currentData()
        self.plot.cache = None
        self.plot.update()

    def load(self,info,pcm,words):
        self.progressive.load(info,words)
        self.pitch.load()
        with QSignalBlocker(self.phrases):
            self.phrases.clear()
            for i,c in enumerate(info["cues"]):
                self.phrases.addItem(f'{i+1:02}    '+" ".join(c["roman"].split())[:95])
        self.phrases.setToolTip(self.phrases.currentText())
        self.plot.load(pcm,words)
        self.update_controls()

    def fit_phrase(self,i):
        self.phrases.setCurrentIndex(i)
        a,b = self.desk.info["cues"][i]["sampleRange"]
        self.plot.set_view(bounds(len(self.plot.pcm),(a+b)/2,b-a+round(.11*RATE)),follow_phrases=True)

    def enable_save(self):
        self.save.setEnabled(bool(self.plot.span and self.note.toPlainText().strip()))

    def align_selection(self):
        start = self.plot.span[0]
        self.phrases.setCurrentIndex(cue_at(self.desk.info,start,self.plot.span))
        self.desk.seek(start)

    def adjust(self,index,n):
        if self.plot.span:
            self.desk.attempt(self.desk.pause)
            span = list(self.plot.span)
            span[index] = n
            self.plot.select(span,not self.plot.view[0]<=n<=self.plot.view[1])
            self.desk.attempt(self.align_selection)

    def range_active(self,active):
        if active:
            self.play.show_action("pauseRange","Pause range")
        else:
            self.play.show_action("playRange","Play range")

    def update_controls(self):
        span = self.plot.span
        self.plus.setEnabled(self.plot.view[1]-self.plot.view[0]>MIN_VIEW)
        self.minus.setEnabled(self.plot.view!=[0,len(self.plot.pcm)])
        self.readout.setText(f"{interval(span)}   ·   {duration(span)}"
                             if span else "Drag across either plot to select a range")
        for item in (self.context,self.play,self.repeat,self.fit,self.clear,self.copy,self.export,self.loop):
            item.setEnabled(bool(span))
        for i,edit in enumerate(self.edges):
            edit.blockSignals(True)
            if span:
                edit.setRange(span[0]+1 if i else 0,len(self.plot.pcm) if i else span[1]-1)
                edit.setValue(span[i])
            else:
                edit.setRange(0,0)
            edit.setEnabled(bool(span))
            edit.blockSignals(False)
        self.enable_save()
