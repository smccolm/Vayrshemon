"""Transport shared by the listening and sound detail views."""
from functools import lru_cache

from PySide6.QtCore import Qt, QSize, QSignalBlocker, QTimer
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QSlider, QSpinBox, QToolButton, QWidget

from ..voice import RATE
from .ranges import chapter_clock, timestamp
from .widgets import label

# Local vector shapes keep the same familiar symbols at different display scales.
RANGE_BARS = 'M8 10h2.2v18H8z M27.8 10H30v18h-2.2z '
SYMBOLS = {
    "previous": 'M5 4h2.5v16H5z M19 4v16L8 12z',
    "next": 'M16.5 4H19v16h-2.5z M5 4l11 8-11 8z',
    "play": 'M6 3.5v17L20 12z',
    "pause": 'M5 4h5v16H5z M14 4h5v16h-5z',
    "stop": 'M5 5h14v14H5z',
    "playRange": RANGE_BARS + 'M14 10.5v17L25.7 19z',
    "pauseRange": RANGE_BARS + 'M13.5 11h4v16h-4z M20.5 11h4v16h-4z',
    "repeatRange": 'M6 10h2.2v18H6z M29.8 10H32v18h-2.2z',
    "speaker": 'M2 9h4l6-5v16l-6-5H2z',
}
LINES = {
    "library": "M3 4h4v16H3zM10 4h3v16h-3zM16 5l3-1 3 15-3 1z",
    "flag": "M5 21V4Q8 2 12 4T20 4V14Q16 16 12 14T5 14",
    "bookmark": "M5 21V4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v17l-7-4zM9 10h6m-3-3v6",
    "saved": "M5 21V4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v17l-7-4zM9 10l2 2 4-4",
    "hand": ('M7 12V5a1.7 1.7 0 0 1 3.4 0v5V3.5a1.7 1.7 0 0 1 3.4 0V10'
             'V5a1.7 1.7 0 0 1 3.4 0v6-4a1.7 1.7 0 0 1 3.4 0v7'
             'c0 5-3 8-7.5 8-3 0-5-1.5-6.5-4L3 12.5c-1.1-1.8 1-3.4 2.5-2L7 12z'),
    "repeat": 'M3 11V9a4 4 0 0 1 4-4h13m-3-3 3 3-3 3M21 13v2a4 4 0 0 1-4 4H4m3 3-3-3 3-3',
    "replay": 'M4 4v6h6M4.5 9a8 8 0 1 1 0 6',
    "repeatRange": 'M12 11.5v5.4h5.4 M12.4 16.5a7.1 7.1 0 1 1 .3 5.7',
    "volume": 'M15 8a6 6 0 0 1 0 8 M18 5a10 10 0 0 1 0 14',
    "low": 'M15 8a6 6 0 0 1 0 8',
    "muted": 'M16 9l6 6m0-6-6 6',
}


@lru_cache(maxsize=16)
def icon(name):
    # The range icons include the full 38 px button so the captions share a baseline.
    size = 38 if name.endswith("Range") else 24
    disc = name in ("playRange","pauseRange")
    color = "#ffffff" if disc or name in ("play","pause") else "#204c42"
    body = '<circle cx="19" cy="19" r="19" fill="#1d594b"/>' if disc else ""
    if name=="ellipsis":
        body = "".join(f'<circle cx="{x}" cy="12" r="1.7" fill="{color}"/>' for x in (4,12,20))
    shape = "speaker" if name in ("volume","low","muted") else name
    if shape in SYMBOLS:
        body += f'<path fill="{color}" d="{SYMBOLS[shape]}"/>'
    if name in LINES:
        body += (f'<path fill="none" stroke="{color}" stroke-width="2" '
                 f'stroke-linecap="round" stroke-linejoin="round" d="{LINES[name]}"/>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}">{body}</svg>'
    pix = QPixmap(3*size,3*size)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    return QIcon(pix)


def describe(widget, name, title):
    widget.setIcon(icon(name))
    widget.setToolTip(title)
    widget.setAccessibleName(title)


class RangeButton(QToolButton):
    """The icon and its caption form a single keyboard-accessible target."""
    def __init__(self,name,title,action):
        super().__init__()
        self.setObjectName(name)
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.setFocusPolicy(Qt.TabFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setIconSize(QSize(38,38))
        self.setStyleSheet("QToolButton { font: 600 9pt 'Segoe UI'; color:#204c42 }"
                           "QToolButton:disabled { color:#788984 }")
        self.setFixedSize(max(94,self.fontMetrics().horizontalAdvance(title)+14),58)
        self.show_action(name,title)
        self.clicked.connect(lambda:action())

    def show_action(self,name,title):
        if self.text()!=title:
            describe(self,name,title)
            self.setText(title)


class Slider(QSlider):
    """A click or drag anywhere along the track sets the absolute position."""
    def __init__(self, name):
        super().__init__(Qt.Horizontal)
        self.setAccessibleName(name)
        self.setToolTip(name)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(26)

    def jump(self,event):
        fraction = (event.position().x()-7)/max(1,self.width()-14)
        self.setSliderPosition(self.minimum()+round(max(0,min(1,fraction))*(self.maximum()-self.minimum())))

    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.setSliderDown(True)
            self.jump(event)
            event.accept()

    def mouseMoveEvent(self,event):
        if self.isSliderDown():
            self.jump(event)

    def mouseReleaseEvent(self,event):
        if event.button()==Qt.LeftButton and self.isSliderDown():
            self.jump(event)
            self.setSliderDown(False)
            event.accept()


class SpeedPercent(QSpinBox):
    def __init__(self):
        super().__init__()
        self.setObjectName("speedPercent")
        self.setAccessibleName("Playback speed in percent")
        self.setToolTip("Enter 5–100%. Press Enter to apply.")
        self.setRange(5,100)
        self.setSuffix("%")
        self.setButtonSymbols(QSpinBox.NoButtons)
        self.setAlignment(Qt.AlignCenter)
        self.setFixedWidth(61)
        self.setKeyboardTracking(False)

    def focusInEvent(self,event):
        super().focusInEvent(event)
        if event.reason()==Qt.MouseFocusReason:
            # Select the digits after the first click positions the cursor.
            QTimer.singleShot(0,self,self.selectAll)


class MediaBar(QWidget):
    def __init__(self,desk,step_by=None):
        super().__init__()
        self.desk = desk
        self._resume = False
        self._active = None
        self._last_volume = 100
        self.chapter = step_by is not None
        if self.chapter:
            stack = QVBoxLayout(self)
            stack.setContentsMargins(0,0,0,0)
            row, timeline = QHBoxLayout(), QHBoxLayout()
            stack.addLayout(row)
            stack.addLayout(timeline)
        else:
            row = timeline = QHBoxLayout(self)
        row.setContentsMargins(0,0,0,0)
        row.setSpacing(4)

        def tool(name,title,action,checkable=False):
            b = QToolButton()
            b.setObjectName(name)
            b.setCheckable(checkable)
            b.setFocusPolicy(Qt.TabFocus)
            b.setCursor(Qt.PointingHandCursor)
            side = 38 if name=="play" else 32
            b.setFixedSize(side,side)
            b.setIconSize(QSize(21,21))
            describe(b,name,title)
            b.clicked.connect(lambda:desk.attempt(action))
            row.addWidget(b)
            return b

        self.previous = tool("previous","Previous phrase",lambda:desk.skip(-1))
        self.toggle = tool("play","Play",desk.play)
        self.next = tool("next","Next phrase",lambda:desk.skip(1))
        self.stop = tool("stop","Stop and return to start",desk.stop)
        self.replay = tool("replay","Replay current phrase",desk.replay_current)
        self.repeat = tool("repeat","Repeat recording",desk.repeat_changed,True)
        row.addSpacing(7)
        if self.chapter:
            row.addSpacing(12)
            row.addWidget(label("Step by","sub"))
            row.addWidget(step_by)
            row.addStretch()
        else:
            self.elapsed = label("0:00.000","elapsed")
            timeline.addWidget(self.elapsed)
            timeline.addSpacing(3)
        self.seek = Slider("Seek in chapter" if self.chapter else "Seek in recording")
        self.seek.setSingleStep(RATE//10)
        self.seek.setPageStep(RATE)
        self.seek.setMinimumWidth(100)
        self.seek.sliderPressed.connect(lambda:desk.attempt(self.begin_seek))
        self.seek.valueChanged.connect(lambda n:desk.attempt(lambda:self.seek_changed(n)))
        self.seek.sliderReleased.connect(lambda:desk.attempt(self.end_seek))
        timeline.addWidget(self.seek,1)
        timeline.addSpacing(3)
        if self.chapter:
            self.clock = label("")
            self.clock.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.clock.setAccessibleDescription("Elapsed time and duration of the current chapter")
            timeline.addWidget(self.clock)
        else:
            self.total = label("0:00.000")
            timeline.addWidget(self.total)
        row.addSpacing(10)
        row.addWidget(label("Speed","sub"))
        self.speed_percent = SpeedPercent()
        self.speed_percent.lineEdit().returnPressed.connect(self.setFocus)
        self.speed = Slider("Playback speed")
        self.speed.setRange(5,100)
        self.speed.setSingleStep(1)
        self.speed.setPageStep(5)
        self.speed.setFixedWidth(124)
        self.speed.setFocusPolicy(Qt.TabFocus)
        for control in (self.speed_percent,self.speed):
            control.valueChanged.connect(self.set_speed)
            row.addWidget(control)
        self.set_speed(desk.out.speed_percent)
        row.addSpacing(8)
        self.mute = tool("volume","Mute",self.toggle_mute)
        self.volume = Slider("Playback volume")
        self.volume.setRange(0,100)
        self.volume.setSingleStep(1)
        self.volume.setPageStep(10)
        self.volume.setFixedWidth(105)
        self.volume.valueChanged.connect(lambda v:desk.attempt(lambda:self.set_mix(v,False)))
        row.addWidget(self.volume)
        self.percent = label("")
        self.percent.setFixedWidth(self.percent.fontMetrics().horizontalAdvance("100%")+3)
        self.percent.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        row.addWidget(self.percent)
        self.set_mix(desk.out.volume,desk.out.muted)
        self.active(False)

    def load(self,samples):
        self._resume = False
        with QSignalBlocker(self.seek):
            self.seek.setSliderDown(False)
            self.seek.setRange(0,samples)
        if self.chapter:
            # Reserve both times before playback so the track never moves as digits change.
            self.clock.ensurePolished()
            self.clock.setText(chapter_clock(0,samples))
            metrics = self.clock.fontMetrics()
            widest = max("0123456789",key=metrics.horizontalAdvance)
            pattern = "".join(widest if c.isdigit() else c for c in self.clock.text())
            self.clock.setFixedWidth(metrics.horizontalAdvance(pattern)+3)
        else:
            self.total.setText(timestamp(samples))
        self.active(False)

    def active(self,playing):
        if self._active!=playing:
            self._active = playing
            describe(self.toggle,"pause" if playing else "play","Pause" if playing else "Play")

    def position(self,n,index):
        if not self.seek.isSliderDown():
            with QSignalBlocker(self.seek):
                self.seek.setValue(n)
        if self.chapter:
            self.clock.setText(chapter_clock(n,self.seek.maximum()))
        else:
            self.elapsed.setText(timestamp(n))
            self.next.setEnabled(index+1<len(self.desk.info["cues"]))

    def begin_seek(self):
        self._resume = bool(self.desk.out.playing or self.desk.repeat)
        self.desk.pause()

    def seek_changed(self,n):
        if self.seek.isSliderDown():
            # Preview the position without reopening the device at every pixel.
            self.desk.seek(n)
        else:
            self.desk.scrub(n)

    def end_seek(self):
        resume,self._resume = self._resume,False
        self.desk.scrub(self.seek.value(),resume)

    def toggle_mute(self):
        out = self.desk.out
        if out.muted or out.volume==0:
            self.set_mix(out.volume or self._last_volume,False)
        else:
            self.set_mix(out.volume,True)

    def set_speed(self,percent):
        self.desk.out.set_speed(percent)
        with QSignalBlocker(self.speed), QSignalBlocker(self.speed_percent):
            self.speed.setValue(percent)
            self.speed_percent.setValue(percent)

    def set_mix(self,volume,muted):
        self.desk.out.set_mix(volume,muted)
        if volume:
            self._last_volume = volume
        level = 0 if muted else volume
        with QSignalBlocker(self.volume):
            self.volume.setValue(level)
        self.percent.setText(f"{level}%")
        describe(self.mute,"muted" if not level else "low" if level<50 else "volume",
                 "Unmute" if not level else "Mute")
