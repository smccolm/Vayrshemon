"""Listening controls for Speech Engine."""
from pathlib import Path

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QPainter, QColor, QPolygon
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                               QLabel, QPushButton, QSpinBox)

from ..voice import RATE
from .composition import roman

STYLE = """
QWidget {font: 10.5pt 'Segoe UI'; color:#203d36; background:#f7f5ef}
QLabel {background:transparent}
QLabel#wordmark {font: bold 26pt 'Georgia'; color:#174b41}
QLabel#sub {font: bold 9pt 'Segoe UI'; color:#59756e}
QLabel#heading {font: bold 15pt 'Georgia'}
QLabel#muted {color:#4e6864; font: 10pt 'Segoe UI'}
QLabel#tag {color:#986138; font-weight:600}
QLabel#elapsed {color:#203d36; font-weight:600; font-size:10pt}
QToolButton {border:1px solid transparent; background:transparent; border-radius:6px; padding:0}
QToolButton:hover, QToolButton:focus {border-color:#a3bcb2; background:#e4ede6}
QToolButton:checked, QToolButton:pressed {background:#d1e7dc; border-color:#699a89}
QToolButton#play {background:#1d594b; border-radius:19px}
QToolButton#play:hover, QToolButton#play:focus {background:#337565; border-color:#76a899}
QSlider::groove:horizontal {height:5px; border-radius:2px; background:#cbd7d0}
QSlider::sub-page:horizontal {background:#297663; border-radius:2px}
QSlider::handle:horizontal {background:#205e50; width:14px; margin:-5px 0; border-radius:7px}
QSlider::handle:horizontal:hover, QSlider::handle:horizontal:focus {background:#398c74}
QPushButton, QComboBox, QPlainTextEdit, QListWidget, QSpinBox {
 background:#fffefa; border:1px solid #c8d2c9; border-radius:7px; padding:8px}
QComboBox, QPushButton {min-height:21px; padding:6px 11px}
QComboBox::drop-down {border:0; width:24px}
QComboBox {padding-right:26px}
QComboBox QAbstractItemView {selection-background-color:#226053; selection-color:white}
QPushButton {font-weight:600}
QPushButton:hover, QPushButton:focus {border-color:#316758; background:#e9f0eb}
QPushButton:checked {background:#cce6d9; border-color:#337562; color:#144c3c}
QPushButton#primary {background:#1d594b; color:white; border-color:#1d594b}
QPushButton#primary:hover {background:#317462}
QPushButton:disabled, QComboBox:disabled, QPushButton#primary:disabled {
 background:#f0efe9; color:#788984; border-color:#e2e2db}
QPlainTextEdit:focus {border:1px solid #1d594b}
QSpinBox#speedPercent {padding:4px 3px; font:600 10pt 'Segoe UI'}
QSpinBox#speedPercent:focus {border:1px solid #1d594b}
QSpinBox#boundary {padding:6px; padding-right:22px}
QSpinBox#boundary::up-button,QSpinBox#boundary::down-button {width:20px; border:0; background:#e4eee7}
QSpinBox#boundary::up-button:hover,QSpinBox#boundary::down-button:hover {background:#c4ddd0}
QListWidget {padding:5px; outline:none; font:12pt 'Georgia'}
QListWidget::item {padding:12px 8px; border-radius:5px; border-bottom:1px solid #efeee7}
QListWidget::item:selected {background:#d8ebe1; color:#144c3c}
QListWidget::item:hover:!selected {background:#f3f2ed}
QLabel#notice {background:#e5ede7;padding:9px 12px;border-radius:6px}
QToolTip {color:#203d36; background:#fffefa; padding:6px}
"""


def label(text, style="muted"):
    item = QLabel()
    item.setTextFormat(Qt.PlainText)
    item.setText(text)
    item.setObjectName(style)
    return item


def button(text, fn, primary=False):
    item = QPushButton(text)
    if primary:
        item.setObjectName("primary")
    item.clicked.connect(lambda: fn())
    return item


def clock(sample):
    minutes, tenths = divmod(round(sample*10/RATE),600)
    return f"{minutes}:{tenths/10:04.1f}"


class Dropdown(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#537569"))
        x,y = self.width()-15,self.height()//2
        p.drawPolygon(QPolygon([QPoint(x-4,y-2),QPoint(x,y+3),QPoint(x+4,y-2)]))
        p.end()


class Selection(QDialog):
    def __init__(self, parent, path, book):
        super().__init__(parent)
        self.setWindowTitle("Choose a passage")
        self.setMinimumWidth(570)
        form = QFormLayout(self)
        form.setContentsMargins(20,18,20,20)
        form.addRow(label(path.stem[:54],"heading"))
        self.pages = {}
        for key,unit in book.units.items():
            if key.startswith(("nav/","aid/")):
                continue
            for page in dict.fromkeys(s.page for s in unit.spans):
                self.pages.setdefault(page,[]).append(key)
        self.page = QSpinBox()
        self.page.setRange(1,book.pages)
        self.page.setValue(min(self.pages,default=1))
        form.addRow("Native page", self.page)
        self.first = Dropdown()
        self.first.setFixedWidth(390)
        self.count = QSpinBox()
        self.count.setRange(1,12)
        form.addRow("Begin with", self.first)
        form.addRow("Passages to read", self.count)
        self.companion = None
        if book.layout=="letter":
            def choose_companion():
                if self.companion:
                    self.companion = None
                    pick.setText("Pair a four-column .vay…")
                else:
                    name,_ = QFileDialog.getOpenFileName(self,"Choose the four-column edition",
                                                        str(path.parent.parent),"Manuscript (*.vay)")
                    if name:
                        self.companion = Path(name)
                        pick.setText("Remove   ·   "+self.companion.stem[:35])
                pick.setToolTip(str(self.companion or "Match this reading to a progressive manuscript"))
            pick = button("Pair a four-column .vay…",choose_companion)
            pick.setAutoDefault(False)
            form.addRow("Optional companion",pick)
        self.preview = label("")
        self.preview.setWordWrap(True)
        self.preview.setMinimumHeight(70)
        self.preview.setMaximumWidth(520)
        form.addRow(self.preview)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        ok = buttons.button(QDialogButtonBox.Ok)
        ok.setText("Create reading")
        form.addRow(buttons)

        def refresh():
            self.first.clear()
            for key in self.pages.get(self.page.value(),[]):
                self.first.addItem(key+"    "+roman(book.units[key].text[:50]),key)
            ok.setEnabled(self.first.count()>0)
            preview()

        def preview():
            key = self.first.currentData()
            self.preview.setText(roman(book.units[key].text[:240]) if key else
                                 "No native passage begins or continues here. Try another page.")

        self.page.valueChanged.connect(refresh)
        self.first.currentIndexChanged.connect(preview)
        refresh()
