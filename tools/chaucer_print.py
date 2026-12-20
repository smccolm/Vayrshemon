"""The Canterbury Tales in the collected Letter format with the original verse lines."""

import argparse
import os
import re
import pickle
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import lru_cache
from PySide6.QtWidgets import QApplication
from tools import engraved_title, shakespeare_collected as sc
from tools.bacon_print import BaconVolume, REFERENCE
from tools.galileo_print import GalileoVolume
from tools.paradise_lost_print import embed_title_plate, title_art_metadata
from tools.shakespeare_collected_pdf import render_duplex
from tools.chaucer_source import BOOK, WORK, CACHE, ROOT, TITLE, LINES, HASH, read, save
from tools.chaucer_register import PACKAGE, SOURCE, sha, load_into
from tools.compose_historical_book import texts
from tools.editorial_language import TOKEN
from tools.translation_policy import validate_edition

DEST = BOOK.parent / (TITLE + " - Letter Print Edition")
STAGE = CACHE / "letter-illustrated"
ARCHIVE = ROOT / "Saves/Archive/Previous editions/Before Chaucer illustrated title page" / DEST.name
TITLE_ART = ROOT / "Inputs/Print artwork" / (TITLE + " Title Page - Approved.png")
APPROVED_SHA = "782b40775937985d2b3632b31fd6dde6bf2d48a11556bc200ab24dd23c9388f6"
NATIVE = TITLE + ".vay"
PDF = TITLE + " - Duplex Print.pdf"
# Each pair connects the actual contents line to the corresponding opening.
TOC = {
    9: 74,
    10: 942,
    11: 3209,
    12: 3294,
    13: 3969,
    14: 4040,
    15: 4451,
    16: 4498,
    18: 4563,
    19: 4668,
    20: 4710,
    21: 5897,
    22: 5932,
    23: 6373,
    24: 6399,
    25: 6683,
    26: 6713,
    27: 6958,
    28: 7011,
    29: 8413,
    30: 8522,
    35: 9437,
    36: 9498,
    37: 10132,
    39: 10151,
    40: 10446,
    41: 10493,
    42: 10634,
    44: 11147,
    45: 12015,
    46: 12430,
    47: 12471,
    48: 12844,
    49: 12895,
    51: 13488,
    52: 13551,
    53: 14889,
    54: 14926,
    55: 16107,
    57: 16132,
    58: 16818,
    59: 16858,
    60: 16883,
    62: 17786,
    63: 18435,
    64: 18608,
    66: 19380,
    67: 19493,
    69: 19758,
    70: 19841,
    72: 22358,
}


def cid(i):
    return "CT%05d" % i


def name(i):
    if i == 30:
        return "The Monkes Tale"
    return re.sub(r"\s+", " ", LINES[i].strip()).title().replace("’S", "’s")


def native_id(v):
    return ("nav/toc/" if v["sourceLine"] in TOC else "") + v["id"]


def numerals(units, lang):
    nums = read(WORK / "number-register.json")
    forms = lru_cache(None)(lambda t: lang.compile(t, initial=False)["text"])
    minima = str.maketrans({v: k for k, v in lang.pairs.items()})
    result = {}
    for r in units:
        if not any(k in nums for k in r["keys"]):
            continue
        text = r["text"].translate(minima)
        pos = 0
        spans = []
        for token in TOKEN.findall(r["analysis"]):
            key = token.partition(":")[0]
            if key not in nums:
                continue
            value = forms(token.rstrip(":")).translate(minima)
            match = re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", text[pos:])
            assert match, (r["id"], token, value, text)
            start, end = pos + match.start(), pos + match.end()
            spans.append((start, end, key))
            pos = end
        assert [k for _, _, k in spans] == [k for k in r["keys"] if k in nums]
        result[r["id"]] = spans
    return result


def manuscript():
    m = read(PACKAGE / "manifest.json")
    m["register"] = m["files"]["lexicon.json"]
    assert sha(SOURCE) == m["nativeSha256"] and sha(WORK / "ledger.json.gz") == m["ledgerSha256"]
    units = read(WORK / "ledger.json.gz")["units"]
    d = read(WORK / "used-vocabulary.json.gz")
    validate_edition(units, d)
    lang = pickle.load(open(CACHE / "lang.pkl", "rb"))
    load_into(lang)
    state = sc.unpack(sc.read(SOURCE))["state"]
    units_iter = iter(units)
    for a, b in zip(state["pages"][::2], state["pages"][1::2], strict=True):
        columns = [texts(f) for p in (a, b) for f in sorted(p["frames"], key=lambda f: int(f["x"]))]
        for passage in zip(*columns, strict=True):
            r = next(units_iter)
            assert passage == (r["text"], r["text"], r["gloss"], r["source"]), r["id"]
            assert lang.compile(r["analysis"], initial=r["initial"])["text"] == r["text"], r["id"]
    assert next(units_iter, None) is None
    print("Matched all four saved columns and registry spellings", len(units), flush=True)
    return units, state["language"], m, lang


class TalesVolume(BaconVolume):
    def __init__(self, units, language, review, lang):
        assert sha(REFERENCE) == sc.read(REFERENCE.parent / "edition-manifest.json")["nativeSha256"]
        state = self.state = sc.unpack(sc.read(REFERENCE))["state"]
        self.prototype = state["pages"][6]
        punct = sc.book_fonts.production_punctuation(state)
        self.punct = punct
        self.proof = sc.Typesetter(punct)
        self.edition = dict(
            version=1,
            layoutVersion=sc.pe.COLLECTED,
            typography=dict(sc.pe.COMPACT_TYPE),
            languageVersion="Chaucer · Vayrshemon",
            sourceSha256=review["nativeSha256"],
            ledgerSha256=review["ledgerSha256"],
            assets={},
            pages={},
            verses=[],
            sections=[],
        )
        self.state.update(
            title=TITLE,
            documentId="document.chaucer.letter",
            revision=0,
            language=language,
            pages=[],
            printEdition=self.edition,
        )
        self.records, self.folios, self.bookmarks = {}, {}, {}
        self.page = self.work = None
        self.start_body = 7
        self.units = units
        self.byid = {u["id"]: u for u in units}
        self.lang = lang
        self.spans = numerals(units, lang)
        self.byline = {v["sourceLine"]: j for j, v in enumerate(units) if v["kind"] != "prose"}
        self.indent = 36
        self.versewrap = []

    def row(self, i):
        return self.byid[cid(i)]

    def front(self):
        self.new_page("title", "Title page")
        self.label("nav/title", self.row(3)["text"], 42, 301)
        self.new_page("blank", "Blank")
        self.new_page("frontispiece", "Historical title")
        self.block(cid(1), self.row(1)["text"], 36, 256)
        self.block(cid(3), self.row(3)["text"], 50, 324)
        for j in range(3):
            self.new_page("contents", "Contents " + str(j + 1))

    def compose_contents(self):
        earlier = self.state["pages"]
        self.state["pages"] = earlier[:3]
        for j, (lo, hi) in enumerate(((9, 29), (30, 49), (51, 72))):
            self.new_page("contents", "Contents " + str(j + 1))
            self.label(cid(5) if j == 0 else "nav/contents/" + str(j), self.row(5)["text"], 42, 86)
            if j == 0:
                self.label(cid(7), self.row(7)["text"], 29, 121)
            rows = [i for i in range(lo, hi + 1) if LINES[i].strip()]
            y = 160 if j == 0 else 137
            group = {9, 18, 39, 44, 51, 57, 62, 66, 69, 72}
            gap = (675 - y - 10 * sum(i in group for i in rows[1:])) / (len(rows) - 1)
            for n, i in enumerate(rows):
                if n and i in group:
                    y += 10
                r = self.row(i)
                if i in TOC:
                    size = 28 if i in group else 25
                    self.label(
                        native_id(r), r["text"], size, y, at=15 if i in group else 29, width=390, align="left"
                    )
                    self.label(
                        "nav/folio/" + r["id"],
                        sc.digits(self.folios[name(i)]),
                        25,
                        y,
                        at=420,
                        width=49,
                        align="right",
                    )
                else:
                    self.label(r["id"], r["text"], 21, y, at=47, width=370, align="left")
                y += gap
        self.finish_page()
        self.state["pages"].extend(earlier[6:])

    def advance(self):
        self.new_page("body", self.work["title"])

    def verse_plan(self, r):
        text = r["text"]
        line = LINES[r["sourceLine"]]
        indent = min(115, (len(line) - len(line.lstrip()) - 2) * 6)
        width = sc.MEASURE - self.indent - indent
        ink = self.proof.ink(text, sc.BODY)
        if ink.width() <= width:
            return [(0, len(text), sc.BODY, self.indent + indent, ink)]
        if ink.width() <= sc.MEASURE - 8:
            return [(0, len(text), sc.BODY, sc.MEASURE - ink.width() - 4, ink)]
        for size in (25, 24):
            ink = self.proof.ink(text, size)
            if ink.width() <= sc.MEASURE - 10:
                return [(0, len(text), size, min(28, sc.MEASURE - ink.width() - 4), ink)]
        parts = []
        for a, end, b, size in GalileoVolume.wrap(
            self, text, self.spans.get(r["id"], []), sc.MEASURE - 67, sc.BODY
        ):
            parts.append((a, end, size, self.indent + (28 if a else 0), self.proof.ink(text[a:end], size)))
        return parts

    def verse(self, r, following, after):
        i = r["sourceLine"]
        text = r["text"]
        parts = self.verse_plan(r)
        gap = (
            7
            if i > 1
            and not LINES[i - 1].strip()
            and self.page["lines"]
            and self.page["lines"][-1].get("sizePt", 26) <= 26
            else 0
        )
        remaining = 792 - sc.BOTTOM

        def plan(y):
            bottom = self.last_bottom
            layout = []
            for a, b, size, indent, ink in parts:
                y = max(y, bottom + 1 - ink.top())
                layout.append((a, b, size, indent, ink, y))
                bottom = y + ink.bottom()
                y += sc.LEADING
            return layout, bottom

        lines, bottom = plan(self.y + gap)
        # Keep a stanza's first and last pair together. Never split a long verse.
        pair = following and following["kind"] == "verse" and following["sourceLine"] == i + 1
        reserve = 0
        if pair and (
            not LINES[i - 1] or not after or after["kind"] != "verse" or after["sourceLine"] != i + 2
        ):
            reserve = 20 * len(self.verse_plan(following))
        if bottom + reserve > remaining:
            self.advance()
            lines, bottom = plan(self.y)
        if self.source:
            self.source += "\n"
        start = len(self.source)
        self.source += text
        self.fragment(r["id"], text, start, len(self.source))
        if len(parts) > 1:
            self.versewrap.append(r["id"])
        for a, b, size, indent, ink, y in lines:
            self.place(start + a, start + b, self.left + indent - ink.left(), y, size, ink)
            self.y = y + sc.LEADING

    def heading(self, r, opening):
        text = r["text"]
        size = 39 if opening else 31 if r["source"].isupper() else 27
        lines = list(GalileoVolume.wrap(self, text, self.spans.get(r["id"], []), 462, size))
        endmarker = bool(
            re.match(r"(?i)^_?explicit|^here (?:endeth|is ended|the host stinteth)", r["source"])
        )
        y = 95 if opening else max(self.y + 10, self.last_bottom + 24)
        if y + (len(lines) - 1) * 24 + (10 if endmarker else 60) > 792 - sc.BOTTOM:
            self.advance()
            y = 81
        if self.source:
            self.source += "\n"
        start = len(self.source)
        self.source += text
        self.fragment(r["id"], text, start, len(self.source))
        for a, b, c, sz in lines:
            ink = self.proof.ink(text[a:b], sz)
            y = max(y, self.last_bottom + 2 - ink.top())
            self.place(
                start + a, start + b, self.left + (sc.MEASURE - ink.width()) / 2 - ink.left(), y, sz, ink
            )
            y += sz * 0.71
        self.y = self.last_bottom + (30 if opening else 24)

    def chapter(self, toc, rows):
        self.opening(name(toc))
        i = 0
        while i < len(rows):
            r = rows[i]
            # End short sections with a full stanza or a run of complete couplets.
            # These are offsets in the pinned TXT, including the two-part closing
            # rubric on 939–940 and the prayer on 5886–5892.
            if r["sourceLine"] in {926, 4694, 5886, 8509, 10433, 11134, 12000, 12458, 14913, 16843, 19480}:
                assert r["kind"] == "verse"
                self.advance()
            if r["kind"] == "verse":
                self.verse(
                    r, rows[i + 1] if i + 1 < len(rows) else None, rows[i + 2] if i + 2 < len(rows) else None
                )
            elif r["kind"] == "prose":
                j = i + 1
                while (
                    j < len(rows)
                    and rows[j]["kind"] == "prose"
                    and rows[j]["sourceLine"] <= rows[j - 1]["lastLine"] + 1
                ):
                    j += 1
                self.passage(rows[i:j])
                self.y -= 0.2
                i = j - 1
            else:
                self.heading(r, i == 0)
            i += 1

    def compose(self):
        self.front()
        starts = [self.byline[ln] for ln in TOC.values()] + [len(self.units)]
        for j, toc in enumerate(TOC):
            self.chapter(toc, self.units[starts[j] : starts[j + 1]])
            if not j % 7:
                print("Section", j + 1, "through page", len(self.state["pages"]) + 1, flush=True)
        self.finish_page()
        self.compose_contents()
        self.state["activeFrameId"] = self.state["pages"][0]["frames"][0]["frameId"]
        self.edition["verses"].sort(key=lambda v: (v["fragments"][0]["pageId"], v["fragments"][0]["start"]))
        self.title_type = engraved_title.place(self.state, [self.row(3)["text"]], size=68, center_y=309)
        place_art(self.state, self.title_type)
        print(
            "Composed",
            len(self.state["pages"]),
            "pages",
            len(self.versewrap),
            "verses with a hanging continuation",
            flush=True,
        )
        return self.state


def place_art(state, setting):
    page = state["pages"][0]
    edition = state["printEdition"]
    first = edition["pages"][page["pageId"]]
    assert first["kind"] == "title" and not first["lines"] and not first["paths"]
    assert engraved_title.verify(state, sc.pe.text_of(page)) == setting["assetSha256"]
    assert sha(TITLE_ART) == APPROVED_SHA
    embed_title_plate(edition, first, TITLE_ART)


def verify(state, volume):
    sc.pe.validate(state)
    ed = state["printEdition"]
    pp = state["pages"]
    pages = {p["pageId"]: sc.pe.text_of(p) for p in pp}
    indexes = {p["pageId"]: j for j, p in enumerate(pp, 1)}
    assert pages[pp[0]["pageId"]] == volume.row(3)["text"]
    first = ed["pages"][pp[0]["pageId"]]
    assert sc.pe.illustrated_title_text(first, sc.pe.text_of(pp[0])) == volume.row(3)["text"]
    assert title_art_metadata(state, artwork=TITLE_ART)["sha256"] == APPROVED_SHA
    source_records = [r for r in ed["verses"] if r["id"].startswith(("CT", "nav/toc/CT"))]
    count = 0
    byunit = {}
    for r, v in zip(source_records, volume.units, strict=True):
        assert r["id"] == native_id(v), (r["id"], v["id"])
        spans = r["fragments"]
        out = "".join(pages[s["pageId"]][s["start"] : s["end"]] for s in spans)
        assert out == v["text"] and r["sha256"] == sc.pe.hash_text(out), v["id"]
        byunit[v["id"]] = list(dict.fromkeys(indexes[s["pageId"]] for s in spans))
        if v["kind"] == "verse":
            assert len(spans) == 1
        for a, b, key in volume.spans.get(v["id"], []):
            offset = 0
            for s in spans:
                size = s["end"] - s["start"]
                if offset <= a and b <= offset + size:
                    start = s["start"] - offset
                    assert any(
                        t["start"] <= start + a and start + b <= t["end"]
                        for t in ed["pages"][s["pageId"]]["lines"]
                    ), (v["id"], key)
                    count += 1
                    break
                offset += size
            else:
                raise ValueError(("Divided quantity", v["id"], key))
    assert count == read(PACKAGE / "manifest.json")["untaUses"]
    links = sc.pe.contents_links(state)
    for i, k in enumerate(TOC):
        target = byunit[cid(TOC[k])][0]
        assert target == volume.folios[name(k)] + volume.start_body - 1
        page = pp[byunit[cid(k)][0] - 1]["pageId"]
        assert any(a["page"] == target for a in links[page])
    assert sum(map(len, links.values())) == len(TOC)
    assert len(source_records) == len(byunit) == 21028
    assert min(len(ed["pages"][p["pageId"]]["lines"]) for p in pp[6:]) >= 8
    assert byunit[cid(939)] == byunit[cid(940)] == byunit[cid(937)]
    validate_edition(volume.units, read(WORK / "used-vocabulary.json.gz"))
    save(STAGE / "passage-pages.json.gz", dict(nativePages=byunit, pdfOffset=1))
    return dict(
        sourceUnits=len(source_records),
        verseLines=sum(r["kind"] == "verse" for r in volume.units),
        longVerses=volume.versewrap,
        unbrokenUntaQuantities=count,
        contentsLinks=len(TOC),
        chapterFolios=volume.folios,
        firstBodyPage=volume.start_body,
    )


def build(*, update_title=False):
    STAGE.mkdir(parents=True, exist_ok=True)
    units, language, m, lang = manuscript()
    v = TalesVolume(units, language, m, lang)
    prior = {}
    if update_title:
        old = read(DEST / "edition-manifest.json")
        assert sha(DEST / NATIVE) == old["nativeSha256"]
        assert sha(DEST / PDF) == old["pdfSha256"]
        assert old["sourceProgressiveSha256"] == m["nativeSha256"]
        assert old["ledgerSha256"] == m["ledgerSha256"] and old["registerSha256"] == m["register"]
        state = sc.unpack(sc.read(DEST / NATIVE))["state"]
        v.title_type, v.folios, v.versewrap = old["titleTypography"], old["chapterFolios"], old["longVerses"]
        place_art(state, v.title_type)
        prior = dict(previousNativeSha256=old["nativeSha256"], previousPdfSha256=old["pdfSha256"])
    else:
        state = v.compose()
    checks = verify(state, v)
    session = sc.FileSession(ROOT, recovery=False)
    session.remember = lambda *a, **kw: None
    session.log.emit = lambda *a, **kw: None
    try:
        for f in state["fontSources"]:
            session.fonts.register(session.fonts.document_path(f["path"], f["sha256"]), f["sha256"])
        session._restore(state, take_ownership=True)
        session._state = session.capture()
        with TemporaryDirectory(dir=STAGE) as tmp:
            native = Path(tmp) / NATIVE
            session.save(native, preview_mode="two")
            before = session.capture()
            session.open(native, advance_revision=False)
            state = session.capture()
            assert before == state and session.saved_page_mode == "two" and language == state["language"]
            native.replace(STAGE / NATIVE)
    finally:
        session.finish()
    assert verify(state, v) == checks
    print("Reopened and matched", len(units), "units", flush=True)
    pages = render_duplex(state, STAGE / PDF, TITLE, use_printed_folios=True, unta_page_labels=True)
    if update_title:
        from tools.wealth_print import replace_pdf_title
        assert pages == old["pdfPages"] and all(old[k] == value for k, value in checks.items())
        index = "passage-pages.json.gz"
        assert read(STAGE / index) == read(DEST / index)
        shutil.copy2(DEST / index, STAGE / index)
        replace_pdf_title(DEST / PDF, STAGE / PDF, artwork=TITLE_ART)
    save(
        STAGE / "edition-manifest.json",
        dict(
            title=TITLE,
            author="Geoffrey Chaucer",
            **checks,
            bookFonts=sc.book_fonts.receipt(state,preserve_issued=update_title),
            nativeSha256=sha(STAGE / NATIVE),
            pdfSha256=sha(STAGE / PDF),
            sourceProgressiveSha256=m["nativeSha256"],
            sourceSha256=HASH,
            ledgerSha256=m["ledgerSha256"],
            registerSha256=m["register"],
            nativePages=len(state["pages"]),
            pdfPages=pages,
            duplexSheets=(pages + 1) // 2,
            titleTypography=v.title_type,
            titleArtwork=title_art_metadata(state, artwork=TITLE_ART),
            **prior,
            saveReopenIdentical=True,
            bodySizePt=sc.BODY,
            leadingPt=sc.LEADING,
            paragraphSpacePt=3.8,
            insideMarginPt=72,
            outsideMarginPt=54,
            galileoTemplateSha256=sha(REFERENCE),
            punctuationFont=v.punct,
        ),
    )
    print("Verified duplex pages", pages, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", nargs="?", choices=["build", "update-title"], default="build")
    args = cli.parse_args()
    app = QApplication([])
    build(update_title=args.operation == "update-title")
