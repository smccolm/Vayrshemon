"""Book Player desktop. A single source-sample clock drives all four columns."""
from bisect import bisect_right
import ctypes
import subprocess
import sys
import time

from PySide6.QtCore import Qt, QEvent, QTimer, QSignalBlocker, QSize
from PySide6.QtGui import QIcon, QKeySequence, QShortcut, QPainter
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QVBoxLayout, QWidget,
                               QSpinBox, QToolButton, QListWidget, QListWidgetItem, QMessageBox, QInputDialog, QLabel)

from ..engine.composition import roman
from ..engine.controls import MediaBar, describe, icon
from ..engine.playback import Output
from ..engine.ranges import timestamp
from ..engine.transport import PlayerPipe
from ..engine.widgets import STYLE, button, label, Dropdown
from ..native import ROOT, require
from ..voice import RATE
from .library import MILTON
from .prepare import running
from .shelf import Shelf
from .shortcut import APP_ID, APP_NAME, ICON_PATH
from .study import Study
from .timeline import Timeline, Track, STEPS
from .waveform import Waveform


def spawn(action, book, chapter=1):
    flags = getattr(subprocess,"CREATE_NO_WINDOW",0)
    return subprocess.Popen([sys.executable,"-m","Speech.book_player",action,"--book",book.id,"--chapter",str(chapter)],
                            cwd=ROOT,creationflags=flags,stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


def tip(widget, text):
    widget.setAccessibleName(text)
    widget.setToolTip(text)


class BookTitle(QLabel):
    def paintEvent(self,event):
        text = self.fontMetrics().elidedText(self.text(),Qt.ElideRight,self.width())
        with QPainter(self) as painter:
            painter.drawText(self.rect(),Qt.AlignVCenter | Qt.AlignLeft,text)


class Bookmarks(QDialog):
    def __init__(self, desk):
        super().__init__(desk)
        self.desk = desk
        self.setWindowTitle(f"{desk.lib.book.title} · Bookmarks")
        self.resize(660,365)
        self.removed = []
        layout = QVBoxLayout(self)
        self.list = QListWidget()
        self.list.setStyleSheet("QListWidget::item {padding:3px}")
        self.list.itemActivated.connect(lambda item:desk.attempt(lambda:self.go(item)))
        layout.addWidget(self.list)
        self.undo = button("Undo removal",lambda:desk.attempt(self.restore))
        layout.addWidget(self.undo,0,Qt.AlignLeft)
        self.reload()

    def go(self,item):
        mark = item.data(Qt.UserRole)
        if mark:
            self.desk.open_mark(mark)
            self.accept()

    def reload(self):
        self.list.clear()
        marks = self.desk.marks()
        if not marks:
            self.list.addItem("Press Ctrl+B to save a listening position.")
        for mark in marks:
            i,j = mark["passage"],mark["word"]
            tl = self.desk.tl
            passage = tl.rows[i]
            excerpt = roman(passage["native"][passage["words"][j]["nativeRange"][0]:
                                             passage["words"][min(j+4,len(passage["words"])-1)]["nativeRange"][1]])
            excerpt = " ".join(excerpt.split())
            start = tl.bounds(i)[0]
            clock = timestamp(tl.offset[i]-start+mark["sample"],1)
            title = f'{mark["chapter"]}   ·   p. {mark["page"]}   ·   {clock}      {excerpt[:36]}'
            item = QListWidgetItem(self.list)
            item.setData(Qt.UserRole,mark)
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(1,0,1,0)
            jump = button(title,lambda m=item:self.desk.attempt(lambda:self.go(m)))
            jump.setStyleSheet("text-align:left")
            layout.addWidget(jump,1)
            layout.addWidget(button("Remove",lambda k=mark["id"]:self.desk.attempt(lambda:self.remove(k))))
            item.setSizeHint(QSize(480,56))
            self.list.setItemWidget(item,row)
        self.undo.setEnabled(bool(self.removed))

    def remove(self,key):
        self.desk.lib.remove(key)
        self.removed.append(key)
        self.reload()

    def restore(self):
        self.desk.lib.remove(self.removed[-1],undo=True)
        self.removed.pop()
        self.reload()


class Player(QWidget):
    def __init__(self, lib, output=None, live=True, *, audition=False):
        super().__init__()
        require(audition or not lib.original,"Open the Expressive audiobook in Book Player")
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.audition = audition
        self.lib = lib
        self.shelf = None if audition else Shelf(lib.home)
        self.jobs = {}
        self.out = output or Output()
        self.tl = self.track = self.process = self.pipe = None
        self.location = (0,0)
        self.selection = self.held = self.once = None
        self.repeat = False
        self.last_save = self.last_poll = 0
        self.loaded = 0
        self.config = lib.settings()
        self.out.set_speed(self.config.get("speed",100))
        self.out.set_mix(self.config.get("volume",100),self.config.get("muted",False))
        self.edition = "Expressive"
        self.setWindowTitle(f"{lib.book.title}  ·  {self.edition}  ·  Book Player")
        self.resize(1210,755)
        self.setMinimumSize(985,570)
        root = QVBoxLayout(self)
        root.setContentsMargins(22,14,22,14)
        root.setSpacing(10)
        self.banner = QWidget()
        header = QHBoxLayout(self.banner)
        header.setContentsMargins(0,0,0,0)
        header.setSpacing(root.spacing())
        header.addWidget(label("Book Player","wordmark"))
        header.addSpacing(8)
        header.addWidget(label("V A Y R S H E M O N","sub"))
        if not audition:
            self.library_button = button("Library",lambda:self.attempt(self.browse))
            self.library_button.setIcon(icon("library"))
            tip(self.library_button,"Audiobook Library · Ctrl+O")
            header.addSpacing(10)
            header.addWidget(self.library_button)
        header.addStretch()
        self.progress = label("Checking the local library…")
        header.addWidget(self.progress)
        self.job = button("Prepare book",lambda:self.attempt(self.job_action))
        header.addWidget(self.job)
        root.addWidget(self.banner)
        self.rule = QWidget()
        self.rule.setFixedHeight(1)
        self.rule.setStyleSheet("background:#cdd7ce")
        root.addWidget(self.rule)
        title_row = QHBoxLayout()
        book = QVBoxLayout()
        book.setSpacing(1)
        self.book_title = BookTitle(lib.book.title)
        self.book_title.setTextFormat(Qt.PlainText)
        self.book_title.setObjectName("heading")
        self.book_title.setToolTip(lib.book.title)
        self.book_title.setMinimumWidth(100)
        book.addWidget(self.book_title)
        self.folio = label("Expressive")
        book.addWidget(self.folio)
        title_row.addLayout(book,1)
        self.navigation = QWidget()
        title = QHBoxLayout(self.navigation)
        title.setContentsMargins(0,0,0,0)
        title.setSpacing(root.spacing())
        title_row.addWidget(self.navigation)
        self.full_time = label("")
        self.full_time.setAccessibleDescription("Elapsed time and duration of the current chapter")
        title_row.addWidget(self.full_time,0,Qt.AlignRight | Qt.AlignVCenter)
        root.addLayout(title_row)
        self.chapter = Dropdown()
        self.chapter.setMinimumWidth(135)
        self.chapter.setMaximumWidth(260)
        self.chapter.setAccessibleName("Chapter")
        self.verse_button = button("Go to verse",lambda:self.attempt(self.verse))
        tip(self.verse_button,"Start of the poem in this chapter · V")
        self.page = QSpinBox()
        self.page.setRange(1,1)
        self.page.setAlignment(Qt.AlignCenter)
        self.page.setButtonSymbols(QSpinBox.NoButtons)
        self.page.setKeyboardTracking(False)
        tip(self.page,"Native page · press Enter to go")
        self.page.lineEdit().returnPressed.connect(lambda:self.attempt(self.page_go))
        if audition:
            from . import audition as comparison
            self.comparison = comparison
            self.stride = len(comparison.MODES)
            self.setWindowTitle("Paradise Lost  ·  Compare readings  ·  Book Player")
            self.chapter.setAccessibleName("Excerpt")
            self.chapter.addItems([title for title,_,_,_ in comparison.EXCERPTS])
            self.chapter.activated.connect(lambda i:self.attempt(lambda:self.choose(i*self.stride+self.variant)))
            title.addWidget(self.chapter)
            self.variants = {}
            self.variant = comparison.DEFAULT
            for shortcut,(index,reading) in enumerate(comparison.CHOICES.items(),1):
                change = lambda k=index:self.attempt(lambda:self.choose(self.chapter.currentIndex()*self.stride+k))
                item = button(reading,change)
                item.setCheckable(True)
                tip(item,f"{reading} · restart this excerpt · Alt+{shortcut}")
                QShortcut(QKeySequence(f"Alt+{shortcut}"),self).activated.connect(change)
                title.addWidget(item)
                self.variants[index] = item
        else:
            self.chapter.activated.connect(lambda i:self.attempt(lambda:self.choose(i)))
            title.addWidget(self.verse_button)
            self.verse_button.setVisible(lib.book==MILTON)
            title.addSpacing(10)
            title.addWidget(label("Chapter","sub"))
            title.addWidget(self.chapter)
            title.addSpacing(8)
            title.addWidget(label("Page","sub"))
            title.addWidget(self.page)
        title.addSpacing(12)
        self.add = button("",lambda:self.attempt(self.bookmark_action))
        self.add.setFixedWidth(39)
        self.add.setIconSize(QSize(20,20))
        self.saved = None
        title.addWidget(self.add)
        self.bookmarks = button("Bookmarks  0",lambda:self.attempt(lambda:Bookmarks(self).exec()))
        title.addWidget(self.bookmarks)
        self.step = Dropdown()
        self.step.setAccessibleName("Step by")
        self.step.addItems(STEPS)
        self.step.setCurrentText(self.config.get("step","Passage"))
        self.media = MediaBar(self,self.step)
        self.step.currentTextChanged.connect(self.change_step)
        tip(self.media.stop,"Stop and return to the start of this chapter")
        self.hand = QToolButton()
        self.hand.setCheckable(True)
        self.hand.setFixedSize(33,33)
        self.hand.setIconSize(QSize(21,21))
        describe(self.hand,"hand","Pan waveform · hold left Ctrl")
        self.wave = Waveform()
        self.hand.toggled.connect(lambda value:self.wave.mode(hand=value))
        self.wave.picked.connect(lambda span:self.attempt(lambda:self.pick(span)))
        controls = self.media.layout().itemAt(0).layout()
        controls.insertWidget(10,self.hand)
        self.flag = QToolButton()
        self.flag.setFixedSize(33,33)
        self.flag.setIconSize(QSize(20,20))
        describe(self.flag,"flag","Report a sound issue · Ctrl+I")
        self.flag.clicked.connect(lambda:self.attempt(self.report))
        controls.insertWidget(11,self.flag)
        root.addWidget(self.media)
        root.addWidget(self.wave,1)
        self.study = Study()
        self.study.marked.connect(lambda span:self.attempt(lambda:self.pick(span)))
        self.study.fullscreen.clicked.connect(self.toggle_fullscreen)
        root.addWidget(self.study,3)
        self.update_screen_mode()
        self.notice = label("","notice")
        self.notice.hide()
        root.addWidget(self.notice)
        self.dismiss = QTimer(self)
        self.dismiss.setSingleShot(True)
        self.dismiss.timeout.connect(self.notice.hide)
        self.bind()
        self.labels()
        self.marks()
        self.attempt(self.poll)
        if not audition and self.tl:
            self.shelf.remember(lib.book)
        if not self.tl and live and not audition and not running(lib):
            self.process = self.run_job(lib,"index")
        if live:
            from .remote import validate
            try:
                self.pipe = PlayerPipe(lib.folder if audition else lib.home,self.control,validate)
            except (ValueError,OSError) as exc:
                self.message(f"Local control unavailable · {exc}")
        self.timer = QTimer(self)
        self.timer.timeout.connect(lambda:self.attempt(self.tick))
        self.timer.start(30)
        QApplication.instance().installEventFilter(self)

    def bind(self):
        actions = {"F11":self.toggle_fullscreen, "Space":self.play,
                   "Ctrl+Left":lambda:self.skip(-1), "Ctrl+Right":lambda:self.skip(1),
                   "R":self.replay_current,"L":self.media.repeat.click,"M":self.media.mute.click,
                   "Ctrl+B":self.bookmark_action,"G":self.focus_page,"Esc":self.clear_selection,
                   "Ctrl+I":self.report,"F":self.wave.fit,"V":self.verse,"Ctrl+G":self.focus_page}
        if not self.audition:
            actions["Ctrl+O"] = self.browse
        for key,action in actions.items():
            shortcut = QShortcut(QKeySequence(key),self)
            shortcut.setAutoRepeat(False)
            shortcut.activated.connect(lambda fn=action:self.attempt(fn))

    def toggle_fullscreen(self):
        # Only change the fullscreen flag so a maximized window restores maximized.
        self.setWindowState(self.windowState() ^ Qt.WindowFullScreen)
        self.setFocus()

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.WindowStateChange:
            self.update_screen_mode()

    def update_screen_mode(self):
        full = self.isFullScreen()
        for widget in (self.banner,self.rule,self.folio,self.navigation,self.media):
            widget.setVisible(not full)
        self.full_time.setVisible(full)
        tip(self.study.fullscreen,"Exit full screen · F11" if full else "Enter full screen · F11")

    def eventFilter(self,obj,event):
        if event.type() in (QEvent.KeyPress,QEvent.KeyRelease) and event.key()==Qt.Key_Control:
            if event.nativeVirtualKey()!=0xA3 and event.nativeScanCode() not in (0x11D,0xE01D):
                self.wave.mode(ctrl=event.type()==QEvent.KeyPress)
        elif event.type()==QEvent.ApplicationDeactivate:
            self.wave.mode(ctrl=False)
        return False

    def message(self,text):
        self.notice.setText(str(text)[:170])
        self.notice.show()
        self.dismiss.start(6000)

    def attempt(self,action):
        try:
            return action()
        except Exception as exc:
            self.message(str(exc))

    def labels(self):
        unit = self.step.currentText().lower()
        what = "selection" if self.selection else unit
        tip(self.media.previous,"Previous "+unit)
        tip(self.media.next,"Next "+unit)
        tip(self.media.replay,"Replay "+what+" once")
        tip(self.media.repeat,"Loop "+what)

    def change_step(self):
        self.labels()
        if self.tl:
            if self.once or self.media.repeat.isChecked():
                self.media.repeat.setChecked(False)
                self.repeat_changed()
            self.draw()
            self.save()

    def browse(self):
        from .browser import Audiobooks
        if self.tl:
            self.save()
        dialog = Audiobooks(self)
        try:
            dialog.exec()
        finally:
            dialog.deleteLater()

    def run_job(self,lib,action,chapter=1):
        require(not self.audition,"Open Book Player for preparation")
        proc = self.jobs.get(lib.book.id)
        require((not proc or proc.poll() is not None) and not running(lib),"Preparation already running")
        proc = spawn(action,lib.book,chapter)
        self.jobs[lib.book.id] = proc
        if self.lib.book==lib.book:
            self.process = proc
        return proc

    def load_timeline(self,lib,config):
        revision = lib.meta("revision")
        timeline = Timeline(lib.rows())
        timeline.revision = revision
        require(timeline.rows,"Index the audiobook before opening it")
        timeline.load(lib.ready())
        track = Track(lib,timeline)
        i,s = config.get("place",[0,0])
        require(0<=i<len(timeline.rows),"Saved passage outside this audiobook")
        if self.audition:
            require(tuple(timeline.chapters)==self.comparison.CHAPTERS,"Use the comparison recordings")
            i,s = self.comparison.resume(timeline,i,s)
        if i in timeline.ready:
            require(0<=s<timeline.ready[i]["length"],"Saved position outside this recording")
            track.load(i,timeline.ready[i]["sha"])
        return timeline,track,i,s

    def install(self,loaded):
        self.tl,self.track,i,s = loaded
        if self.audition:
            # Keep clip boundaries unchanged, even next to a retired recording.
            self.steps = {kind:[loc for loc in units
                                if self.tl.rows[loc[0]]["chapter"] in self.comparison.PLAYABLE]
                          for kind,units in self.tl.units.items()}
        else:
            self.chapter.clear()
            self.chapter.addItems(self.tl.chapters.keys())
            width = max(self.chapter.fontMetrics().horizontalAdvance(name) for name in self.tl.chapters)+55
            self.chapter.setFixedWidth(max(135,min(width,245)))
            self.chapter.view().setMinimumWidth(min(595,max(width,135)))
            for n,name in enumerate(self.tl.chapters):
                self.chapter.setItemData(n,name,Qt.ToolTipRole)
            self.verse_button.setVisible(self.lib.book==MILTON)
        self.layout_name = self.lib.meta("layout","letter")
        self.page.setRange(1,self.lib.meta("pages",max(self.tl.pages)))
        # Size after loading the edition so all digits fit with the current font and padding.
        self.page.setFixedWidth(max(57,self.page.sizeHint().width()))
        self.out.pcm = self.track
        self.loaded = len(self.tl.ready)
        self.wave.clear()
        self.media.load(0)
        pending = min(self.config.get("pendingWord",0),len(self.tl.rows[i]["words"])-1)
        self.go(i,s,False,pending,restore=True)

    def open_book(self,key,play=False):
        require(self.shelf is not None,"Open the main player for the library")
        if self.lib.book.id==key and self.tl:
            if not play:
                self.pause()
        else:
            lib = self.shelf.open(key)
            config = lib.settings()
            # Validate the destination before replacing a working player.
            loaded = self.load_timeline(lib,config)
            if play:
                require(loaded[2] in loaded[0].ready,"Prepare this passage first")
            if self.tl:
                self.pause()
            self.shelf.remember(lib.book)
            self.lib,self.config = lib,config
            self.process = self.jobs.get(key)
            self.notice.hide()
            self.book_title.setText(lib.book.title)
            self.book_title.setToolTip(lib.book.title)
            self.setWindowTitle(f"{lib.book.title}  ·  {self.edition}  ·  Book Player")
            self.media.set_speed(config.get("speed",100))
            with QSignalBlocker(self.step):
                self.step.setCurrentText(config.get("step",self.step.currentText()))
            self.wave.zoom = 1.
            self.install(loaded)
            self.marks()
            self.poll()
        if play and not self.out.playing:
            self.start()

    def poll(self):
        self.last_poll = time.monotonic()
        status = self.lib.status()
        active = running(self.lib) or bool(self.process and self.process.poll() is None)
        total,n = status["total"],status["prepared"]
        complete = n==total and total>0
        # Repairing an unrecorded index can change word counts and chapters.
        # Refresh those rows before applying the first recording's timings.
        if total and (self.tl is None or (not self.loaded and self.tl.revision!=status["revision"])):
            self.install(self.load_timeline(self.lib,self.config))
        elif self.tl and n!=self.loaded and not self.out.playing and not self.media.seek.isSliderDown():
            self.refresh()
        for control in [self.page,self.chapter,self.bookmarks,self.step,self.verse_button]:
            control.setEnabled(bool(self.tl))
        if not self.tl:
            self.media.setEnabled(False)
            self.add.setEnabled(False)
            self.flag.setEnabled(False)
        job = status["job"]
        if active and job in ("Idle","Indexed","Paused"):
            job = "Starting"
        if not active:
            job = "Ready" if complete else "Paused" if n else "Indexed" if total else "Check editions"
        if status["errors"] and not active:
            count = len(status["errors"])
            job = "1 needs attention" if count==1 else f"{count:,} need attention"
        seconds = round(status["seconds"])
        duration = f"{seconds//3600}h {seconds//60%60:02d}m" if seconds>=3600 else f"{seconds//60}m {seconds%60:02d}s"
        self.progress.setText(f"{job}   ·   {n:,} / {total:,} passages   ·   {duration}" if total else job)
        estimate = status["estimate"]
        hint = status["job"]
        if active and estimate:
            hint = (f'Estimated remaining time · {max(1,round(estimate["seconds"]/60))} min'
                    f'    Audio space · {estimate["bytes"]/1e9:.2f} GB')
        tip(self.progress,next(iter(status["errors"].values()),hint))
        actionable = total==0 or n+len(self.lib.meta("blocked",[]))<total
        self.job.setEnabled(not complete and not (active and not total))
        self.job.setVisible(not complete and not self.audition and (active or actionable))
        self.job.setText("Pause preparation" if active else "Continue preparation" if n else "Prepare book")
        if not active and status["job"].startswith("Stopped"):
            self.message(status["job"])

    def refresh(self):
        i,j = self.location
        s = self.relative()
        old = self.tl.offset[i]
        self.tl.load(self.lib.ready())
        self.loaded = len(self.tl.ready)
        diff = self.tl.offset[i]-old
        def shifted(span):
            return (span[0]+diff,span[1]+diff) if span else None
        self.selection,self.held,self.once = map(shifted,(self.selection,self.held,self.once))
        self.study.shown = None
        view = shifted(self.wave.view)
        if view and i in self.tl.ready:
            self.wave.bounds = self.tl.bounds(i)
            self.wave.cache = None
            self.wave.set_view(view[0],view[1]-view[0])
        if i in self.tl.ready:
            self.out.cursor = self.tl.offset[i]+min(s,self.tl.ready[i]["length"]-1)
            if not s and j:
                self.out.cursor = self.tl.sample((i,j))
            if self.held:
                self.out.cursor = self.held[1]
        self.draw()

    def job_action(self):
        require(not self.audition,"Open the main player for book preparation")
        if running(self.lib):
            self.lib.set("pause",True)
            self.message("Finishing the passages already in progress.")
        elif not self.process or self.process.poll() is not None:
            self.run_job(self.lib,"prepare",max(1,self.chapter.currentIndex()+1))
            self.message("Preparation can continue after closing Book Player.")
        self.poll()

    def tick(self):
        now = time.monotonic()
        if self.out.playing:
            try:
                self.out.position()
                if self.out.playing:
                    self.draw(moving=True)
                else:
                    self.finished()
            except Exception:
                self.out.close()
                self.media.active(False)
                raise
            if now-self.last_save>=4:
                self.save()
        if now-self.last_poll>=2:
            self.poll()

    def draw(self,moving=False):
        i,j = self.location
        ready = i in self.tl.ready
        if ready:
            pos = self.held[0] if self.held else self.out.cursor
            if self.out.playing:
                pos = min(pos,self.out.end-1)
            pos = min(pos,len(self.track)-1)
            self.location = i,j = self.tl.locate(pos)
        else:
            pos = -1
        row = self.tl.rows[i]
        page = row["words"][j]["page"]
        if self.audition:
            k = list(self.tl.chapters).index(row["chapter"])
            section,self.variant = divmod(k,self.stride)
            self.chapter.setCurrentIndex(section)
            for index,item in self.variants.items():
                item.setChecked(index==self.variant)
        else:
            self.chapter.setCurrentText(row["chapter"])
            if self.chapter.toolTip()!=row["chapter"]:
                self.chapter.setToolTip(row["chapter"])
        if not self.page.hasFocus():
            self.page.setValue(page)
        edition = "Letter edition" if self.audition else self.edition
        text = f"{edition}   ·   Native page {page}"
        if row.get("verseReference"):
            text += "   ·   "+row["verseReference"]
        if self.lib.book==MILTON:
            text += f"   ·   Folio {page-4}"
        start,end = self.tl.chapter(i)
        a,b = self.tl.bounds(i)
        if not ready:
            text += "   ·   Audio pending"
        elif b-a < self.tl.offset[end]-self.tl.offset[start] or self.tl.runs[i][1]<end or self.tl.runs[i][0]>start:
            text += "   ·   Partial chapter"
        self.folio.setText(text)
        self.add.setEnabled(ready)
        self.flag.setEnabled(ready)
        self.update_icon()
        self.media.setEnabled(True)
        for control in (self.media.toggle,self.media.replay,self.media.repeat,self.media.seek):
            control.setEnabled(ready)
        back = self.skip_target(-1)
        self.media.previous.setEnabled(back is not None)
        self.media.next.setEnabled(self.skip_target(1) is not None)
        if self.step.currentText()=="Chapter":
            title = "Start of current chapter" if back==(start,0) else "Previous chapter"
            if self.media.previous.toolTip()!=title:
                tip(self.media.previous,title)
        if self.media.seek.maximum()!=b-a:
            self.media.load(b-a)
        self.media.active(self.out.playing)
        self.media.position(max(0,pos-a),i)
        self.full_time.setText(self.media.clock.text())
        self.study.show_at(self.tl,i,pos)
        if ready:
            word = [self.tl.offset[i]+n for n in self.tl.ready[i]["ranges"][j]]
            self.wave.follow(self.track,pos,word if pos<word[1] else None,self.selection,moving)
        else:
            self.wave.clear()

    def relative(self):
        i = self.location[0]
        if i not in self.tl.ready:
            return 0
        pos = self.held[0] if self.held else self.out.cursor
        return min(max(0,pos-self.tl.offset[i]),self.tl.ready[i]["length"]-1)

    def save(self):
        if self.tl:
            self.last_save = time.monotonic()
            i,j = self.location
            self.config.update(place=[i,self.relative()],step=self.step.currentText(),
                               pendingWord=0 if i in self.tl.ready else j,
                               volume=self.out.volume,muted=self.out.muted,speed=self.out.speed_percent)
            self.lib.settings(self.config)

    def go(self,i,s=0,resume=None,j=0,*,restore=False):
        require(0<=i<len(self.tl.rows),"Unknown passage")
        if self.audition:
            require(self.tl.rows[i]["chapter"] in self.comparison.PLAYABLE,"This comparison is archived")
        resume = self.out.playing if resume is None else resume
        self.out.pause()
        if not restore:
            self.config.pop("finished",None)
        self.location = i,j
        self.selection = self.held = self.once = None
        self.media.repeat.setChecked(False)
        self.labels()
        if i in self.tl.ready:
            self.out.cursor = self.tl.sample((i,j)) if j else self.tl.offset[i]+s
        else:
            self.out.cursor = 0
            if running(self.lib):
                self.lib.set("priority",list(self.tl.chapters).index(self.tl.rows[i]["chapter"])+1)
            resume = False
        self.draw(moving=True)
        if not self.media.seek.isSliderDown():
            self.save()
        if resume:
            self.start()

    def jump(self,pos,resume=None):
        i,_ = self.tl.locate(pos)
        self.go(i,pos-self.tl.offset[i],resume)

    def choose(self,k):
        require(0<=k<len(self.tl.chapters),"Choose a chapter in this audiobook")
        if running(self.lib):
            self.lib.set("priority",k+1)
        self.go(list(self.tl.chapters.values())[k])

    def verse(self):
        start,end = self.tl.chapter(self.location[0])
        if self.audition:
            return self.go(start)
        target = next((i for i in range(start,end) if self.tl.rows[i].get("kind")=="verse"),None)
        require(target is not None,"This chapter has no verse opening")
        self.go(target)

    def focus_page(self):
        if self.audition:
            return self.chapter.setFocus()
        self.page.setFocus()
        self.page.selectAll()

    def page_go(self):
        page = self.page.value()
        self.setFocus()
        if self.audition:
            match = next(((i,j) for i,row in enumerate(self.tl.rows) for j,w in enumerate(row["words"])
                          if w["page"]==page and list(self.tl.chapters).index(row["chapter"])
                          % self.stride==self.variant),None)
            require(match is not None,"This page is outside the excerpts")
            return self.go(match[0],j=match[1])
        pages = sorted(self.tl.pages)
        if self.layout_name=="parallel" and page%2==0 and page-1 in self.tl.pages:
            page -= 1
        target = next((n for n in pages if n>=page),pages[-1])
        if target!=page:
            self.message(f"Page {page} has no spoken words. Opening page {target}.")
        i,j = self.tl.pages[target]
        self.go(i,j=j)

    def skip_target(self,delta):
        unit = self.step.currentText()
        if unit=="Chapter" and delta==-1:
            opening = self.tl.unit(unit,self.location)
            # Even partway through the first word, Back can return to sample zero.
            if self.location!=opening or self.relative()>0:
                return opening
        if self.audition:
            steps = self.steps[unit]
            k = bisect_right(steps,self.location)-1+delta
            return steps[k] if 0<=k<len(steps) else None
        return self.tl.unit(unit,self.location,delta)

    def skip(self,delta):
        loc = self.skip_target(delta)
        if loc:
            self.go(loc[0],j=loc[1])

    def pick(self,span):
        self.jump(span[0],False if len(span)==2 else None)
        if len(span)==2:
            self.selection = tuple(span)
            self.labels()
            self.draw()

    def clear_selection(self):
        self.selection = None
        self.labels()
        if self.tl:
            self.draw()

    def seek(self,n):
        self.scrub(n,False)

    def scrub(self,n,resume=None):
        a,b = self.tl.bounds(self.location[0])
        self.jump(min(b-1,a+n),resume)

    def interval(self):
        if self.selection:
            return self.selection
        return self.tl.interval(self.step.currentText(),self.location)

    def start(self):
        if self.config.get("finished") and not self.once and not self.media.repeat.isChecked():
            self.go(0,0,False)
        i = self.location[0]
        require(i in self.tl.ready,"Prepare this passage first")
        if self.media.repeat.isChecked() or self.once:
            a,b = self.once or self.interval()
            pos = self.out.cursor if a<=self.out.cursor<b else a
            self.once = (a,b)
        else:
            pos,b = self.out.cursor,self.tl.ends[i]
            if self.audition:
                b = self.tl.bounds(i)[1]
            if pos==len(self.track) and i==len(self.tl.rows)-1:
                self.go(0,0,False)
                return self.start()
            require(pos<b,"Waiting for the rest of this sentence. Continue preparation to listen on.")
        self.held = None
        self.out.play(pos,b)
        self.draw(moving=True)

    def play(self):
        if self.out.playing:
            self.pause()
        else:
            self.start()

    def pause(self):
        self.out.pause()
        self.draw()
        self.save()

    def stop(self):
        self.media.repeat.setChecked(False)
        self.go(self.tl.chapter(self.location[0])[0],0,False)

    def replay_current(self):
        selection = self.interval()
        self.out.pause()
        self.media.repeat.setChecked(False)
        self.once = selection
        self.out.cursor = selection[0]
        self.start()

    def repeat_changed(self):
        if self.media.repeat.isChecked():
            if not self.out.playing:
                return
            try:
                self.once = self.interval()
                self.out.pause()
                self.start()
            except Exception:
                self.media.repeat.setChecked(False)
                raise
        else:
            self.once = None
            if self.out.playing:
                self.out.pause()
                self.start()

    def finished(self):
        if self.audition and not self.once:
            i,_ = self.tl.locate(self.out.end-1)
            return self.go(self.tl.chapter(i)[0],0,False)
        if self.once:
            if self.media.repeat.isChecked():
                self.out.cursor = self.once[0]
                self.start()
                return
            self.held,self.once = self.once,None
        else:
            previous = self.out.end
            i,_ = self.tl.locate(max(0,previous-1))
            if i+1<len(self.tl.rows):
                self.location = self.tl.locate(max(0,previous-1))
                self.out.cursor = previous-1
                old = self.tl.offset[i]
                self.refresh()
                edge = self.tl.offset[i]+previous-old
                if edge<self.tl.ends[i]:
                    self.jump(edge,True)
                    return
                self.message("End of prepared audio. Continue preparation to listen on.")
            else:
                if len(self.tl.ready)==len(self.tl.rows):
                    self.config["finished"] = True
                self.message(f"End of {self.lib.book.title}. Press Play to start again.")
        self.draw()
        self.save()

    def marks(self):
        marks = self.lib.bookmarks()
        if self.audition:
            marks = [m for m in marks if m["chapter"] in self.comparison.PLAYABLE]
        self.places = {(m["passage"],m["sample"]):m for m in marks}
        self.update_icon()
        self.bookmarks.setText(f"Bookmarks  {len(marks)}")
        return marks

    def update_icon(self):
        saved = bool(self.tl and (self.location[0],self.relative()) in self.places)
        if saved!=self.saved:
            self.saved = saved
            describe(self.add,"saved" if saved else "bookmark",
                     "Saved · Open bookmarks" if saved else "Add bookmark  ·  Ctrl+B")

    def add_mark(self):
        if self.saved:
            return self.places[self.location[0],self.relative()]
        mark = self.lib.bookmark(self.location[0],self.relative())
        self.marks()
        self.message(f'Bookmark saved   ·   {mark["chapter"]}   ·   Page {mark["page"]}')
        return mark

    def bookmark_action(self):
        if self.saved:
            Bookmarks(self).exec()
        else:
            self.add_mark()

    def report(self,note=None):
        self.pause()
        a,b = self.selection or self.held or self.tl.interval("Word",self.location)
        spans = []
        i = self.tl.locate(a)[0]
        while a<b:
            start,end = self.tl.offset[i:i+2]
            spans.append((i,a-start,min(end,b)-start))
            a,i = end,i+1
        if note is None:
            scope = "selected audio" if self.selection or self.held else "current word"
            note,ok = QInputDialog.getMultiLineText(self,"Report a sound issue",
                                                    f"What did you hear in the {scope}?")
            if not ok:
                return
        issue = self.lib.report(note,spans)
        self.message("Saved with the exact recording and sample range in Book Player.")
        return dict(issue=issue["id"])

    def open_mark(self,mark):
        require(mark["edition"]==self.lib.key and mark["revision"]==self.lib.meta("revision"),
                "Bookmark belongs to another audiobook")
        require(mark["passage"] in self.tl.ready,"Continue preparation to restore this recording.")
        self.go(mark["passage"],mark["sample"])

    def control(self,**args):
        from .remote import dispatch
        return dispatch(self,**args)

    def closeEvent(self,event):
        self.timer.stop()
        QApplication.instance().removeEventFilter(self)
        try:
            self.out.pause()
            self.save()
        except Exception as exc:
            QMessageBox.warning(self,"Could not save listening position",str(exc))
        if self.pipe:
            self.pipe.close()
        event.accept()


def create_application():
    # Match the Start shortcut before Qt creates a window for the pythonw host.
    if sys.platform=="win32":
        identify = ctypes.WinDLL("shell32",winmode=0x800).SetCurrentProcessExplicitAppUserModelID
        identify.argtypes = [ctypes.c_wchar_p]
        identify.restype = ctypes.c_long
        result = identify(APP_ID)
        if result<0:
            raise OSError(f"Book Player taskbar identity failed (0x{result & 0xffffffff:08X})")
    app = QApplication.instance() or QApplication([])
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    return app


def launch(lib, *, audition=False):
    app = create_application()
    desk = Player(lib,audition=audition)
    desk.show()
    return app.exec()
