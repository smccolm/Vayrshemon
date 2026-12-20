"""Render the bundled faces through the actual Qt registry and audit shaped glyphs."""
from pathlib import Path
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QTextLayout, QTextOption
from PySide6.QtWidgets import QApplication
from vayrshemon.book_fonts import ROOT,bundled
from vayrshemon.fonts import FontRegistry
from vayrshemon.reading import SCRIPT_SHA,ROMAN_SHA


class Log:
    def emit(self,*args,**kw):
        pass


def specimen(out):
    registry=FontRegistry(ROOT,Log())
    faces={role:registry.register(src['path'],src['sha256'])
           for role in ('companion','signs') for src in (bundled(role),)}
    faces.update(script=registry.resolve('font:'+SCRIPT_SHA+':0'),
                 transliteration=registry.resolve('font:'+ROMAN_SHA+':0'))
    image=QImage(1600,1460,QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor('white'))
    p=QPainter(image)
    p.setPen(QColor('#171717'))
    counts={}
    def line(role,size,y,text,x=84):
        face=faces[role]
        font=QFont(face.family)
        font.setPixelSize(size)
        font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        font.setStyleStrategy(QFont.StyleStrategy.NoFontMerging)
        layout=QTextLayout(text,font)
        opt=QTextOption()
        opt.setWrapMode(QTextOption.WrapMode.NoWrap)
        layout.setTextOption(opt)
        layout.beginLayout()
        row=layout.createLine()
        row.setLineWidth(10000)
        layout.endLayout()
        w=row.naturalTextWidth()
        if w>image.width()-x-60:
            raise ValueError(('Line too long',role,text,w))
        for run in layout.glyphRuns():
            if run.rawFont().familyName()!=face.family or 0 in run.glyphIndexes():
                raise ValueError(('Font substitution',role,text,run.rawFont().familyName()))
            counts[role]=counts.get(role,0)+len(run.glyphIndexes())
        layout.draw(p,QPointF(x,y-row.ascent()))
        return x+w
    try:
        line('companion',66,112,'Vayrshemon    /    Book fonts')
        p.fillRect(84,156,1432,2,QColor('#888888'))
        line('companion',34,227,'THIMFORA  79     ·     TRANSLITERATION  7')
        line('script',98,356,'Govis i marjoÙun i giktenv×’en')
        line('transliteration',54,450,'Govis i marjoÙun i giktenv×’en')
        p.fillRect(84,492,1432,1,QColor('#aaa'))
        line('companion',34,565,'COMPANION     ·     EDITORIAL MARKS AND QUANTITIES')
        line('companion',70,672,'“The well”  ‘road’  (orchard)  [folio]  …  —  –  -  /')
        line('companion',69,780,'½   ⅓   ⅕   ⅖   ⅗   ⅘   ⅙   ⅚     +   −   =   ÷   →   ◊')
        line('companion',52,881,'Āā   Ēē   Ėė   Ŧŧ   Ū   ſ    λόγος    Слово    שָׁלוֹם')
        line('companion',66,1006,'السَّلَامُ عَلَيْكُمْ     فارسی     می‌روم')
        p.fillRect(84,1080,1432,1,QColor('#aaa'))
        line('companion',34,1157,'SOURCE SIGNS     ·     ANGLE BRACKETS AND SOURCE TEXT')
        x=line('signs',62,1264,'〈')
        x=line('companion',58,1264,'editorial note',x)
        line('signs',62,1264,'〉',x)
        line('signs',69,1370,'《七》   「かき」   乃九㝢今人')
    finally:
        p.end()
    if not image.save(str(out)):
        raise OSError(out)
    return counts


if __name__=='__main__':
    app=QApplication.instance() or QApplication([])
    folder=ROOT/'.local/book-fonts'
    folder.mkdir(parents=True,exist_ok=True)
    print(specimen(folder/'Specimen.png'))
