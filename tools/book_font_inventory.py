"""Read-only font inventory. Keep private file names and counts under .local."""
import argparse
import base64
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import zlib

from fontTools.ttLib import TTFont
from vayrshemon.book_fonts import ROOT, ROLES, VERSION, bundled, catalog
from vayrshemon.native_storage import MAX_FILE_BYTES, MAX_EXPANDED_BYTES


def pages(payload):
    """Read individual page objects from an authenticated native envelope without a giant object tree."""
    if 'state' in payload:
        yield from payload['state']['pages']
        return
    item = payload.pop('stateEncoding')
    size = item['expandedBytes']
    if not 0 < size <= MAX_EXPANDED_BYTES or item['codec'] != 'zlib-json-v1':
        raise ValueError('Unsupported native envelope')
    decoder=zlib.decompressobj()
    data=decoder.decompress(base64.b64decode(item['data'],validate=True),size+1)
    if len(data)!=size or not decoder.eof or decoder.unused_data or hashlib.sha256(data).hexdigest()!=item['sha256']:
        raise ValueError('Incorrect native state checksum')
    del item
    pos=data.index(b'"pages":[')+len(b'"pages":[')
    parse=json.JSONDecoder().raw_decode
    while True:
        end=data.find(b'},{"pageId":',pos)
        if end<0 or end-pos>2**22:
            end=min(pos+2**22,len(data))
        while True:
            try:
                text=data[pos:end+1].decode('utf-8',errors='ignore')
                page,n=parse(text)
                break
            except ValueError:
                if end>=len(data):
                    raise
                end=min(len(data),end+2**22)
        pos+=len(text[:n].encode('utf8'))
        yield page
        if data[pos:pos+1]==b']':
            return
        if data[pos:pos+1]!=b',':
            raise ValueError('Unsupported page separator')
        pos+=1


def scan(path):
    if path.stat().st_size>MAX_FILE_BYTES:
        raise ValueError('Document too large')
    raw=path.read_bytes()
    sha=hashlib.sha256(raw).hexdigest()
    payload=json.loads(raw)
    del raw
    ids=[f['sha256'] for f in payload['engine']['fonts']]
    roles=ROLES | {src['sha256']:role for role,src in catalog().items()}
    used={h:Counter() for h in ids if h in roles}
    literal=next((k for k in used if roles[k]=='companion'),None)
    with TTFont(ROOT/'data/runtime-fonts/Thimfora_79.ttf') as face:
        master=face.getBestCmap()
    for number,page in enumerate(pages(payload),1):
        for frame in page['frames']:
            doc=frame['content']['document']
            styles={s['styleId']:(s.get('fontId') or '')[5:69] for s in doc['styles']}
            for story in doc['stories']:
                for block in story['blocks']:
                    for r in block['runs']:
                        fid=styles.get(r['styleId'])
                        text=r.get('sourceText',r.get('text',''))
                        if fid in used:
                            used[fid].update(text)
                        elif literal and 'Letter' in path.parent.name and number>1:
                            used[literal].update(c for c in text if not c.isspace() and ord(c) not in master)
    return dict(path=path.relative_to(ROOT).as_posix(),sha256=sha,pages=number,fonts=ids,usage=used)


def coverage(path):
    """Verify both cmap coverage and actual private Qt glyph selection."""
    from PySide6.QtGui import QFont, QTextLayout
    from PySide6.QtWidgets import QApplication
    from tools.book_font_specimen import Log
    from vayrshemon.fonts import FontRegistry
    app=QApplication.instance() or QApplication([])
    registry=FontRegistry(ROOT,Log())
    rows=[json.loads(line) for line in path.read_text(encoding='utf8').splitlines()]
    if not rows:
        raise ValueError('Empty inventory')
    roles=ROLES | {src['sha256']:role for role,src in catalog().items()}
    report=dict(bundle=VERSION,files=len(rows),pages=sum(row['pages'] for row in rows),roles={})
    for role in ('companion','signs'):
        source=bundled(role)
        face=registry.register(source['path'],source['sha256'])
        counter=Counter()
        declared=used=0
        for row in rows:
            entries=[values for key,values in row['usage'].items() if roles[key]==role]
            declared+=bool(entries)
            used+=any(entries)
            for values in entries:
                counter.update(values)
        font=QFont(face.family)
        font.setPixelSize(19)
        font.setStyleStrategy(QFont.StyleStrategy.NoFontMerging)
        missing=[f'U+{ord(c):04X}' for c in sorted(counter) if ord(c) not in face.cmap]
        for c in sorted(counter):
            layout=QTextLayout(c,font)
            layout.beginLayout()
            layout.createLine().setLineWidth(2048)
            layout.endLayout()
            if any(run.rawFont().familyName()!=face.family or 0 in run.glyphIndexes() for run in layout.glyphRuns()):
                raise ValueError(f'Unexpected Qt face or glyph for {role} U+{ord(c):04X}')
        report['roles'][role]=dict(sha256=face.sha256,declaredIn=declared,usedIn=used,
                                  distinct=len(counter),occurrences=sum(counter.values()),missing=missing)
    return report


def verify_inventory(path):
    report=coverage(path)
    path.with_suffix('.coverage.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,indent=2))
    if any(r['missing'] for r in report['roles'].values()):
        raise SystemExit('Uncovered book characters')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--archive',type=Path,help='Explicit folder under Saves to scan separately')
    parser.add_argument('--check',type=Path,help='Recheck an existing JSONL inventory against the installed fonts')
    args=parser.parse_args()
    if args.check:
        return verify_inventory(args.check)
    base=ROOT/'Saves'
    output=ROOT/'.local/book-fonts'
    output.mkdir(exist_ok=True,parents=True)
    paths=sorted(args.archive.rglob('*.vay')) if args.archive else sorted(
        p for d in base.iterdir() if d.is_dir() and d.name!='Archive'
        for p in d.rglob('*.vay') if not {'Archive','Working'}.intersection(p.parts))
    name='archive' if args.archive else 'inventory'
    with ProcessPoolExecutor(max_workers=args.workers) as executor, (output/(name+'.jsonl')).open('w',encoding='utf8') as stream:
        futures={p:executor.submit(scan,p) for p in paths}
        failures=[]
        for i,(path,future) in enumerate(futures.items(),1):
            try:
                stream.write(json.dumps(future.result(),ensure_ascii=False)+'\n')
                stream.flush()
            except Exception as e:
                print('Failed',path,repr(e),flush=True)
                failures.append(path)
            if i%10==0 or i==len(paths):
                print(i,'of',len(paths),flush=True)
    if failures:
        raise SystemExit('Incomplete inventory')
    verify_inventory(output/(name+'.jsonl'))


if __name__=='__main__':
    main()
