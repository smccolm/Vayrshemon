"""The author's listening desk. Rendering and interpretation run off the UI thread."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

from PySide6.QtCore import Qt, QTimer, QEvent
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QApplication, QAbstractSpinBox, QFileDialog, QHBoxLayout, QListWidget,
    QMessageBox, QPlainTextEdit, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from ..native import ROOT, open_book, require
from ..voice import RATE
from .api import Engine, source
from .columns import pair
from .composition import select
from .controls import MediaBar
from .detail import DetailPanel
from .ranges import bounds, checked_span, cue_at, guides, interval, reference, duration
from .playback import Output
from .shortcut import APP_ID, APP_NAME, ICON_PATH
from .transport import PlayerPipe
from .widgets import STYLE, Selection, Dropdown, button, clock, label


def create_application():
    # The launcher uses pythonw.exe. Give the listener its own taskbar group
    # before Qt can create any native windows, including startup dialogs.
    if sys.platform=="win32":
        import ctypes
        identify = ctypes.WinDLL("shell32",winmode=0x800).SetCurrentProcessExplicitAppUserModelID
        identify.argtypes = [ctypes.c_wchar_p]
        identify.restype = ctypes.c_long
        result = identify(APP_ID)
        if result<0:
            raise OSError(f"Speech Engine taskbar identity failed (0x{result & 0xffffffff:08X})")
    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    return app


def short(text, n=78):
    s = " ".join(text.split())
    return s if len(s)<=n else s[:n-1]+"…"


def combo():
    box = Dropdown()
    box.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
    box.setMinimumContentsLength(8)
    return box


class Desk(QWidget):
    def __init__(self,engine,output=None):
        super().__init__()
        self.engine = engine
        self.out = output or Output()
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.job = self.anchor = self.issue = self.info = None
        self.repeat = None
        self.paused_segment = None
        self.paused_clip = None
        self.clip = None
        self.playing_mark = None
        self.whole = False
        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(lambda:self.attempt(self.continue_loop))
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        available = self.screen().availableGeometry()
        self.resize(min(1150,available.width()-24),min(858,available.height()-48))
        self.setMinimumSize(910,665)
        self.setStyleSheet(STYLE)
        self.layout_desk()
        self.load("door-welcome")
        self.refresh()
        self.open_detail()
        self.timer = QTimer(self)
        self.timer.timeout.connect(lambda:self.attempt(self.tick))
        self.timer.start(45)
        self.pipe = None
        try:
            self.pipe = PlayerPipe(engine.store.folder,self.control)
        except (OSError,ValueError):
            self.notice.setText("The private player connection is unavailable. You can still listen and review locally.")

    def layout_desk(self):
        main = QVBoxLayout(self)
        main.setContentsMargins(22,10,22,12)
        main.setSpacing(8)
        header = QHBoxLayout()
        main.addLayout(header)
        header.addWidget(label("Speech Engine","wordmark"))
        header.addSpacing(6)
        header.addWidget(label("V A Y R S H E M O N","sub"))
        header.addStretch()
        self.switch = button("Sound detail",lambda:self.attempt(self.toggle_detail))
        header.addWidget(self.switch)
        header.addWidget(button("Open .vay…",lambda:self.attempt(self.choose),True))
        header.addWidget(button("Export WAV",lambda:self.attempt(self.export)))
        header.addWidget(button("Refresh",lambda:self.attempt(self.refresh)))
        row = QHBoxLayout()
        main.addLayout(row)
        row.addWidget(label("RECORDING","sub"))
        self.takes = combo()
        self.takes.activated.connect(lambda:self.attempt(lambda:self.load(self.takes.currentData())))
        row.addWidget(self.takes,1)
        self.meta = label("")
        row.addWidget(self.meta)
        row.addWidget(label("·"))
        self.place = label("")
        self.place.setMaximumWidth(222)
        row.addWidget(self.place)
        self.media = MediaBar(self)
        main.addWidget(self.media)
        self.pages = QStackedWidget()
        main.addWidget(self.pages,1)
        self.overview = QWidget()
        self.pages.addWidget(self.overview)
        body = QHBoxLayout(self.overview)
        body.setContentsMargins(0,0,0,0)
        body.setSpacing(22)
        left,right = QVBoxLayout(),QVBoxLayout()
        body.addLayout(left,11)
        body.addLayout(right,10)
        left.addWidget(label("Passages","heading"))
        self.lines = QListWidget()
        self.lines.setWordWrap(True)
        self.lines.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.lines.itemClicked.connect(lambda row:self.attempt(lambda:self.replay(self.lines.row(row))))
        left.addWidget(self.lines,1)
        left.addWidget(label("Click a phrase to hear it. Use Sound detail to mark a sound."))
        right.addWidget(label("What did you hear?","heading"))
        self.target = label("","tag")
        right.addWidget(self.target)
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText("Try “She rushes this line” or describe a sound, a feeling or a word.")
        self.note.setMinimumHeight(70)
        self.note.setMaximumHeight(104)
        self.note.installEventFilter(self)
        self.note.textChanged.connect(self.note_changed)
        right.addWidget(self.note)
        report = QHBoxLayout()
        self.save = button("Save and try a repair",lambda:self.attempt(self.submit),True)
        self.save.setEnabled(False)
        report.addWidget(self.save,1)
        report.addWidget(button("Clear",self.note.clear))
        right.addLayout(report)
        right.addSpacing(5)
        notes = QHBoxLayout()
        notes.addWidget(label("Listening notes","heading"))
        notes.addStretch()
        self.locate = button("Show range",lambda:self.attempt(self.select_issue))
        self.locate.hide()
        notes.addWidget(self.locate)
        right.addLayout(notes)
        self.reports = combo()
        self.reports.activated.connect(lambda:self.attempt(self.select_issue))
        right.addWidget(self.reports)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setMinimumHeight(64)
        self.detail.setMaximumHeight(105)
        self.detail.setPlainText("Notes stay with the recording, time and passage. You choose which revisions to keep.")
        right.addWidget(self.detail)
        pair = QHBoxLayout()
        right.addLayout(pair)
        self.a = button("A   Original",lambda:self.attempt(lambda:self.compare("take")))
        self.b = button("B   Revision",lambda:self.attempt(lambda:self.compare("candidate")))
        self.keep = button("Keep B",lambda:self.attempt(lambda:self.decide("keep")),True)
        self.dismiss = button("Decline",lambda:self.attempt(self.dismiss_issue))
        for b in (self.a,self.b,self.keep,self.dismiss):
            pair.addWidget(b)
        self.precision = DetailPanel(self)
        self.pages.addWidget(self.precision)
        self.notice = label(self.precision.hint,"notice")
        self.notice.setWordWrap(True)
        self.notice.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bottom = QHBoxLayout()
        main.addLayout(bottom)
        bottom.addWidget(self.notice,1)
        self.word_a = button("A   Original",lambda:self.attempt(lambda:self.compare("take")))
        self.word_b = button("B   Revision",lambda:self.attempt(lambda:self.compare("candidate")),True)
        bottom.addWidget(self.word_a)
        bottom.addWidget(self.word_b)
        self.precision.plot.changed.connect(self.word_buttons)
        self.pages.currentChanged.connect(self.word_buttons)

    def word_buttons(self):
        item = self.issue or {}
        change = item.get("change",{})
        show = self.in_detail() and change.get("scope") in ("word","range") and self.info["take"] in (
            item["take"],item["candidate"])
        if show:
            a,b = self.comparison_span(item)
            left,right = self.precision.plot.view
            show = left<b and a<right
            word = short(change["measurements"].get("word","Marked sound"),15).replace("&","&&")
            self.word_a.setText(f"A   {word}")
            self.word_b.setText(f"B   {word}")
            self.word_a.setToolTip("Hear the original with context")
            self.word_b.setToolTip("Hear the revision with the same context")
        self.word_a.setVisible(show)
        self.word_b.setVisible(show)

    def attempt(self,fn):
        try:
            fn()
        except Exception as exc:
            self.stop_repeat()
            self.out.close()
            self.notice.setText(short(str(exc),210))
            if self.info:
                self.takes.setCurrentIndex(self.takes.findData(self.info["take"]))

    def background(self, text, fn, done):
        require(not self.job,"Wait for the current job")
        self.pause()
        self.notice.setText(text)
        self.job = self.pool.submit(fn),done
        self.setEnabled(False)

    def tick(self):
        if self.job:
            future,done = self.job
            if future.done():
                self.job = None
                self.setEnabled(True)
                done(future.result())
            return
        n = self.out.position()
        if self.repeat and not self.out.playing and not self.delay.isActive():
            self.delay.start(160)
        playing = bool(self.out.playing or self.repeat)
        self.media.active(playing)
        self.precision.range_active(playing and self.playing_mark is not None
                                    and self.playing_mark==self.precision.plot.span)
        if n!=self.precision.plot.playhead:
            self.show_position(n)
            if self.whole and self.out.playing:
                self.follow_playback()

    def follow_playback(self):
        """Only Fit phrase lets the playhead change the visible interval."""
        plot = self.precision.plot
        if not self.in_detail() or plot.span or not plot.follow_phrases or plot.drag:
            return
        i = self.index()
        if i!=self.precision.phrases.currentIndex():
            self.precision.fit_phrase(i)

    def index(self):
        span = self.precision.plot.span if self.in_detail() else None
        if self.out.playing or self.repeat or self.paused_segment:
            span = None if self.whole else self.playing_mark or (self.out.start,self.out.end)
        return cue_at(self.info,self.out.cursor,span)

    def show_position(self,n):
        self.precision.plot.playhead = n
        self.precision.plot.update()
        self.precision.pitch.graph.update()
        i = self.index()
        if self.playing_mark and self.in_detail() and self.precision.phrases.currentIndex()!=i:
            self.precision.phrases.setCurrentIndex(i)
        self.precision.progressive.follow(i,n)
        self.media.position(n,i)
        if self.lines.currentRow()!=i:
            self.lines.setCurrentRow(i)
        cue = self.info["cues"][i]
        location = f'Native p. {cue["unitSpans"][0]["page"]}    ·    {cue["unit"]}'
        self.place.setToolTip(location)
        self.place.setText(self.place.fontMetrics().elidedText(location,Qt.ElideRight,self.place.maximumWidth()))
        if self.anchor is None:
            self.target.setText(f"Phrase {i+1}   ·   {clock(n)}")

    def stop_repeat(self):
        self.delay.stop()
        self.repeat = None

    def pause(self,remember=False):
        active = self.out.playing or self.repeat is not None
        if remember and active:
            self.paused_segment = None if self.whole else (self.out.end,self.repeat)
        elif not remember:
            self.paused_segment = None
            self.playing_mark = None
        self.stop_repeat()
        self.out.pause()
        self.paused_clip = self.clip if remember and active else None
        self.clip = None
        self.media.active(False)
        self.precision.range_active(False)
        self.show_position(self.out.cursor)

    def stop(self):
        self.pause()
        self.seek(0)
        self.follow_playback()

    def skip(self,step):
        i = self.index()+step
        if i>=len(self.info["cues"]):
            return
        self.scrub(self.info["cues"][i]["sampleRange"][0] if i>=0 else 0)

    def scrub(self,n,resume=None):
        require(type(n) is int and 0<=n<=len(self.out.pcm),"Time outside recording")
        if resume is None:
            resume = bool(self.out.playing or self.repeat)
        self.pause()
        self.seek(n)
        if self.in_detail():
            i = self.index()
            plot = self.precision.plot
            if plot.span or not plot.follow_phrases:
                self.precision.phrases.setCurrentIndex(i)
                if not plot.view[0]<=n<plot.view[1]:
                    plot.set_view(bounds(len(plot.pcm),n,plot.view[1]-plot.view[0]))
            else:
                self.precision.fit_phrase(i)
        if resume and n<len(self.out.pcm):
            self.play()

    def replay_current(self):
        self.replay(self.precision.phrases.currentIndex() if self.in_detail() else self.index())

    def repeat_changed(self):
        if self.whole:
            self.stop_repeat()
            if self.media.repeat.isChecked() and self.out.playing:
                self.repeat = (0,len(self.out.pcm))

    def continue_loop(self):
        if self.repeat:
            self.out.play(*self.repeat)
            self.show_position(self.out.cursor)
            if self.whole:
                self.follow_playback()

    def play(self,start=None,end=None,*,marked=False,clip=None):
        if start is None and (self.out.playing or self.repeat):
            self.pause(True)
        else:
            self.stop_repeat()
            saved,self.paused_segment = self.paused_segment,None
            replay = None
            if start is None and saved and saved[0] is not None:
                limit,area = saved
                if self.out.cursor<limit:
                    end,replay = limit,area
                    if self.paused_clip is not None:
                        clip = self.paused_clip[-(limit-self.out.cursor):]
                elif area:
                    start,end = area
                    replay = area
                elif self.playing_mark:
                    # The device reached the last sample just as Pause was pressed.
                    start,end = self.playing_mark
            else:
                self.playing_mark = [start,end] if marked else None
            if start is None and self.out.cursor==len(self.out.pcm):
                start = 0
            self.paused_clip = None
            self.clip = clip
            if clip is None:
                self.out.play(start,end)
            else:
                self.out.play(start,end,clip=clip)
            self.whole = end is None
            if self.whole and self.media.repeat.isChecked():
                self.repeat = (0,len(self.out.pcm))
            elif replay and self.precision.loop.isChecked():
                self.repeat = replay
        self.show_position(self.out.cursor)
        self.tick()

    def seek(self,n):
        self.clip = self.paused_clip = None
        self.paused_segment = None
        self.playing_mark = None
        self.stop_repeat()
        self.out.seek(n)
        self.show_position(n)

    def replay(self,i,context=False):
        cues = self.info["cues"]
        if not self.in_detail() and not self.precision.note.toPlainText().strip():
            self.precision.plot.select(None)
        a,b = cues[i]["sampleRange"]
        if context and i+1<len(cues):
            b = cues[i+1]["sampleRange"][1]
        elif context:
            b = len(self.out.pcm)
        self.play(max(0,a-RATE//12),b)

    def in_detail(self):
        return self.pages.currentWidget() is self.precision

    def navigate(self,n):
        if self.in_detail():
            self.pause()
            plot = self.precision.plot
            i = cue_at(self.info,n,plot.span)
            self.precision.phrases.setCurrentIndex(i)
            width = plot.view[1]-plot.view[0]
            plot.set_view(bounds(len(plot.pcm),n,width))
        elif not self.precision.note.toPlainText().strip():
            self.precision.plot.select(None)
        self.seek(n)

    def focus_phrase(self,i):
        require(type(i) is int and 0<=i<len(self.info["cues"]),"Invalid phrase")
        require(not self.precision.note.toPlainText().strip(),"Save or clear your range note before changing phrases.")
        self.pause()
        self.precision.plot.select(None)
        self.precision.fit_phrase(i)
        self.seek(self.info["cues"][i]["sampleRange"][0])

    def open_detail(self,span=None,view=None,window=None,phrase=None):
        plot = self.precision.plot
        size = len(plot.pcm)
        if span is not None:
            span = checked_span(span,size)
        if view is not None:
            view = checked_span(view,size)
        if window is not None:
            require(type(window) is int and self.precision.mode.findData(window)>=0,"Invalid analysis window")
            self.precision.mode.setCurrentIndex(self.precision.mode.findData(window))
        self.pause()
        self.pages.setCurrentWidget(self.precision)
        self.switch.setText("Passages && notes")
        if span is not None:
            self.precision.phrases.setCurrentIndex(cue_at(self.info,span[0],span))
            plot.select(span,fit=view is None)
            self.seek(span[0])
        elif phrase is not None:
            self.focus_phrase(phrase)
        elif not view and plot.follow_phrases:
            if plot.span:
                plot.select(plot.span,True)
            else:
                self.precision.fit_phrase(self.index())
        if view:
            if not span:
                self.precision.phrases.setCurrentIndex(cue_at(self.info,sum(view)//2))
            plot.set_view(view)
        self.notice.setText(self.precision.hint)
        self.show_position(self.out.cursor)
        plot.setFocus()

    def passages(self):
        self.pages.setCurrentWidget(self.overview)
        self.pause()
        self.switch.setText("Sound detail")
        self.notice.setText("The range draft is still in Sound detail." if self.precision.note.toPlainText().strip()
                            else "Choose a phrase to listen, or open Sound detail to mark a sound.")

    def toggle_detail(self):
        if self.in_detail():
            self.passages()
        else:
            self.open_detail()

    def clear_range(self):
        self.precision.plot.select(None)
        self.pause()

    def toggle_range(self):
        if self.playing_mark==self.precision.plot.span and (
                self.out.playing or self.repeat or self.paused_segment):
            self.play()
        else:
            self.play_range()

    def repeat_range(self):
        """Start one fresh pass, cancelling any pending loop without changing its switch."""
        self.play_range(repeat=False)

    def play_range(self,context=0,repeat=None):
        a,b = checked_span(self.precision.plot.span,len(self.out.pcm))
        require(type(context) is int and 0<=context<=2000,"Invalid context")
        margin = round(context*RATE/1000)
        area = (max(0,a-margin),min(len(self.out.pcm),b+margin))
        self.play(*area,marked=context==0)
        loop = self.precision.loop.isChecked() if repeat is None else repeat
        if loop:
            self.repeat = area

    def copy_range(self):
        QApplication.clipboard().setText(reference(self.info,self.precision.plot.span))
        self.notice.setText("Copied the recording ID, exact sample range, time and audio fingerprint.")

    def range_args(self):
        plot = self.precision.plot
        span = plot.span
        require(span,"Mark a sound first")
        args = dict(take=self.info["take"],sampleRange=span,windowMs=plot.window,
                    expectedAudio=self.info["audioSha256"])
        if plot.view[0]<=span[0] and span[1]<=plot.view[1]:
            args["viewRange"] = plot.view
        return args

    def export_range(self):
        result = self.engine.call("detail",dict(self.range_args(),export=True))
        self.notice.setText("Saved the clip, context, spectrogram and timing record with "+result["files"]["wav"])

    def submit_range(self):
        self.pause()
        item = self.engine.call("report",dict(self.range_args(),note=self.precision.note.toPlainText()))
        self.precision.note.clear()
        self.refresh(item["issue"])
        self.notice.setText("Range note saved. Mark another sound here, or open Passages & notes to review it.")

    def check_draft(self):
        require(not self.precision.note.toPlainText().strip(),"Save or clear the text of your range note in Sound detail first.")

    def load(self,key):
        self.check_draft()
        self.clip = self.paused_clip = None
        self.stop_repeat()
        self.paused_segment = None
        self.playing_mark = None
        self.precision.range_active(False)
        self.whole = False
        info,raw = self.engine.store.take(key)
        self.out.load(raw)
        self.media.load(len(self.out.pcm))
        self.info = info
        self.precision.load(info,self.out.pcm,guides(info,self.engine.store,self.out.pcm))
        self.lines.clear()
        for i,c in enumerate(info["cues"]):
            flags = info["measurements"][i]["flags"]
            hint = "    ·    Check onset" if flags else ""
            self.lines.addItem(f"{i+1:02}    {c['roman']}"+hint)
            if flags:
                ms = flags[0]["listenMs"]
                self.lines.item(i).setToolTip(f"Listen near {ms} ms. This could be a real consonant or an extra sound.")
        count = len(info["cues"])
        units = "phrase" if count==1 else "phrases"
        self.meta.setText(f'{count} {units}   ·   {info["rateHz"]//1000} kHz   ·   Provisional voice')
        self.takes.setCurrentIndex(self.takes.findData(key))
        self.show_position(0)
        if self.in_detail():
            self.precision.fit_phrase(0)

    def rows(self,name):
        offset = 0
        while True:
            rows = self.engine.call(name,dict(offset=offset,limit=100))
            yield from rows
            if len(rows)<100:
                return
            offset += len(rows)

    def refresh(self,issue=None):
        key = issue or (self.issue and self.issue["issue"])
        self.takes.clear()
        for row in self.rows("takes"):
            mark = "Kept   ·   " if row["kept"] else ""
            suffix = "   /   "+row["take"][:6] if row["kind"]!="study" else ""
            if row["take"]=="door":
                suffix = " · Original"
            self.takes.addItem(mark+row["title"]+suffix,row["take"])
        self.takes.setCurrentIndex(self.takes.findData(self.info["take"]))
        self.reports.clear()
        for row in self.rows("issues"):
            self.reports.addItem(f'{row["status"].title()}   ·   {short(row["title"],23)}   /   '
                                 f'{row["cue"]+1}    {short(row["note"],38)}',row["issue"])
        if key:
            self.reports.setCurrentIndex(self.reports.findData(key))
        if not self.reports.count():
            self.reports.addItem("No notes yet",None)
        self.reports.setEnabled(bool(self.reports.currentData()))
        self.select_issue(False)

    def select_issue(self,jump=True):
        key = self.reports.currentData()
        item = self.engine.store.issue(key) if key else None
        self.issue = item
        self.word_buttons()
        self.locate.setVisible(bool(item and "selection" in item))
        closed = bool(item and item["status"] in ("declined","kept"))
        self.a.setEnabled(bool(item))
        self.b.setEnabled(bool(item and "candidate" in item))
        self.keep.setEnabled(bool(item and item["status"]=="preview"))
        self.dismiss.setEnabled(bool(item))
        self.dismiss.setText("Reopen" if closed else "Decline")
        if item:
            reason = item.get("change",{}).get("reason","Note closed." if closed else "Open for an agent to investigate.")
            span = item.get("selection",{}).get("sampleRange")
            stamp = (f"{interval(span)}   ·   {duration(span)}\n"
                     if span else "")
            if span and "candidate" in item:
                kind = item["change"].get("scope","phrase").title()
                reason = kind+" revision · "+reason
            self.detail.setPlainText(stamp+item["note"]+"\n"+reason)
            if jump:
                require(not self.precision.note.toPlainText().strip(),"Finish your range note before opening another note.")
                self.load(item["take"])
                if span:
                    require(item["audioSha256"]==self.info["audioSha256"],"The annotated recording has changed")
                    display = item.get("display",{})
                    self.open_detail(span,display.get("viewRange"),display.get("windowMs"))
                    return
                self.seek(item["anchor"]["sampleRange"][0])
                self.notice.setText("Use A and B to hear the same passage in context." if self.b.isEnabled()
                                    else "Ask Codex to review open Speech Engine issues, then select Refresh.")

    def eventFilter(self,obj,event):
        if (event.type()==QEvent.FocusIn and hasattr(self,"precision")
                and obj is self.precision.note and self.info):
            self.attempt(self.pause)
        if obj is self.note and event.type()==QEvent.FocusIn and self.info and not self.anchor:
            self.attempt(self.mark)
        if obj is self.note and event.type()==QEvent.FocusOut and not self.note.toPlainText():
            self.anchor = None
        return super().eventFilter(obj,event)

    def mark(self):
        self.pause()
        self.anchor = dict(take=self.info["take"],position=self.out.cursor,cue=self.index())
        self.target.setText(f'Pinned to {short(self.info["title"],23)}  ·  {self.index()+1}  ·  {clock(self.out.cursor)}')

    def note_changed(self):
        if not self.note.toPlainText():
            self.anchor = None
            self.show_position(self.out.cursor)
        elif self.anchor is None:
            self.mark()
        self.save.setEnabled(bool(self.note.toPlainText().strip()))

    def submit(self):
        item = self.engine.call("report",dict(self.anchor,note=self.note.toPlainText()))
        self.note.clear()
        self.refresh(item["issue"])
        def propose():
            return self.engine.call("propose",dict(issue=item["issue"],version=item["version"]))
        def ready(result):
            self.refresh(item["issue"])
            self.notice.setText("Note saved. Ask Codex to review open Speech Engine issues, then select Refresh."
                                if result.get("needsAgent") else
                                "Compare A and B. Keep B saves this take only. Both versions remain available.")
        self.background("Note saved. Checking possible repairs locally…",propose,ready)

    @staticmethod
    def comparison_span(item):
        if item["change"].get("scope")=="range":
            return item["selection"]["sampleRange"]
        return item["change"]["measurements"]["wordRange"]

    def compare(self,field):
        item = self.issue
        self.load(item[field])
        if item.get("change",{}).get("scope") in ("word","range"):
            span = self.comparison_span(item)
            self.open_detail(span,window=item.get("display",{}).get("windowMs"))
            self.play_range(180,False)
            self.notice.setText(("A   ·   Original" if field=="take" else "B   ·   Revision")+
                                "    /    Both versions include the same surrounding audio.")
            return
        if field=="take" and "selection" in item:
            display = item.get("display",{})
            self.open_detail(item["selection"]["sampleRange"],display.get("viewRange"),display.get("windowMs"))
            self.play_range(180,False)
            return
        self.replay(item["cue"],True)
        self.notice.setText(("A   ·   Original" if field=="take" else "B   ·   Revision")+
                            "    /    Phrase "+str(item["cue"]+1)+" and the next entry, when present.")

    def dismiss_issue(self):
        self.decide("reopen" if self.issue["status"] in ("kept","declined") else "decline")

    def decide(self,decision):
        self.check_draft()
        row = self.engine.call("decide",dict(issue=self.issue["issue"],version=self.issue["version"],
                                              decision=decision))
        self.refresh(row["issue"])
        self.load(row["candidate"] if decision=="keep" else row["take"])
        self.seek(self.info["cues"][row["cue"]]["sampleRange"][0])
        self.notice.setText({"keep":"Revision kept for this recording. The original remains available.",
                             "decline":"Original retained. You can reopen the note at any time.",
                             "reopen":"Note reopened for a new proposal."}[decision])

    def export(self):
        paths = self.engine.call("export",dict(take=self.info["take"]))
        self.notice.setText("Saved WAV and performance record in "+str(Path(paths["wav"]).parent))

    def choose(self):
        self.check_draft()
        self.pause()
        name,_ = QFileDialog.getOpenFileName(self,"Choose a local manuscript",str(ROOT/"Saves"),"Manuscript (*.vay)")
        if name:
            path = Path(name)
            self.background("Checking the manuscript and reading native passages…",
                            lambda:open_book(path),lambda book:self.pick(path,book))

    def pick(self,path,book):
        dialog = Selection(self,path,book)
        self.notice.setText("Choose a short passage for a first listening test.")
        if not dialog.exec():
            return
        first,count = dialog.first.currentData(),dialog.count.value()
        companion = dialog.companion
        def render():
            plan = source(path.stem,book,select(book,first,count))
            if companion:
                other = open_book(companion)
                pair(plan,book,other)
            root = (ROOT/"Saves").resolve()
            if path.resolve().is_relative_to(root) and (not companion or companion.resolve().is_relative_to(root)):
                plan["recipe"] = dict(book=path.resolve().relative_to(root).as_posix(),
                                      first=first,count=count,expectedBook=book.sha256)
                if companion:
                    plan["recipe"]["companion"] = dict(book=companion.resolve().relative_to(root).as_posix(),
                                                       expectedBook=other.sha256)
            return self.engine.render_plan(plan,[])
        def ready(result):
            self.refresh()
            self.load(result["take"])
            self.open_detail()
            flags = sum(bool(m["flags"]) for m in result["measurements"])
            hint = "Listen for an extra sound at the start of marked phrases." if flags else ""
            self.notice.setText("Ready to listen. Pronunciation and rhythm are provisional. "+hint)
        self.background("Creating a reading locally and checking the audio…",render,ready)

    def keyPressEvent(self,event):
        # Let editors and spin boxes keep their own shortcuts.
        if not isinstance(self.focusWidget(),(QPlainTextEdit,QAbstractSpinBox)) and not self.job:
            keys = {Qt.Key_Space:self.play,Qt.Key_Home:lambda:self.scrub(0),
                    Qt.Key_M:self.media.toggle_mute,Qt.Key_MediaStop:self.stop,
                    Qt.Key_MediaTogglePlayPause:self.play}
            if self.in_detail():
                keys[Qt.Key_H] = self.precision.hand.toggle
                if self.precision.plot.hand:
                    keys[Qt.Key_Escape] = lambda:self.precision.switch_hand(False)
            if event.modifiers()==Qt.ControlModifier:
                keys = {Qt.Key_Left:lambda:self.skip(-1),Qt.Key_Right:lambda:self.skip(1)}
            elif event.modifiers()!=Qt.NoModifier:
                keys = {}
            if event.key() in keys:
                if not event.isAutoRepeat():
                    self.attempt(keys[event.key()])
                event.accept()
                return
        super().keyPressEvent(event)

    def control(self,action,take=None,position=None,cue=None,issue=None,sampleRange=None,
                viewRange=None,windowMs=None,contextMs=None,expectedAudio=None,
                volume=None,muted=None,repeat=None,tool=None,offsetSamples=None,speed=None,
                intonation=None,layers=None,pitchCue=None):
        require(not self.job or action=="status","Speech Engine is working")
        settings = any(v is not None for v in (volume,muted,repeat,tool,speed,intonation))
        require(settings==(action=="settings"),"Use settings with volume, muted, repeat, speed, tool or intonation")
        require((layers is not None)==(action=="setPitch"),"Use setPitch with both layers")
        require(pitchCue is None or action=="setPitch","Use pitchCue with setPitch")
        pitch = self.precision.pitch
        if speed is not None:
            require(type(speed) in (int,float) and .05<=speed<=1 and round(speed,2)==speed,
                    "Use a playback speed from 0.05 to 1.00 in steps of 0.01")
        require((action=="pan")==(offsetSamples is not None),"Use pan with offsetSamples")
        if action in ("settings","stop","previous","next","replay","repeatRange","pan",
                      "setPitch","resetPitch","playOriginal","playEdit"):
            require(all(n is None for n in (take,position,cue,issue)),"Use the current recording")
        require(not issue or not take,"Choose an issue or recording")
        if issue or action in ("detail","playRange","clearRange"):
            self.check_draft()
        if action not in ("detail","playRange"):
            require(all(n is None for n in (sampleRange,viewRange,windowMs,contextMs)),
                    "Choose detail or playRange for range controls")
        if expectedAudio:
            key = take or (self.engine.store.issue(issue)["take"] if issue else self.info["take"])
            require(self.engine.store.manifest(key)["audioSha256"]==expectedAudio,"Recording has changed")
        if action in ("detail","playRange"):
            require(contextMs is None or action=="playRange","Only playRange uses contextMs")
            require(not sampleRange or (cue is None and position is None),"Choose a range or playhead")
        if action in ("auditionA","auditionB"):
            require(issue and take is None and position is None and cue is None,
                    "Audition needs an issue alone")
        if action=="status":
            require(all(k is None for k in (take,position,cue,issue)), "Status takes no selection")
        if issue:
            self.engine.store.issue(issue)
            self.refresh(issue)
            require(self.issue and self.issue["issue"]==issue,"Unknown report")
            self.select_issue()
        if take and take!=self.info["take"]:
            self.load(take)
            self.refresh()
        if cue is not None and action not in ("detail","playRange"):
            require(position is None and type(cue) is int and 0<=cue<len(self.info["cues"]),"Invalid cue")
            position = self.info["cues"][cue]["sampleRange"][0]
        if position is not None:
            require(type(position) is int,"Expected integer sample")
            if action=="seek":
                self.scrub(position)
            else:
                self.navigate(position)
        if action in ("detail","playRange"):
            if issue and sampleRange is None:
                sampleRange = self.issue.get("selection",{}).get("sampleRange")
                if not viewRange:
                    viewRange = self.issue.get("display",{}).get("viewRange")
            plot = self.precision.plot
            if (action=="playRange" and not plot.follow_phrases and viewRange is None
                    and cue is None and not issue and (sampleRange is None or sampleRange==plot.span)):
                viewRange = plot.view
            self.open_detail(sampleRange,viewRange,windowMs,cue)
            if action=="playRange":
                self.play_range(0 if contextMs is None else contextMs,False)
        if action=="clearRange":
            self.clear_range()
        if action=="passages":
            self.passages()
        if action=="settings":
            if intonation is not None:
                require(type(intonation) is bool,"Expected intonation switch")
                if intonation and not self.in_detail():
                    self.open_detail()
                self.precision.more.setChecked(intonation)
            if speed is not None:
                self.media.set_speed(round(speed*100))
            self.media.set_mix(self.out.volume if volume is None else volume,
                               self.out.muted if muted is None else muted)
            if repeat is not None:
                self.media.repeat.setChecked(repeat)
                self.repeat_changed()
            if tool is not None:
                self.precision.switch_hand(tool=="hand")
        if action in ("setPitch","resetPitch","playOriginal","playEdit"):
            require(self.in_detail() and self.precision.more.isChecked() and pitch.current,
                    "Open intonation and select a visible phrase")
            if action=="setPitch":
                require(expectedAudio and pitchCue==pitch.current.plan["cue"],"Check the recording and pitchCue")
                pitch.set_layers(layers)
            elif action=="resetPitch":
                pitch.revert()
            else:
                pitch.audition(action=="playEdit")
        if action=="pan":
            require(self.in_detail() and type(offsetSamples) is int,"Pan in Sound detail by a whole number of samples")
            self.precision.plot.shift(offsetSamples)
        if action=="stop":
            self.stop()
        if action in ("previous","next"):
            self.skip(1 if action=="next" else -1)
        if action=="replay":
            self.replay_current()
        if action=="repeatRange":
            self.repeat_range()
        if action=="play" and not self.out.playing and not self.repeat:
            self.play()
        if action=="pause":
            self.pause(True)
        if action in ("auditionA","auditionB"):
            require(action=="auditionA" or "candidate" in self.issue,"No revision available")
            self.compare("take" if action=="auditionA" else "candidate")
        if action=="focus":
            self.showNormal()
            self.raise_()
            self.activateWindow()
        self.tick()
        plot = self.precision.plot
        reading = self.precision.progressive
        expanded = self.in_detail() and self.precision.more.isChecked()
        phrase = pitch.current if expanded else None
        return dict(take=self.info["take"],cue=self.index(),position=self.out.cursor,
                    intonation=expanded,busy=bool(self.job),
                    pitchCue=phrase.plan["cue"] if phrase else None,pitchDraft=bool(phrase and phrase.dirty),
                    layers={k:[p[:] for p in v] for k,v in phrase.layers.items()} if phrase else None,
                    progressive=reading.row["progressive"],nativeRange=reading.current["nativeRange"],
                    playing=bool(self.out.playing or self.repeat),issue=self.issue and self.issue["issue"],
                    volume=self.out.volume,muted=self.out.muted,repeat=self.media.repeat.isChecked(),
                    speed=self.out.speed_percent/100,
                    samples=len(self.out.pcm),rateHz=RATE,tool="hand" if plot.hand else "select",
                    handHeld=self.precision.hand_held,followPhrases=plot.follow_phrases,
                    audioSha256=self.info["audioSha256"],sampleRange=plot.span,
                    viewRange=plot.view if self.in_detail() else None,windowMs=plot.window)

    def closeEvent(self,event):
        if self.job:
            event.ignore()
            self.notice.setText("Finishing the current operation before closing is possible.")
            return
        if (self.note.toPlainText().strip() or self.precision.note.toPlainText().strip()) and QMessageBox.question(self,"Speech Engine","Discard unsaved notes?",
                        QMessageBox.Discard|QMessageBox.Cancel,QMessageBox.Cancel)!=QMessageBox.Discard:
            event.ignore()
            return
        self.timer.stop()
        self.stop_repeat()
        self.out.close()
        if self.pipe:
            self.pipe.close()
        self.pool.shutdown()
        event.accept()


def run():
    app = create_application()
    window = Desk(Engine())
    window.show()
    sys.exit(app.exec())
