"""A quiet, keyboard-accessible audiobook chooser for the running player."""
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFileDialog, QHBoxLayout, QLineEdit,
                               QListWidget, QListWidgetItem, QProgressBar, QVBoxLayout, QWidget)

from ..engine.widgets import label, button
from ..native import ROOT, require


def clock(seconds,long=False):
    minutes,s = divmod(seconds,60)
    h,m = divmod(minutes,60)
    return f"{h:02}:{m:02}:{s:02}" if long or h else f"{m:02}:{s:02}"


class Audiobooks(QDialog):
    def __init__(self,desk):
        super().__init__(desk)
        self.desk = desk
        self.setWindowTitle("Audiobook Library")
        self.setMinimumWidth(685)
        root = QVBoxLayout(self)
        root.setContentsMargins(20,18,20,18)
        root.setSpacing(12)
        header = QHBoxLayout()
        header.addWidget(label("Audiobook Library","heading"))
        header.addStretch()
        self.add = button("+  Add book…",lambda:self.attempt(self.pick))
        self.add.setAutoDefault(False)
        self.add.setToolTip("Add a .vay manuscript from Saves")
        header.addWidget(self.add)
        root.addLayout(header)
        self.search = QLineEdit()
        self.search.setAccessibleName("Search audiobooks by title")
        self.search.setPlaceholderText("Search by title")
        self.search.setClearButtonEnabled(True)
        self.search.setStyleSheet("QLineEdit { background:#fffefa; border:1px solid #c8d2c9;"
                                  "border-radius:6px; padding:8px 11px } QLineEdit:focus {border-color:#42836f}")
        root.addWidget(self.search)
        self.list = QListWidget()
        self.list.setAccessibleName("Audiobooks")
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setStyleSheet("QListWidget::item {padding:0; border-radius:4px; border-bottom:1px solid #d9e3db}"
                                "QListWidget::item:selected {background:#e7f1ea}")
        self.list.itemActivated.connect(lambda item:self.choose(item.data(Qt.UserRole)))
        root.addWidget(self.list,1)
        self.notice = label("","notice")
        self.notice.setWordWrap(True)
        self.notice.hide()
        root.addWidget(self.notice)
        self.search.textChanged.connect(self.filter)
        self.search.returnPressed.connect(self.first)
        QShortcut(QKeySequence.Find,self).activated.connect(self.search.setFocus)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2500)
        self.entries = None
        self.reload()
        self.resize(795,self.height())
        self.search.setFocus()

    def attempt(self,fn):
        try:
            self.notice.hide()
            fn()
        except Exception as exc:
            self.notice.setText(str(exc)[:250])
            self.notice.show()

    def pick(self):
        root = (ROOT/"Saves").resolve()
        path,_ = QFileDialog.getOpenFileName(self,"Add an audiobook from Saves",str(root),
                                             "Vayrshemon manuscripts (*.vay)")
        if path:
            source = Path(path).resolve()
            require(source.is_relative_to(root),"Choose a manuscript inside the project’s Saves folder.")
            self.add_source(source.relative_to(root).as_posix())

    def add_source(self,name):
        book = self.desk.shelf.add(name)
        lib = self.desk.shelf.open(book.id)
        self.search.clear()
        if not lib.meta("revision") and not self.busy(book.id):
            self.desk.run_job(lib,"index")
        self.reload()
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole)==book.id:
                self.list.setCurrentRow(i)
                self.list.scrollToItem(self.list.item(i))
                break

    def busy(self,key):
        proc = self.desk.jobs.get(key)
        return proc is not None and proc.poll() is None

    def refresh(self):
        try:
            self.reload()
        except Exception as exc:
            self.notice.setText(str(exc)[:250])
            self.notice.show()

    def job(self,entry):
        lib = self.desk.shelf.open(entry["id"])
        if entry["running"]:
            lib.set("pause",True)
        else:
            self.desk.run_job(lib,"prepare" if entry["passages"] else "index")
        self.reload()

    def choose(self,key,play=False):
        def switch():
            self.desk.open_book(key,play)
            self.accept()
        self.attempt(switch)

    def first(self):
        for i in range(self.list.count()):
            item = self.list.item(i)
            if not item.isHidden():
                self.choose(item.data(Qt.UserRole))
                break

    def filter(self):
        query = self.search.text().strip().casefold()
        found = False
        for i,e in enumerate(self.entries):
            match = query in e["title"].casefold()
            self.list.item(i).setHidden(not match)
            found |= match
        self.notice.setVisible(not found)
        if not found:
            self.notice.setText("No audiobooks match this title.")

    def reload(self):
        entries = self.desk.shelf.entries()["books"]
        for e in entries:
            if self.busy(e["id"]) and "error" not in e:
                e.update(running=True,state="Preparing" if e["passages"] else "Indexing")
        if entries==self.entries:
            return
        if self.entries is None or len(self.entries)!=len(entries):
            self.resize(self.width(),154+sum(130 if e.get("problem") else 107 for e in entries[:5]))
        key = self.list.currentItem().data(Qt.UserRole) if self.list.currentItem() else self.desk.lib.book.id
        y = self.list.verticalScrollBar().value()
        self.entries = entries
        self.list.clear()
        for e in entries:
            item = QListWidgetItem(self.list)
            item.setData(Qt.UserRole,e["id"])
            item.setData(Qt.AccessibleTextRole,e["title"])
            item.setSizeHint(QSize(1,128 if e.get("problem") else 105))
            self.list.setItemWidget(item,self.row(e))
            if e["id"]==key:
                self.list.setCurrentItem(item)
        self.filter()
        self.list.verticalScrollBar().setValue(y)

    def row(self,e):
        key = e["id"]
        row = QWidget()
        row.setStyleSheet("QWidget {background:transparent} QPushButton {background:#fffefa}"
                          "QPushButton#primary {background:#1d594b} QPushButton#primary:hover {background:#317462}"
                          "QPushButton#name {background:transparent; border:0; text-align:left; padding:0;"
                          "font:bold 13pt 'Georgia'; color:#174b41} QPushButton#name:hover {text-decoration:underline}")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(13,9,13,9)
        details = QVBoxLayout()
        details.setSpacing(3)
        layout.addLayout(details,1)
        top = QHBoxLayout()
        top.setSpacing(12)
        details.addLayout(top)
        title = button("",lambda:self.choose(key))
        title.setObjectName("name")
        title.ensurePolished()
        title.setText(title.fontMetrics().elidedText(e["title"],Qt.ElideRight,315).replace("&","&&"))
        title.setToolTip(e["title"])
        title.setAccessibleName("Open "+e["title"]+" paused")
        title.setEnabled(bool(e.get("passages")))
        top.addWidget(title)
        if key==self.desk.lib.book.id:
            top.addWidget(label("Current","sub"))
        top.addStretch()
        if "error" in e:
            details.addWidget(label(e["error"],"tag"))
            return row
        count = e["bookmarks"]
        position = e["chapter"] or ("Checking manuscript" if e["running"] else "No recording yet")
        page = f'   ·   Page {e["page"]}' if e["page"] else ""
        place = label("")
        place.setToolTip(position)
        edition = {"letter":"Letter","parallel":"Four-column"}.get(e["layout"])
        edition = edition+"   ·   " if edition else ""
        place.setText(edition+place.fontMetrics().elidedText(position,Qt.ElideRight,177)
                      +page+f"   ·   {count} bookmark"+("" if count==1 else "s"))
        details.addWidget(place)
        line = QHBoxLayout()
        line.setSpacing(9)
        details.addLayout(line)
        line.addWidget(label(e["state"],"sub"))
        if e["elapsed"] is not None:
            bar = QProgressBar()
            bar.setAccessibleName("Listening progress")
            bar.setTextVisible(False)
            bar.setRange(0,max(1,e["seconds"]))
            bar.setValue(e["elapsed"])
            bar.setFixedSize(137,5)
            bar.setStyleSheet("QProgressBar {background:#ccdbd2; border:0; border-radius:2px}"
                              "QProgressBar::chunk {background:#277660; border-radius:2px}")
            line.addWidget(bar)
            line.addWidget(label(clock(e["elapsed"],e["seconds"]>=3600)+" / "+clock(e["seconds"])))
        elif e["passages"]:
            line.addWidget(label(f'{e["prepared"]:,} / {e["passages"]:,} passages prepared'))
        line.addStretch()
        if e["problem"]:
            warning = label("","tag")
            warning.setText(warning.fontMetrics().elidedText(e["problem"],Qt.ElideRight,385))
            warning.setToolTip(e["problem"])
            details.addWidget(warning)
        if e["elapsed"] is None and (e["running"] or not e["passages"]
                                      or e["prepared"]+e["blocked"]<e["passages"]):
            action = ("Pause" if e["running"] else "Continue" if e["prepared"] else
                      "Prepare book" if e["passages"] else "Retry")
            job = button(action,lambda:self.attempt(lambda:self.job(e)))
            job.setEnabled(not e["running"] or bool(e["passages"]))
            if not job.isEnabled():
                job.setText("Indexing…")
            layout.addWidget(job)
        if e["playable"]:
            action = "Play again" if e["finished"] else "Resume" if e["started"] else "Play"
            if key==self.desk.lib.book.id and self.desk.out.playing:
                action = "Listening"
            play = button(action,lambda:self.choose(key,True),True)
            play.setMinimumWidth(95)
            play.setAccessibleName(action+" "+e["title"])
            layout.addWidget(play)
        for control in row.findChildren(type(title)):
            control.setAutoDefault(False)
        return row
