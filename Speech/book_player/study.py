"""Four aligned passages stay in place while the spoken word moves through them."""
from PySide6.QtCore import QEvent, QSize, Qt, QTimer
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QToolButton

from ..engine.controls import icon
from ..engine.progressive import Progressive


FIELDS = ("native","native","gloss","source")
GAP = 18
ROWS = 4


def passage_group(timeline,index):
    """Anchor groups to the chapter so seeks and replays return to the same rows."""
    start,end = timeline.chapter(index)
    first = index-(index-start)%ROWS
    return range(first,min(first+ROWS,end))


def group_text(timeline,passages):
    """Combine the four columns and translate each passage's word offsets once."""
    row = timeline.display(passages.start)
    starts = []
    for i in passages[1:]:
        other = timeline.display(i)
        starts.append([len(row[f])+1 for f in FIELDS])
        offsets = {field:len(row[field])+1 for field in ("native","gloss","source")}
        # Milton's next phrase can begin in the preceding verse. Its English
        # lead is already on screen, so point back to it instead of repeating it.
        source = timeline.rows[i]["source"]
        offsets["source"] -= len(other["source"])-len(source)
        other["source"] = source
        for word in other["wordEstimates"]:
            for field,offset in offsets.items():
                key = field+"Range"
                if word[key]:
                    word[key] = [n+offset for n in word[key]]
            if word.get("sourceContext"):
                word["sourceContext"] = [n+offsets["source"] for n in word["sourceContext"]]
            row["wordEstimates"].append(word)
        for field in offsets:
            row[field] += "\n"+other[field]
    row["nativeRange"] = [0,len(row["native"])]
    return row,starts


class Study(Progressive):
    def __init__(self):
        super().__init__(transliteration_title="Transliteration")
        self.fullscreen = QToolButton()
        self.fullscreen.setIcon(icon("ellipsis"))
        self.fullscreen.setIconSize(QSize(20,20))
        self.fullscreen.setCursor(Qt.PointingHandCursor)
        self.fullscreen.setFixedSize(35,22)
        # Share the Source text header, keeping all four columns the same width.
        self.layout().addWidget(self.fullscreen,0,3,Qt.AlignRight | Qt.AlignVCenter)
        self.timeline = self.shown = self.active = None
        self.setMinimumHeight(210)
        self.syncing = False
        self.reflow = QTimer(self)
        self.reflow.setSingleShot(True)
        self.reflow.timeout.connect(self.align_rows)
        for cell in self.cells:
            # One visible scrollbar. Wheel and selection drags in any column
            # still drive the same document position.
            if cell is not self.cells[-1]:
                cell.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            cell.auto_scroll = False
            cell.verticalScrollBar().valueChanged.connect(self.scroll_to)
            cell.viewport().installEventFilter(self)

    def eventFilter(self,obj,event):
        if event.type()==QEvent.Resize and self.shown is not None:
            # Let all four viewports finish resizing, including any change
            # to the available width when the scrollbar appears.
            self.reflow.start(0)
        return super().eventFilter(obj,event)

    def scroll_to(self,y):
        if self.syncing:
            return
        self.syncing = True
        try:
            for cell in self.cells:
                cell.verticalScrollBar().setValue(y)
        finally:
            self.syncing = False

    def align_rows(self):
        """Set space before each passage without inserting padding characters."""
        if self.shown is None:
            return
        y = self.cells[0].verticalScrollBar().value()
        self.syncing = True
        try:
            docs = [cell.document() for cell in self.cells]
            for starts in self.starts:
                blocks = [doc.findBlock(pos) for doc,pos in zip(docs,starts)]
                # Measure after wrapping. Remove the old margin so a row can
                # shrink as well as grow when the window changes width.
                tops = [doc.documentLayout().blockBoundingRect(block).top()
                        - block.blockFormat().topMargin() for doc,block in zip(docs,blocks)]
                target = max(tops)+GAP
                for block,top in zip(blocks,tops):
                    fmt = block.blockFormat()
                    if fmt.topMargin()!=target-top:
                        fmt.setTopMargin(target-top)
                        QTextCursor(block).setBlockFormat(fmt)
            # Give shorter final passages the same scroll extent as the longest.
            heights = [doc.size().height()-doc.rootFrame().frameFormat().bottomMargin()
                       for doc in docs]
            bottom = max(heights)+docs[0].documentMargin()
            for doc,height in zip(docs,heights):
                frame = doc.rootFrame()
                fmt = frame.frameFormat()
                if fmt.bottomMargin()!=bottom-height:
                    fmt.setBottomMargin(bottom-height)
                    frame.setFrameFormat(fmt)
        finally:
            self.syncing = False
        self.scroll_to(y)
        self.reveal_word()

    def reveal_word(self):
        # Prefer native script when the translation moves a word so far that
        # the marks cannot all fit in the viewport at once.
        viewport = self.cells[0].viewport().height()
        top = bottom = None
        for cell in self.cells:
            for mark in cell.extraSelections():
                cursor = mark.cursor
                cursor.setPosition(cursor.selectionStart())
                rect = cell.cursorRect(cursor)
                a = min(top,rect.top()) if top is not None else rect.top()
                b = max(bottom,rect.bottom()+1) if bottom is not None else rect.bottom()+1
                if b-a<=viewport:
                    top,bottom = a,b
        if top is not None and (top<0 or bottom>viewport):
            self.scroll_to(self.cells[0].verticalScrollBar().value()+top)

    def show_at(self, timeline, index, pos):
        changed = self.timeline is not timeline or self.shown is None or index not in self.shown
        if changed:
            passages = passage_group(timeline,index)
            row,starts = group_text(timeline,passages)
            self.timeline,self.shown = timeline,passages
            self.rows = [row]
        moved = changed or self.active!=index
        if moved:
            self.active = index
            self.rows[0]["progressive"] = timeline.rows[index]["progressive"]
            if not changed:
                self.set_origin(self.rows[0]["progressive"])
        previous = self.current
        self.follow(0,pos)
        if changed:
            # Thimfora and transliteration share score offsets, but only the
            # latter displays editorial brackets. Align their actual text blocks.
            self.starts = [[cell.positions[n] for cell,n in zip(self.cells,start)]
                           for start in starts]
            self.scroll_to(0)
            self.align_rows()
        elif previous is not self.current:
            self.reveal_word()
        if moved and self.current is self.row:
            # A seek into silence or a passage awaiting audio has no word to reveal.
            cell = self.cells[0]
            cursor = QTextCursor(cell.document())
            if index!=self.shown.start:
                cursor.setPosition(self.starts[index-self.shown.start-1][0])
            rect = cell.cursorRect(cursor)
            if rect.top()<0 or rect.bottom()>=cell.viewport().height():
                self.scroll_to(cell.verticalScrollBar().value()+rect.top())
