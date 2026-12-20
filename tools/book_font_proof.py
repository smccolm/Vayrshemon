"""Compare an existing native file in both renderers without editing the publication."""
import argparse
from contextlib import contextmanager
import json
import time
from pathlib import Path
from PySide6.QtWidgets import QApplication
from Reader import storage
from Reader.render import Engine, read_image
from vayrshemon import pages
from vayrshemon.file_api import FileSession


@contextmanager
def without_windows_fonts():
    """Simulate removal of the recorded faces, including absolute paths outside WINDIR."""
    from unittest.mock import patch
    from vayrshemon import book_fonts
    real=book_fonts.matches
    def available(path,sha):
        return sha not in book_fonts.ROLES and real(path,sha)
    with patch.object(book_fonts,'matches',available), patch.object(book_fonts,'windows_candidates',return_value=()):
        yield


def run(path, numbers, full=False):
    path=Path(path).resolve()
    sha=storage.file_hash(path)
    book=FileSession(storage.ROOT,recovery=False,source_fonts=False)
    book.log.emit=lambda *a,**k:None
    book.remember=lambda *_:None
    start=time.monotonic()
    with book.reuse_open_preflight():
        pre=book.preflight(path)
        assert not pre['missingFonts'],pre
        result=book.open(path,advance_revision=False)
    assert result['fontCompatibility']==pre['fontCompatibility']
    print('Workbench',path.name,round(time.monotonic()-start,2),result['fontCompatibility'],flush=True)
    start=time.monotonic()
    cache=storage.build(path)
    engine=Engine(cache['cache'])
    rows=[]
    try:
        assert engine.index.selection.details()==book.font_compatibility
        if book.font_compatibility:
            assert not book.saved_path
            assert Path(book.migrated_from)==path
        for n in numbers or [1,len(book.state['pages'])//2+1,len(book.state['pages'])]:
            for palette in (['white','black','color'] if full else ['white']):
                for view in (['one','two'] if full else ['two']):
                    book.view.update(mode='color' if palette=='color' else 'mono',
                                     monochromePaper='black' if palette=='black' else 'white')
                    pid=book.state['pages'][n-1]['pageId']
                    expected,_=pages.render(book,page_id=pid,mode=book.view['mode'],dpi=62.4,page_mode=view,reading=True)
                    t=time.monotonic()
                    first=engine.render(n,palette,view,.65)
                    second=engine.render(n,palette,view,.65)
                    assert second['cached']
                    actual=read_image(first['path'])
                    equal=actual.size()==expected.size() and bytes(actual.constBits())==bytes(expected.constBits())
                    rows.append(dict(page=n,palette=palette,view=view,identical=equal,
                                     cached=first['cached'],ms=first['milliseconds'],warmMs=second['milliseconds']))
                    print(n,palette,view,equal,round(time.monotonic()-t,2),flush=True)
                    if not equal:
                        raise ValueError('RENDER_DIFFERENCE: '+str(rows[-1]))
    finally:
        engine.index.close()
        book.finish()
    assert sha==storage.file_hash(path)
    return dict(file=path.name,sha256=sha,unchanged=True,pages=pre['pages'],compatibility=pre['fontCompatibility'],
                effectiveKey=engine.index.selection.key,indexMs=cache['milliseconds'],checks=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('--pages',nargs='+',type=int)
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--without-windows-fonts',action='store_true',
                        help='Hide the two known Times revisions and Malgun from both resolvers')
    args=parser.parse_args()
    app=QApplication.instance() or QApplication([])
    if args.without_windows_fonts:
        with without_windows_fonts():
            report=run(args.path,args.pages,args.full)
    else:
        report=run(args.path,args.pages,args.full)
    report['windowsBookFontsMasked']=args.without_windows_fonts
    out=storage.ROOT/'.local/book-fonts/proofs'
    out.mkdir(parents=True,exist_ok=True)
    (out/(report['sha256']+'-'+report['effectiveKey'][:10]+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
