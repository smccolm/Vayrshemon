"""A read-only view of the current progressive passage under Sound detail."""
from functools import lru_cache
from hashlib import sha256
import re

from PySide6.QtCore import Qt, Signal, QSize, QMimeData
from PySide6.QtGui import QFontDatabase, QColor, QTextCursor
from PySide6.QtWidgets import QWidget, QTextEdit, QGridLayout, QSizePolicy

from ..native import FONTS, ROOT, require
from .columns import passage
from .composition import roman
from .widgets import label


@lru_cache(maxsize=2)
def family(role):
    name = "Thimfora_79.ttf" if role=="script-master" else "transliteration 7.ttf"
    data = (ROOT/"data"/"runtime-fonts"/name).read_bytes()
    require(sha256(data).hexdigest()==FONTS[role], "Check the bundled manuscript fonts")
    key = QFontDatabase.addApplicationFontFromData(data)
    names = QFontDatabase.applicationFontFamilies(key)
    require(names, "Could not load the manuscript font")
    return names[0]


def column_text(text, *, thimfora=False):
    """Return the visible text and the Qt cursor position of every score boundary."""
    text = text.replace("\u2028","\n")
    hidden = set()
    if thimfora:
        # Square brackets are editorial. Omit the marks and their inside padding
        # only in Thimfora. A direction can span lines or continue in another row.
        for mark in re.finditer(r"\[[ \t]*|[ \t]*\]",text):
            hidden.update(range(*mark.span()))
    if not hidden and text.isascii():
        return text,range(len(text)+1)
    visible = []
    positions = [0]
    offset = 0
    for i,ch in enumerate(text):
        if i not in hidden:
            visible.append(ch)
            offset += 2 if ord(ch)>0xffff else 1  # Qt counts UTF-16 units.
        positions.append(offset)
    return "".join(visible),positions


class Cell(QTextEdit):
    picked = Signal(int)

    def __init__(self,title,font,size,*,transliterated=False):
        super().__init__()
        self.transliterated = transliterated
        self.interactive = False
        self.auto_scroll = True
        self.setAccessibleName(title)
        self.setReadOnly(True)
        self.setAcceptRichText(False)
        self.setFocusPolicy(Qt.NoFocus)
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet(f"""
            QTextEdit {{ font: {size}px '{font}'; padding: 0 8px; border: 0; background:#fffefa;
                        selection-background-color:#205e50; selection-color:white }}
            QScrollBar:vertical {{width:8px; background:#f4f5ef}}
            QScrollBar::handle:vertical {{background:#a7c1b7; min-height:12px; border-radius:4px}}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{height:0}}
        """)

    def createMimeDataFromSelection(self):
        text = self.textCursor().selectedText().replace("\u2029","\n")
        mime = QMimeData()
        mime.setText(roman(text) if self.transliterated else text)
        return mime

    def mouseDoubleClickEvent(self,event):
        if self.interactive and event.button()==Qt.LeftButton:
            self.picked.emit(self.cursorForPosition(event.position().toPoint()).position())
        else:
            super().mouseDoubleClickEvent(event)

    def highlight(self,span,*,context=False):
        if not span or self.positions[span[0]]==self.positions[span[1]]:
            self.setExtraSelections([])
            return
        left,right = (self.positions[n] for n in span)
        mark = QTextEdit.ExtraSelection()
        cursor = QTextCursor(self.document())
        cursor.setPosition(left)
        cursor.setPosition(right,QTextCursor.KeepAnchor)
        mark.cursor = cursor
        mark.format.setBackground(QColor("#e7f1ea" if context else "#ccebdd"))
        mark.format.setForeground(QColor("#103d34"))
        self.setExtraSelections([mark])
        if not self.auto_scroll:
            return
        cursor.setPosition(left)
        rect = self.cursorRect(cursor)
        if rect.top()<0 or rect.bottom()>=self.viewport().height():
            bar = self.verticalScrollBar()
            bar.setValue(bar.value()+rect.top())


class Progressive(QWidget):
    marked = Signal(list)

    def __init__(self,*,transliteration_title="Transliteration 7"):
        super().__init__()
        self.setAccessibleName("Four-column progressive edition")
        self.setMinimumHeight(85)
        self.setObjectName("progressive")
        self.setAttribute(Qt.WA_StyledBackground,True)
        self.setStyleSheet("#progressive {background:#cbd8cf; border:1px solid #cbd8cf}")
        grid = QGridLayout(self)
        grid.setContentsMargins(1,1,1,1)
        grid.setSpacing(0)
        grid.setHorizontalSpacing(1)
        self.cells = []
        self.headings = []
        self.row = self.current = None
        for i,(title,font,size) in enumerate((
                ("Vayrshemon",family("script-master"),37),
                (transliteration_title,family("transliteration"),19),
                ("Construction gloss","Georgia",17),
                ("Source text","Georgia",17))):
            heading = label(title,"sub")
            heading.setStyleSheet("QLabel#sub {color:#315d52; background:#e5ede7; padding:4px 12px}")
            self.headings.append(heading)
            grid.addWidget(heading,0,i)
            cell = Cell(title,font,size,transliterated=i==1)
            if i<2:
                cell.picked.connect(lambda pos,column=i:self.pick(pos,column))
            grid.addWidget(cell,1,i)
            grid.setColumnStretch(i,1)
            self.cells.append(cell)
        grid.setRowStretch(1,1)

    def sizeHint(self):
        return QSize(870,127)

    def load(self,info,words):
        self.rows = [passage(info,i,words) for i in range(len(info["cues"]))]
        self.row = self.current = None

    def set_origin(self,ref):
        origin = (f'Progressive pp. {ref["page"]}–{ref["page"]+1}  ·  {ref["unit"]}'
                  if ref else "No verified progressive passage for this recording.")
        for heading in self.headings:
            heading.setToolTip(origin)
        for cell in self.cells:
            cell.setToolTip("Double-click a word to mark its estimated sound." if cell.interactive else origin)

    def follow(self,index,sample):
        row = self.rows[index]
        if self.row is not row:
            self.row = row
            self.current = None
            for i,(cell,key) in enumerate(zip(self.cells,("native","native","gloss","source"))):
                text = row[key] if row[key] is not None else "No paired passage"
                visible,cell.positions = column_text(text,thimfora=i==0)
                cell.setPlainText(visible)
                cell.setExtraSelections([])
                cell.interactive = i<2 and bool(row["wordEstimates"])
            self.set_origin(row["progressive"])
        word = next((w for w in row["wordEstimates"] if w["sampleRange"][0]<=sample<w["sampleRange"][1]),None)
        current = word or row
        if current is self.current:
            return
        self.current = current
        span = current["nativeRange"]
        whole = not word and span==[0,len(row["native"])]
        for cell in self.cells[:2]:
            cell.highlight(None if whole else span)
        self.cells[2].highlight(current["glossRange"])
        context = current.get("sourceContext")
        self.cells[3].highlight(current.get("sourceRange") or context,context=bool(context))

    def pick(self,position,column=0):
        positions = self.cells[column].positions
        for w in self.row["wordEstimates"]:
            left,right = (positions[n] for n in w["nativeRange"])
            if left<right and left<=position<=right:
                self.marked.emit(w["sampleRange"])
                return
