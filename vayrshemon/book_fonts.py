"""Font resolution for book views. Never register a replacement under the old hash."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import os

TIMES = '931c5de5c70401d9324d5014c123802b4fb753000360ceb2f56c589403cd58c5'
TIMES_9818 = '0bf1b21b27b370039b60eca23d532c3fe3fb308750d8f13816db70a6cb666804'
MALGUN = '7a183cf1c6c56b9609fcc16eda8b5229fbc11758a21e669ec00343239b02192f'
OLD_EXTRAS = {'1b4ca056b0b1c80575db27185ca5fe6a952dfa50bf7da925dea513d1053218ad',
              'e873883787e06ad11021eaa3a814dddc1ae3bcc3dafd34ee0ab61c04cdbab02d'}
ROLES = {TIMES:'companion', TIMES_9818:'companion', MALGUN:'signs'}
VERSION = 'book-fonts-1'
ROOT = Path(__file__).resolve().parents[1]


def font_id(sha):
    return 'font:' + sha + ':0'


def matches(path, sha):
    try:
        path = Path(path)
        if not path.is_file() or path.stat().st_size > 64*1024*1024:
            return False
        with path.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest() == sha
    except OSError:
        return False


def source(path, sha):
    return dict(fontId=font_id(sha), sha256=sha, path=str(path))


def catalog(root=ROOT):
    folder = Path(root)/'data/book-fonts'
    file = folder/'manifest.json'
    if not file.exists():
        return {}
    manifest = json.loads(file.read_text(encoding='utf8'))
    if manifest['version'] != VERSION:
        raise ValueError('Unsupported book font bundle')
    result = {}
    for row in manifest['fonts']:
        name = row['file']
        if Path(name).name != name or not name.endswith('.ttf') or row['role'] in result:
            raise ValueError('Invalid book font manifest')
        result[row['role']] = source(folder/name, row['sha256'])
    if set(result)!={'companion','signs'}:
        raise ValueError('Incomplete book font manifest')
    return result


def bundled(role, root=ROOT):
    record = catalog(root)[role]
    if not matches(record['path'],record['sha256']):
        raise ValueError('BOOK_FONT_BUNDLE_DAMAGED: ' + record['path'])
    return record


def windows_candidates(sha):
    windows = os.environ.get('WINDIR')
    if not windows or sha not in ROLES:
        return
    win = Path(windows)
    if sha == MALGUN:
        yield win/'Fonts/malgun.ttf'
    else:
        yield win/'Fonts/times.ttf'
        yield from sorted((win/'WinSxS').glob('*_microsoft-windows-f*etype-timesnewroman_*/times.ttf'))


def exact_path(root, path, sha):
    """Recover an exact known asset even from a retired component-store path."""
    candidate = Path(path)
    if sha in ROLES:
        if matches(candidate,sha):
            return candidate
        for p in windows_candidates(sha):
            if matches(p,sha):
                return p
    for f in catalog(root).values():
        if sha == f['sha256'] and not candidate.exists():
            return Path(f['path'])
    return candidate


def unused_extras(state):
    """Only remove unused historical template declarations, never arbitrary missing fonts."""
    ids = {f['fontId'] for f in state['fontSources'] if f['sha256'] in OLD_EXTRAS or f['sha256']==MALGUN}
    if not ids:
        return []
    for p in state['pages']:
        for f in p['frames']:
            doc = f['content']['document']
            ids.difference_update(v['fontId'] for v in doc['fonts'] if v['fontId']!=font_id(MALGUN))
            ids.difference_update(v.get('fontId') for v in doc['styles'] if v.get('fontId')!=font_id(MALGUN))
            sign_styles={v['styleId'] for v in doc['styles'] if v.get('fontId')==font_id(MALGUN)}
            if sign_styles and (any(v.get('parentStyleId') in sign_styles for v in doc['styles']) or
                    any(r['styleId'] in sign_styles or r.get('sourceFontSha256')==MALGUN
                        for story in doc['stories'] for b in story['blocks'] for r in b['runs'])):
                ids.discard(font_id(MALGUN))
            if not ids:
                return []
    for key in ('paint','recipe','styles','typesetting'):
        value = str(state.get(key))
        ids = {i for i in ids if i.split(':')[1] not in value}
    return sorted(ids)


def _map_fields(data, changes):
    if isinstance(data,dict):
        for key,item in data.items():
            if key in ('fontId','font_id','sourceFontId','glowFontId','interiorFontId') and item in changes:
                data[key] = changes[item]['fontId']
                if key=='fontId' and 'sha256' in data:
                    data['sha256'] = changes[item]['sha256']
            elif key == 'sourceFontSha256' and font_id(item) in changes:
                data[key] = changes[font_id(item)]['sha256']
            elif isinstance(item,(dict,list)):
                _map_fields(item,changes)
    elif isinstance(data,list):
        for item in data:
            _map_fields(item,changes)


def _unique(records):
    return list({f['fontId']:f for f in records}.values())


@dataclass
class Selection:
    sources: list
    changes: dict
    missing: list
    omitted: list

    @property
    def key(self):
        return hashlib.sha256(json.dumps([VERSION,[(f['fontId']) for f in self.sources],
            sorted((k,v['fontId']) for k,v in self.changes.items()),self.omitted,
            [v['fontId'] for v in self.missing]],sort_keys=True).encode()).hexdigest()

    def details(self):
        details=[dict(original=k,effective=v['fontId'],face=Path(v['path']).name,
                      role=ROLES[k[5:69]],reason='supported-revision' if v['sha256']==TIMES_9818 else 'bundled',
                      evidence='font identity and coverage',reviewBeforePrint=True)
                 for k,v in self.changes.items()]
        details.extend(dict(original=k,effective=None,face=None,reason='unused-declaration',
                            evidence='no active reference',reviewBeforePrint=False) for k in self.omitted)
        return details

    def page(self,page):
        if not self.changes and not self.omitted:
            return
        for f in page['frames']:
            d = f['content']['document']
            if self.omitted:
                unused={s['styleId'] for s in d['styles'] if s.get('fontId') in self.omitted}
                d['styles']=[s for s in d['styles'] if s['styleId'] not in unused]
                d['fonts']=[r for r in d['fonts'] if r['fontId'] not in self.omitted]
                for key in unused:
                    f['content'].get('styleFeatures',{}).pop(key,None)
            if not self.changes:
                continue
            _map_fields(d['fonts'],self.changes)
            d['fonts'] = _unique(d['fonts'])
            _map_fields(d['styles'],self.changes)
            for story in d['stories']:
                for block in story['blocks']:
                    for run in block['runs']:
                        if run.get('sourceFontSha256') in ROLES:
                            _map_fields(run,self.changes)

    def apply(self,state):
        if self.missing:
            raise ValueError('MISSING_FONTS: '+json.dumps(self.missing))
        state['fontSources'] = [dict(f) for f in self.sources]
        if self.changes:
            for key in ('styles','paint','recipe'):
                _map_fields(state.get(key),self.changes)
            for config in state.get('typesetting',{}).get('frames',{}).values():
                _map_fields(config,self.changes)
            if 'paint' in state:
                paint = state['paint']
                paint['bindings'] = _unique(paint['bindings'])
        for page in state.get('pages',()):
            self.page(page)
        return state


def select(registry, state, overrides=None, *, extras=None, production=False):
    """Decide before opening. A supplied path is an explicit exact-byte request."""
    changes, missing, sources, omitted = {}, [], [], []
    overrides = overrides or {}
    for row in state['fontSources']:
        fid,sha = row['fontId'],row['sha256']
        if fid != font_id(sha):
            raise ValueError('FONT_ID_HASH_MISMATCH')
        explicit = fid in overrides
        if not explicit and (sha in OLD_EXTRAS or sha==MALGUN) and (production or not matches(row['path'],sha)):
            if extras is None:
                extras=unused_extras(state)
            if fid in extras:
                omitted.append(fid)
                continue
        if not explicit and production and sha in ROLES:
            chosen = bundled(ROLES[sha],registry.root)
        else:
            path = Path(overrides[fid]) if explicit else registry.document_path(row['path'],sha)
            if matches(path,sha) and not (production and sha in OLD_EXTRAS):
                sources.append(source(path,sha))
                continue
            if explicit or sha not in ROLES:
                missing.append(dict(row,path=str(path)))
                continue
            chosen = None
            if sha == TIMES:
                newer = next((p for p in windows_candidates(TIMES_9818) if matches(p,TIMES_9818)),None)
                if newer:
                    chosen = source(newer,TIMES_9818)
            if chosen is None and ROLES[sha] in catalog(registry.root):
                chosen = bundled(ROLES[sha],registry.root)
            if chosen is None:
                missing.append(row)
                continue
        changes[fid] = chosen
        sources.append(chosen)
    return Selection(_unique(sources),changes,missing,omitted)


def notice(details):
    if not details:
        return ''
    items=[]
    for row in details:
        short=row['original'][5:15]
        if row.get('effective'):
            old='Malgun Gothic' if row['original']==font_id(MALGUN) else 'Times New Roman'
            items.append(f"{old} ({short}) → {row['face']} ({row['effective'][5:15]})")
        else:
            items.append('Unused template font omitted ('+short+')')
    text='Compatibility view · '+', '.join(items)+'. Original unchanged.'
    if any(r.get('effective') for r in details):
        text+=' Line breaks may differ. Review before printing or saving a new edition.'
    return text


def issued_pdf(path):
    """Check both files on demand. A manifest cannot redirect the app elsewhere."""
    source=Path(path).resolve(strict=True)
    manifest=source.parent/'edition-manifest.json'
    if not manifest.is_file() or manifest.stat().st_size>16*1024*1024:
        return None
    record=json.loads(manifest.read_bytes())
    if not isinstance(record,dict) or not record.get('pdfSha256'):
        return None
    def verified(file,key):
        with file.open('rb') as stream:
            if key=='pdfSha256':
                if stream.read(5)!=b'%PDF-':
                    return False
                stream.seek(0)
            return hashlib.file_digest(stream,'sha256').hexdigest()==record.get(key)
    if verified(source,'nativeSha256'):
        for pdf in source.parent.glob('*.pdf'):
            if pdf.is_file() and not pdf.is_symlink() and verified(pdf,'pdfSha256'):
                return pdf
    return None


def show_issued_pdf(window,path):
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QMessageBox
    try:
        pdf=issued_pdf(path)
    except (OSError,ValueError):
        pdf=None
    if not pdf:
        QMessageBox.information(window,'Issued PDF',
            'No matching PDF could be verified against this edition’s manifest. The original book is unchanged.')
    elif not QDesktopServices.openUrl(QUrl.fromLocalFile(str(pdf))):
        QMessageBox.information(window,'Issued PDF','Open this verified file in a PDF viewer.\n'+str(pdf))


@lru_cache(maxsize=1)
def companion_id():
    return catalog()['companion']['fontId']


def signs_path():
    return Path(bundled('signs')['path'])


def production_punctuation(state):
    """Apply only to a new Letter volume's working copy of the reference."""
    record=bundled('companion')
    old={r['fontId']:record for r in state['fontSources'] if r['sha256'] in (TIMES,TIMES_9818)}
    sources=[r for r in state['fontSources'] if r['fontId'] not in old]
    Selection(_unique([*sources,record]),old,[],[]).apply(state)
    receipt(state)
    return record


def open_template(session, path=None):
    """Prepare a new book before any retired template font can be registered."""
    default=session.root/'data/book-fonts/four-column.json'
    if path is None or Path(path).resolve() in (default.resolve(),(session.root/'Saves/Archive/Black on white.vay').resolve()):
        from . import language
        state=json.loads(default.read_text(encoding='utf8'))
        state['language']=language.initial()
        for src in state['fontSources']:
            src['path']=str(session.root/src['path'])
    else:
        _,_,state,_=session.read_file(path)
    plan=select(session.fonts,state,production=True)
    plan.apply(state)
    if not any(r['fontId']==companion_id() for r in state['fontSources']):
        state['fontSources'].append(bundled('companion',session.root))
    session._restore(session.resolve_fonts(state,copy_state=False))
    session.fonts.publication_fonts=True
    session._state=session.capture()
    return session.fonts.faces[companion_id()]


def receipt(state,*,preserve_issued=False):
    hashes={f['sha256'] for f in state['fontSources']}
    legacy=hashes.intersection(ROLES)
    if legacy and preserve_issued:
        return dict(version='issued',fonts=sorted(hashes),roles={ROLES[h]:h for h in sorted(legacy)})
    if legacy or any('/windows/fonts/' in str(f['path']).replace('\\','/').lower()
                     or '/winsxs/' in str(f['path']).replace('\\','/').lower() for f in state['fontSources']):
        raise ValueError('A new edition contains a Windows book font')
    if hashes.intersection(OLD_EXTRAS):
        raise ValueError('A new edition retains a private template font')
    return dict(version=VERSION,fonts=sorted(hashes),
                roles={role:row['sha256'] for role,row in catalog().items() if row['sha256'] in hashes})


def proof_source(state):
    """Measure an existing edition without changing its stored declarations."""
    from .fonts import FontRegistry
    plan=select(FontRegistry(ROOT,None),state)
    for row in plan.sources:
        if row['sha256'] in (TIMES,TIMES_9818) or row['fontId']==companion_id():
            return row
    raise ValueError('Missing book punctuation font')


def verify(root=ROOT):
    from fontTools.ttLib import TTFont
    folder=Path(root)/'data/book-fonts'
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf8'))
    if not (folder/'OFL.txt').is_file():
        raise ValueError('Book font license missing')
    result={}
    for row in manifest['fonts']:
        role=row['role']
        path=Path(bundled(role,root)['path'])
        with TTFont(path) as face:
            if 'glyf' not in face or 'fvar' in face or len(face.getBestCmap())!=row['coverage']:
                raise ValueError('Invalid static book font '+role)
        result[role]=row['sha256']
    template=json.loads((folder/'four-column.json').read_text(encoding='utf8'))
    if result['companion'] not in {src['sha256'] for src in template['fontSources']}:
        raise ValueError('Book template needs rebuilding')
    for row in template['fontSources']:
        if not matches(Path(root)/row['path'],row['sha256']):
            raise ValueError('Template font is missing or damaged')
    return result
