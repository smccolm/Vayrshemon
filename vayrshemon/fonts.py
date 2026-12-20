"""File identities and private, process-only Qt font registrations."""
from dataclasses import dataclass
import hashlib
import os
from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont
from PySide6.QtCore import QByteArray
from PySide6.QtGui import QFont, QFontDatabase, QRawFont

from tools.m0.common import load_json
from . import bundled_fonts


@dataclass
class Face:
    font_id: str
    sha256: str
    path: Path
    family: str
    original_family: str
    qt_id: int
    data: bytes
    glyph_order: list
    cmap: dict
    metrics: dict
    units_per_em: int
    table_hashes: dict

    def raw(self, pixel_size):
        raw = QRawFont(QByteArray(self.data), pixel_size, QFont.HintingPreference.PreferNoHinting)
        if not raw.isValid():
            raise ValueError('FONT_RAW_LOAD_FAILED: ' + self.font_id)
        return raw


class FontRegistry:
    def __init__(self, root, diagnostics):
        self.root = Path(root)
        self.diagnostics = diagnostics
        self.faces = {}
        self.by_family = {}
        self.records = {entry['fontId']: entry for entry in load_json(self.root / 'data/fonts.json')['fonts']}
        self.bundled = bundled_fonts.records(self.root)
        self.recipe = None
        self._raw_cache = {}

    def register(self, path, expected_sha=None):
        path = Path(path).resolve(strict=True)
        if path.stat().st_size > 64 * 1024 * 1024:
            raise ValueError('FONT_TOO_LARGE: limit is 64 MiB')
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if expected_sha and sha != expected_sha:
            raise ValueError('FONT_HASH_MISMATCH: ' + str(path))
        identity = f'font:{sha}:0'
        if identity in self.faces:
            # The exact same bytes may have moved. Resolution must follow the
            # newly verified locator rather than a missing previous path.
            self.faces[identity].path = path
            return self.faces[identity]
        if len(self.faces) >= 128 or sum(len(face.data) for face in self.faces.values()) + len(data) > 256*1024*1024:
            raise ValueError('FONT_SESSION_LIMIT: 128 files / 256 MiB; save and start a new session')
        source = TTFont(BytesIO(data), recalcTimestamp=False)
        if 'glyf' not in source or 'fvar' in source:
            raise ValueError('M1_REQUIRES_STATIC_TRUETYPE_OUTLINES')
        order = source.getGlyphOrder()
        cmap = source.getBestCmap() or {}
        family = 'Vayrshemon_' + sha[:32]
        original = source['name'].getDebugName(1) or path.stem
        table_hashes = {tag: hashlib.sha256(source.getTableData(tag)).hexdigest()
                        for tag in ('cmap', 'glyf', 'hmtx', 'GPOS', 'GSUB', 'kern') if tag in source}
        # QFont selects by family. Give exact files unique private family names;
        # preserve every outline/positioning table and never rewrite the source.
        for record in source['name'].names:
            if record.nameID in (1, 3, 4, 6, 16, 21):
                record.string = family.encode(record.getEncoding())
        for name_id in (1, 3, 4, 6, 16, 21):
            source['name'].setName(family, name_id, 3, 1, 0x409)
        if 'DSIG' in source:
            del source['DSIG']
        buffer = BytesIO()
        source.save(buffer)
        private_data = buffer.getvalue()
        check = TTFont(BytesIO(private_data), recalcTimestamp=False)
        if any(hashlib.sha256(check.getTableData(tag)).hexdigest() != digest for tag, digest in table_hashes.items()):
            raise ValueError('PRIVATE_FONT_CHANGED_GEOMETRY')
        qt_id = QFontDatabase.addApplicationFontFromData(QByteArray(private_data))
        if qt_id < 0 or family not in QFontDatabase.applicationFontFamilies(qt_id):
            raise ValueError('FONT_PRIVATE_REGISTRATION_FAILED: ' + str(path))
        face = Face(identity, sha, path, family, original, qt_id, private_data,
                    order, cmap, dict(source['hmtx'].metrics), source['head'].unitsPerEm, table_hashes)
        self.faces[identity] = face
        self.by_family[family] = face
        self.diagnostics.emit('fonts', 'FONT_LOADED', fontId=identity, source=str(path),
                              originalFamily=original, privateFamily=family, glyphs=len(order))
        return face

    def resolve(self, identity):
        if identity in self.faces:
            face = self.faces[identity]
            if not face.path.is_file() or hashlib.sha256(face.path.read_bytes()).hexdigest() != face.sha256:
                raise ValueError('FONT_MISSING_OR_CHANGED: ' + str(face.path))
            return face
        record = self.records.get(identity)
        if not record:
            from .book_fonts import catalog
            for f in catalog(self.root).values():
                if identity==f['fontId']:
                    return self.register(f['path'],f['sha256'])
            raise ValueError('FONT_UNRESOLVED: register the exact file first: ' + identity)
        path=bundled_fonts.path(self.root,self.bundled[identity]) if identity in self.bundled else self.root/'Inputs'/record['asset']['path']
        return self.register(path, record['asset']['sha256'])

    def document_path(self,path,sha256):
        """Resolve a recorded locator to the exact font bytes on this machine."""
        candidate=Path(path)
        from .book_fonts import exact_path
        candidate=exact_path(self.root, candidate, sha256)
        record=self.bundled.get('font:'+sha256+':0')
        if record and not candidate.exists():
            return bundled_fonts.path(self.root,record)
        if not candidate.exists():
            published = self.root / 'data/document-fonts' / candidate.name
            if published.is_file() and hashlib.sha256(published.read_bytes()).hexdigest() == sha256:
                return published
        windows=os.environ.get('WINDIR')
        if windows and candidate == Path(windows)/'Fonts/times.ttf':
            # Windows servicing can replace the published punctuation font at
            # the same path. The component store retains earlier revisions.
            store=Path(windows)/'WinSxS'
            if candidate.is_file() and hashlib.sha256(candidate.read_bytes()).hexdigest()==sha256:
                return candidate
            for previous in store.glob('*_microsoft-windows-f*etype-timesnewroman_*/times.ttf'):
                if hashlib.sha256(previous.read_bytes()).hexdigest()==sha256:
                    return previous
        return candidate

    def source_recipe_available(self):
        master=next((f for f in self.bundled.values() if f['role']=='script-master'),None)
        path=bundled_fonts.path(self.root,master) if master else self.root/'Inputs/font files/Thimfora_79.ttf'
        return path.is_file()

    def load_default_fonts(self):
        master=self.load_source_recipe()
        for fid,record in self.bundled.items():
            if record['role']=='transliteration':self.resolve(fid)
        return master

    def load_source_recipe(self):
        paths = ('font files/Thimfora_80_Infill.ttf', 'font files/Thimfora_81_Fragments.ttf',
                 'font files/Thimfora_79.ttf')
        faces = []
        for path in paths:
            record = next(record for record in self.records.values() if record['asset']['path'] == path)
            faces.append(self.resolve(record['fontId']))
        self.set_recipe(faces[2], faces)
        return faces[2]

    def set_recipe(self, master, layers):
        self.recipe = self.recipe_for(master, layers)
        self.diagnostics.emit('fonts', 'LAYER_RECIPE_VALIDATED', master=master.font_id,
                              layers=[face.font_id for face in layers], placement='master-origins',
                              effects='flat fills; Photoshop glow/bevel deferred to M4')

    @staticmethod
    def recipe_for(master, layers):
        if len(layers) != 3:
            raise ValueError('THREE_LAYERS_REQUIRED')
        for face in layers:
            if face.units_per_em != master.units_per_em or face.cmap != master.cmap:
                raise ValueError('LAYER_CMAP_OR_SCALE_MISMATCH')
            if set(face.glyph_order) != set(master.glyph_order):
                raise ValueError('LAYER_GLYPH_MAPPING_MISMATCH')
            if any(face.metrics[name][0] != master.metrics[name][0] for name in master.glyph_order):
                raise ValueError('LAYER_ADVANCE_MISMATCH')
        return dict(recipeId='recipe.thimfora.flat-lab', revision='0.1.0', master=master.font_id,
                           layers=[dict(fontId=face.font_id, color=color, enabled=True,
                                        glyphMap=[face.glyph_order.index(name) for name in master.glyph_order])
                                   for face, color in zip(layers, ('#43b8a0', '#164e78', '#78d9f2'))])

    def raw(self, identity, pixels):
        key = (identity, pixels)
        if key not in self._raw_cache:
            if len(self._raw_cache) > 128:
                self._raw_cache.clear()
            self._raw_cache[key] = self.faces[identity].raw(pixels)
        return self._raw_cache[key]

    def describe(self):
        return [dict(fontId=f.font_id, sha256=f.sha256, path=str(f.path), family=f.original_family,
                     privateFamily=f.family, glyphCount=len(f.glyph_order)) for f in self.faces.values()]
