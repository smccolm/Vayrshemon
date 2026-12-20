"""Review issued paired translations. Work from saved columns and retain every source character.

Run python -m tools.library_capitalization KEY. The progressive book is reopened before
publication. Run tools.library_case_print KEY next. Original publications are retained.
"""

import gzip
import hashlib
import json
import os
import re
import shutil
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

from tools.compose_historical_book import column_text, texts
from tools.editorial_language import TOKEN, WORD
from vayrshemon import saved_preview
from vayrshemon.json_stream import write_atomic
from vayrshemon.native_storage import pack, unpack

ROOT = Path(__file__).resolve().parents[1]
SV = ROOT / "Saves"
PROJECT = SV / "Archive/Shakespeare Project 0.13"
OLD = SV / "Archive/Previous editions/Before library capitalization review"
REVIEW = SV / "Archive/Editorial reviews/Library capitalization"
STAGE = ROOT / ".local/library-capitalization"
KEYS = dict(
    locke="Two Treatises",
    boyle="The Sceptical",
    dampier="A New Voyage",
    hobbes="Leviathan",
    smith="The Wealth",
    poems="Poetic Anthology",
    galileo="Dialogue Concerning",
    riemann="The Riemann",
    bible="KJV Bible",
    shakespeare="The Collected Works",
    prince="The Prince",
)
FIELDS = ("text", "text", "gloss", "source")


def load(p):
    return json.loads(gzip.open(p, "rb").read() if p.suffix == ".gz" else p.read_bytes())


def dump(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    tmp = p.with_name(p.name + ".writing")
    tmp.write_bytes(gzip.compress(raw, compresslevel=5, mtime=0) if p.suffix == ".gz" else raw)
    tmp.replace(p)


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def ordered_hash(after):
    digest = hashlib.sha256()
    for item in after.items():
        digest.update((json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    return digest.hexdigest()


def old(p):
    return OLD / p.relative_to(SV)


def baseline(p):
    return old(p) if old(p).is_file() else p


def stage(p):
    return STAGE / p.relative_to(SV)


def retain(p):
    b = old(p)
    if not b.exists():
        b.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(p, b)
        assert sha(b) == sha(p)
    return b


def install(paths, expected, prior=None):
    for p in paths:
        if not p.exists():
            assert (
                p.parent.name == "Ledgers"
                and p.parent.parent.name == "Working"
                and sha(old(p)) == expected[p]
            )
            p.parent.mkdir(parents=True, exist_ok=True)
            continue
        assert sha(p) in (expected[p], sha(stage(p)), (prior or {}).get(p)), ("Unreviewed edit", p)
        assert sha(retain(p)) == expected[p]
    for p in paths:
        if not p.exists() or sha(p) != sha(stage(p)):
            tmp = p.with_name(p.name + ".case-writing")
            shutil.copyfile(stage(p), tmp)
            assert sha(tmp) == sha(stage(p))
            tmp.replace(p)
        assert sha(p) == sha(stage(p))


def folders(k):
    base = KEYS[k]
    p = next(SV.glob(base + (" v*" if k == "bible" else "*Progressive*")))
    q = next(SV.glob(base + "*Letter*"), None)
    return p, q


def ledgers(k):
    p, _ = folders(k)
    if k == "bible":
        return [(k, p / "complete-translation-ledger.json")]
    if k == "shakespeare":
        from tools.corpus_clause_revision import ledger, sources

        # Leave the 42 archived standalone editions and their checkpoint
        # ledgers intact. Publish an explicit ledger for the active collection.
        paths = []
        for w in sources():
            target = p / "Working/Ledgers" / (w["slug"] + ".json")
            origin = ledger(w)
            if not old(target).exists():
                old(target).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(origin, old(target))
            assert sha(old(target)) == sha(origin)
            paths.append((w["slug"], target))
        return paths
    return [(k, next((p / "Working").glob("ledger.json*")))]


def names(k):
    p, _ = folders(k)

    def entries(q):
        return load(q)["entries"]

    lex = entries(
        (ROOT / "data/language/archaic-kjv-285" if k == "bible" else PROJECT / "Language") / "lexicon.json"
    )
    for file in ["compiled-language.json.gz", "used-vocabulary.json.gz", "dictionary-additions.json"]:
        path = p / "Working" / file
        if path.exists():
            d = load(path)
            lex.update(d.get("entries", d))
    result = {key for key, e in lex.items() if e.get("pos") == "proper"}
    if k == "hobbes":
        result.update(load(p / "Working/vocabulary.json")["names"])
    return result


PAIRS = load(ROOT / "data/language/archaic-kjv-285/orthography.json")["maximaPairs"]
STOP = (".", "!", "?", ":")
OPEN = re.compile(r'(^|[.!?:]\s+)(?:[\[\(“"\u2018]\s*)*(\S)')
SLOTS = re.compile(r" · |\u2028")
# The gloss names peoples and languages even when their chart lemma
# is an adjective or collective noun. A hyphen can join a possessor.
NAMED = re.compile(
    r"\b(?:italian|german|greek|english|spanish|indian|christian|french|canada|dutch|portuguese|roman|swiss|jew|"
    r"jewish|christ|egypt|turkish|scotch|irish|persian|egyptian|european|african|welsh|chinese|arabian|japanese|"
    r"athenian|israel|paris|london|france|england|moses|englishman|trojan|spain|florentine|persia|ethiopia|athens|"
    r"italy|india|jewry|thebes|florence|tuscan|germany|romans|(?<!gum-)arabic)\b",
    re.ASCII,
)


def uppercase(s):
    s = re.sub(r"(?<!\w)kjv-", "KJV-", s)
    return NAMED.sub(lambda m: m[0].capitalize(), s)


def analysis_slots(a):
    for turn in a.split(" || "):
        for token in TOKEN.findall(turn):
            if token not in ".,!?;:":
                yield token


def slot_stops(a):
    """A full stop in a label like 'Mr.' or 'John-B.' is not punctuation
    in the authored analysis. Read boundaries from the analysis itself."""
    stops = []
    for turn in a.split(" || "):
        for t in TOKEN.findall(turn):
            if t in ".,!?;:":
                if stops and t in STOP:
                    stops[-1] = True
            else:
                stops.append(t.endswith(":") or (t.startswith("{{") and t[:-2].endswith(STOP)))
    return stops


def correct(k, u, prev, proper, stats):
    a = u["text"]
    g = u["gloss"]
    if " │ " in g:
        columns = [value.split(" │ ") for value in (a, g, u["analysis"])]
        if len(set(map(len, columns))) == 1:
            amended = []
            for text, gloss, analysis in zip(*columns):
                revised = correct(k, dict(text=text, gloss=gloss, analysis=analysis), "", proper, stats)
                amended.append(revised)
            stats["passages"] -= len(amended) - 1
            return tuple(" │ ".join(c) for c in zip(*amended))
    continued = u.get("continuesParagraph", u.get("part", 0) > 0)
    if k == "galileo":
        continued = u["sourceOffsets"][0] > 0
    # A full stop inside a marginal note does not end the interrupted speech.
    initial = not continued or prev.rstrip().endswith(STOP)
    stats.update(passages=1, nativeWords=len(a.split()))
    # Legacy Thimfora slots do not follow Unicode case. A digit starts its
    # own term. In particular, do not change a suffix on an Unta numeral.
    out = list(a)
    for label in re.finditer(r"\[ (intßfÉbenton):", a):
        out[label.start(1)] = "I"
    for m in OPEN.finditer(a):
        if not m[1] and not initial:
            continue
        ch = m[2]
        if ch in PAIRS:
            out[m.start(2)] = PAIRS[ch]
        stats["openings"] += 1
    new = "".join(out)
    if new != a:
        stats["nativeInitials"] += sum(x != y for x, y in zip(a, new))
    pieces = SLOTS.split(g)
    labels = list(analysis_slots(u["analysis"]))
    stops = slot_stops(u["analysis"])
    if len(labels) != len(pieces):
        stats["literalOrSpecialUnits"] += 1
        labels = [""] * len(pieces)
        stops = [v.endswith(STOP) for v in pieces]
    pos = 0
    gl = list(g)
    for i, (token, v) in enumerate(zip(labels, pieces, strict=True)):
        if i:
            pos += 1 if g[pos] == "\u2028" else 3
        assert g[pos : pos + len(v)] == v
        stats["glossSlots"] += 1
        revised = uppercase(v)
        if WORD.fullmatch(token):
            key = re.split("[+/:]", token)[0]
            if key in proper:
                stats["properLabels"] += 1
                if revised and revised[0].islower():
                    revised = revised[0].upper() + revised[1:]
            # Covers attested names nested in possessors and compounds.
            for key in re.findall(r"[/+]([a-zA-Z_]+)", token):
                if key in proper:
                    name = key.replace("_", "-").removeprefix("kjv-")
                    revised = re.sub(
                        "(?<=-)" + re.escape(name) + r"(?=[-({,.?!:;]|$)",
                        lambda m: m[0][0].upper() + m[0][1:],
                        revised,
                    )
        if initial or (i and pieces[i - 1] == "[" and v == "note:"):
            if revised and revised[0].islower():
                revised = revised[0].upper() + revised[1:]
        if revised != v:
            assert len(revised) == len(v) and revised.lower() == v.lower()
            gl[pos : pos + len(v)] = revised
            stats["glossSlotsChanged"] += 1
        if v not in ("[", "(", "“", '"', "‘", "]", ")", "”", "’", ""):
            initial = stops[i] and v.endswith(STOP)
        pos += len(v)
    assert pos == len(g)
    return new, "".join(gl)


def amendments(before, after):
    return [[i, a, b] for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b]


def riemann_columns(rows):
    """Reconstruct the printed references from the approved linked contents."""
    from tools.unta_language import quantity

    toc = load(folders("riemann")[0] / "Working/contents-folios.json")
    byid = {r["id"]: r for r in rows}
    src, edition = toc["nativeLabels"]
    assert len(toc["entries"]) == 299
    for e in toc["entries"]:
        r = byid[e["entry"]]
        n, m = e["sourcePage"], e["nativePage"]
        x, y = [quantity(v, notation="digits")["form"] for v in (n, m)]
        assert r["text"].endswith(", " + x)
        r["text"] = r["text"].removesuffix(", " + x) + f"\u2028{src} {x}   ·   {edition} {y}"
        r["gloss"] = r["gloss"].rsplit(", · ", 1)[0] + f"\u2028source {n}   ·   this book {m}"
        r["source"] = r["source"].rsplit("\t", 1)[0] + f"\u2028Source {n}   ·   Edition {m}"


def plan(k, save=True):
    proper = names(k)
    stats = Counter()
    changes = []
    rows = []
    files = {}
    chapters = {}
    for slug, path in ledgers(k):
        ledger = load(baseline(path))
        prev = ""
        files[path] = sha(baseline(path))
        for u in ledger["units"]:
            c = Counter()
            a, b = correct(k, u, prev, proper, c)
            before = u["text"], u["gloss"]
            if (a, b) != before:
                change = dict(
                    work=slug,
                    id=u["id"],
                    reference=u.get("reference", u.get("ref", "")),
                    native=amendments(before[0], a),
                    gloss=amendments(before[1], b),
                )
                changes.append(change)
                c["changedPassages"] += 1
                c["nativePassages"] += int(a != before[0])
                u.update(text=a, gloss=b)
                assert correct(k, u, prev, proper, Counter()) == (a, b)
            prev = a
            stats.update(c)
            chapters.setdefault(
                slug if k == "shakespeare" else u["id"][:2] if k == "bible" else str(u.get("chapter", "")),
                Counter(),
            ).update(c)
        if save:
            dump(stage(path), ledger)
        if k == "galileo":
            from tools.galileo_title_page import edition_units

            rows.extend(edition_units(ledger["units"]))
        else:
            rows.extend(ledger["units"])
    return rows, files, dict(book=k, totals=stats, sections=chapters, changes=changes)


def opening_preview(doc):
    """Render the saved opening spread with its own page IDs and styles."""
    from vayrshemon import language

    state = doc["state"]
    tp = state["typesetting"]
    setup(state["features"], tp["profiles"], state["fontSources"])
    try:
        start = next(
            i for i, p in enumerate(state["pages"]) if p["pageId"] == doc["shellPreview"]["pageIds"][0]
        )
        spread = state["pages"][start : start + 2]
        ids = [f["frameId"] for pg in spread for f in pg["frames"]]
        assert [pg["pageId"] for pg in spread] == doc["shellPreview"]["pageIds"]
        sample = dict(
            state,
            pages=spread,
            language=language.initial(),
            activeFrameId=ids[0],
            typesetting=dict(tp, frames={i: tp["frames"][i] for i in ids if i in tp["frames"]}),
        )
        if start:
            # The Prince opens on the author's edited spread. Keep preceding
            # pages in the numbering model so its Unta folios are 837 and 838.
            sample.update(pages=state["pages"], typesetting=tp)
            session.lazy_book_frames = True
        if "activePageId" in state["view"]:
            sample["view"] = dict(state["view"], activePageId=spread[0]["pageId"])
        session._restore(sample)
        session._state = session.capture()
        session.invalidate_composition()
        preview = saved_preview.create(session, session.capture(), "two")
        preview["revision"] = state["revision"]
        assert preview["pageIds"] == doc["shellPreview"]["pageIds"]
        doc["shellPreview"] = preview
    finally:
        session.finish()


def store(doc, path):
    path.parent.mkdir(exist_ok=True, parents=True)
    if "shellPreview" in doc:
        doc["shellPreview"]["revision"] = doc["state"]["revision"]
        doc["shellPreview"]["stateSha256"] = saved_preview.state_hash(doc["state"])
    write_atomic(path, pack(doc))
    # Round-trip the full native state including IDs, artwork and saved offsets.
    check = unpack(load(path))
    assert check == doc, "Native round trip"


def replace_block(block, value, column):
    pos = 0
    for r in block["runs"]:
        field = "sourceText" if "sourceText" in r else "text"
        end = pos + len(r[field])
        a = r[field]
        b = value[pos:end]
        if a != b:
            assert len(a) == len(b)
            assert all(
                x == y or (PAIRS.get(x) == y if column < 2 else x.upper() == y) for x, y in zip(a, b)
            ), (column, a[:90], b[:90])
            r[field] = b
        pos = end
    assert pos == len(value)


def frames(pair):
    return [
        f
        for page in pair
        for f in sorted(page["frames"], key=lambda f: int(f["x"]))
        if f["name"] != "Book title"
    ]


def blocks(f):
    return f["content"]["document"]["stories"][0]["blocks"]


def prince_edit(rows, originals, files, review):
    """Reconcile the author's four edited blocks against their own witness.
    The older seven-unit scholarly ledger is still an independent record.
    """
    path = folders("prince")[0] / "Working/preserved-edit-overrides.json"
    overrides = load(baseline(path))
    page = overrides["spreads"]["837"]
    ids = page["originalLedgerUnitIds"]
    index = next(i for i, u in enumerate(rows) if u["id"] == ids[0])
    assert [u["id"] for u in rows[index : index + len(ids)]] == ids
    native, roman, gloss, source = page["columnTexts"]
    assert native + [""] == roman and len(native) == len(gloss) == len(source) == 4
    first = []
    final = []
    prev = rows[index - 1]["text"]
    diff = []
    for i, (a, g, s) in enumerate(zip(native, gloss, source)):
        first.append(dict(text=a, gloss=g, source=s))
        # This edited text no longer has a matching analysis for the last
        # block. Its revised predecessor ends with a full stop.
        text, label = correct(
            "prince", dict(first[-1], analysis="", continuesParagraph=True), prev, set(), Counter()
        )
        prev = text
        diff.append(dict(native=amendments(a, text), gloss=amendments(g, label)))
        final.append(dict(text=text, gloss=label, source=s))
        native[i] = roman[i] = text
        gloss[i] = label
    originals[index : index + len(ids)] = first
    rows[index : index + len(ids)] = final
    files[path] = sha(baseline(path))
    dump(stage(path), overrides)
    review["authorEdits"] = dict(
        pages=[837, 838], ledgerUnits=ids, editedBlocks=diff, sourcePreserved=True
    )


def setup(features, profiles, sources):
    global app, session, opts
    from PySide6.QtWidgets import QApplication

    from vayrshemon.file_api import FileSession

    app = QApplication.instance() or QApplication([])
    session = FileSession(ROOT, source_fonts=False, recovery=False)
    session.log.emit = lambda *a, **kw: None
    session.remember = lambda *a, **kw: None
    session.open(SV / "Archive/Black on white.vay", advance_revision=False)
    for f in sources:
        if f["fontId"] not in session.fonts.faces:
            session.fonts.register(session.fonts.document_path(f["path"], f["sha256"]), f["sha256"])
    opts = features, profiles


def measure(f, cfg, *, verify_bounds=False):
    from PySide6.QtCore import QCoreApplication, QEvent

    from vayrshemon.frame import FrameSession
    from vayrshemon.typesetting import Composition, frame_rect

    features, profiles = opts
    fid = f["frameId"]
    native = FrameSession(ROOT, session.fonts, f["content"], session.checks, features)
    try:
        tp = dict(profiles=profiles, flows=[], frames={fid: cfg} if cfg else {})
        book = SimpleNamespace(
            frames={fid: native},
            state=dict(pages=[dict(pageId="p", frames=[f])], typesetting=tp),
            view=session.view,
        )
        cp = Composition(book, line_metrics=True)
        r = frame_rect(f)
        metrics = []
        for para in cp.stories[fid]["paragraphs"]:
            lines = para["lines"]
            metrics.append(
                (
                    sum(line["height"] for line in lines),
                    lines[0]["ascent"],
                    lines[-1]["descent"],
                    max(line["width"] + line["nativeX"] - r.width() for line in lines),
                )
            )
        for line in cp.lines:
            x, y, w, h = line["advanceBounds"]
            assert y >= r.y() - 0.05, (fid, y, r.y())
            if verify_bounds:
                assert y + h <= r.bottom() + 0.08, (fid, y + h - r.bottom())
                assert x + w <= r.right() + 1.001, (fid, x + w - r.right())
        return metrics
    finally:
        native.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def fit(job, measure=measure, *, protected_prefixes=None):
    page, col, f, cfg, want = job
    orig = measure(f, cfg)
    for b, x in zip(blocks(f), want, strict=True):
        replace_block(b, x, col)
    # Hold the old line count and baseline of each block. Only the changed
    # column may need a small tracking adjustment at a wrap boundary.
    c = f["content"]
    chars = c["characters"]
    ranges = []
    start = 0
    for txt in want:
        end = start + len(txt.encode("utf-16-le")) // 2
        skip = (protected_prefixes or {}).get(len(ranges), 0)
        ranges.append([i for i, ch in enumerate(chars) if start + skip <= ch["start"] < end])
        start = end + 1
    edits = {}
    steps = [
        0,
        -0.015,
        0.015,
        -0.03,
        0.03,
        -0.06,
        0.06,
        -0.10,
        0.10,
        -0.15,
        0.15,
        -0.25,
        0.25,
        -0.4,
        0.4,
        -0.6,
        0.6,
        -0.8,
        0.8,
    ]
    savings = {}
    base = [x["attributes"]["tracking"] for x in chars]
    for step in range(len(steps)):
        measured = measure(f, cfg)
        issues = []
        for j, (a, b) in enumerate(zip(orig, measured, strict=True)):
            # A punctuation fallback at the last wrap can alter descent by
            # 1/16 pixel without changing the baseline or exact leading.
            same_baseline = a[1] == b[1] and abs(a[2] - b[2]) <= 0.08
            if a[0] == b[0] and same_baseline and b[3] <= max(1.00001, a[3] + 0.00001):
                continue
            if b[0] < a[0] and same_baseline and b[3] <= max(1.00001, a[3] + 0.00001):
                savings.setdefault(j, (steps[step], (a[0] - b[0]) * 0.75))
            issues.append((j, a, b))
            if step + 1 < len(steps):
                delta = steps[step + 1]
                for i in ranges[j]:
                    chars[i]["attributes"]["tracking"] = base[i] + delta
                    edits[i] = base[i] + delta
        if not issues:
            measure(f, cfg, verify_bounds=True)
            return page, col, edits, None
    if all(j in savings for j, _, _ in issues):
        for j, _, _ in issues:
            delta, space = savings[j]
            for i in ranges[j]:
                edits[i] = base[i] + delta
                chars[i]["attributes"]["tracking"] = edits[i]
            edits[-1 - j] = c["paragraphs"][j]["after"] + space
            c["paragraphs"][j]["after"] = edits[-1 - j]
        measure(f, cfg, verify_bounds=True)
        return page, col, edits, None
    return page, col, {}, issues


def inspect_spreads(k, state, rows, originals, workers):
    jobs = []
    refs = {}
    cursor = 0
    pp = state["pages"]
    tp = state["typesetting"]
    for n in range(0, len(pp), 2):
        fs = frames(pp[n : n + 2])
        assert len(fs) == 4, (n, [f["name"] for f in fs])
        length = len(blocks(fs[0]))
        group = rows[cursor : cursor + length]
        previous = originals[cursor : cursor + length]
        cursor += length
        for col, (f, field) in enumerate(zip(fs, FIELDS, strict=True)):
            value = texts(f)
            want = [column_text(u, field) for u in group]
            if k == "prince" and n == 836 and col == 1:
                assert value == want + [""] or value == [u[field] for u in previous] + [""]
                want.append("")
            if value == want:
                continue
            printed = [column_text(u, field) for u in previous]
            if k == "prince" and n == 836 and col == 1:
                printed.append("")
            if value != printed:
                raise ValueError(
                    (
                        "Ledger mismatch",
                        n + 1,
                        col,
                        cursor,
                        [(a[:90], b[:90]) for a, b in zip(value, printed) if a != b][:2],
                        len(value),
                        len(printed),
                    )
                )
            assert col != 3
            refs[n, col] = f
            jobs.append((n, col, f, tp["frames"].get(f["frameId"]), want))
    assert cursor == len(rows), (cursor, len(rows))
    print(k, len(jobs), "frames to remeasure", flush=True)
    fixes = []
    miss = []
    cache = STAGE / (k + "-measurements.jsonl")
    cache.parent.mkdir(parents=True, exist_ok=True)
    reuse = {}
    if cache.exists():
        for s in cache.read_text().splitlines():
            if s:
                key, record = json.loads(s)
                reuse[key] = record

    def token(job):
        return hashlib.sha256(json.dumps(job, separators=(",", ":")).encode()).hexdigest()

    keys = [token(job) for job in jobs]
    pending = [job for job, key in zip(jobs, keys) if key not in reuse]
    print(k, len(pending), "pending", flush=True)
    with (
        ProcessPoolExecutor(
            workers, initializer=setup, initargs=(state["features"], tp["profiles"], state["fontSources"])
        ) as pool,
        cache.open("a") as log,
    ):
        results = pool.map(fit, pending, chunksize=6)
        for j, key in enumerate(keys):
            if key in reuse:
                n, col, edits, error = reuse[key]
            else:
                n, col, edits, error = next(results)
                if not error:
                    print(json.dumps([key, [n, col, edits, error]]), file=log)
            f = refs[n, col]
            for i, t in edits.items():
                if int(i) < 0:
                    f["content"]["paragraphs"][-int(i) - 1]["after"] = t
                else:
                    f["content"]["characters"][int(i)]["attributes"]["tracking"] = t
            if edits:
                fixes.append([n + 1 + col // 2, col, len(edits)])
            if error:
                miss.append((n, col, error))
            if (j + 1) % 2000 == 0:
                print(k, j + 1, "measured", flush=True)
    assert not miss, (len(miss), miss[:3])
    for n, col, f, cfg, want in jobs:
        for b, x in zip(blocks(f), want, strict=True):
            replace_block(b, x, col)
        assert texts(f) == want
    return dict(pages=len(pp), publishedUnits=len(rows), remeasuredFrames=len(jobs), tracking=fixes)


def progressive(k, *, prepare_only=False):
    p, _ = folders(k)
    book = next(p.glob("*.vay"))
    rows, files, review = plan(k)
    print(k, dict(review["totals"]), flush=True)
    originals = []
    for slug, path in ledgers(k):
        issued = load(baseline(path))["units"]
        if k == "galileo":
            from tools.galileo_title_page import edition_units

            issued = edition_units(issued)
        originals.extend(issued)
    files[book] = sha(baseline(book))
    if k == "prince":
        prince_edit(rows, originals, files, review)
    if k == "riemann":
        riemann_columns(rows)
        riemann_columns(originals)
    doc = unpack(load(baseline(book)))
    layout = inspect_spreads(k, doc["state"], rows, originals, int(os.environ.get("CASE_WORKERS", "12")))
    print(k, "layout verified", len(layout["tracking"]), "frames adjusted", flush=True)
    opening_preview(doc)
    store(doc, stage(book))
    review.update(
        layout=layout,
        progressive=[
            dict(path=str(x.relative_to(SV)), before=files[x], after=sha(stage(x))) for x in files
        ],
    )
    receipt = REVIEW / (k + ".json.gz")
    prior = {}
    if receipt.is_file():
        saved = load(receipt)
        prior = {SV / x["path"]: x["after"] for x in saved["progressive"]}
        if "print" in saved:
            review["print"] = saved["print"]
    if prepare_only:
        dump(STAGE / (k + "-review.json.gz"), review)
        return
    install(files, files, prior)
    dump(receipt, review)
    print(k, "progressive published", sha(book), flush=True)


def install_prepared(k):
    review = load(STAGE / (k + "-review.json.gz"))
    receipt = REVIEW / (k + ".json.gz")
    saved = load(receipt)
    assert saved["print"] == review["print"]
    prior = {SV / x["path"]: x["after"] for x in saved["progressive"]}
    files = {SV / x["path"]: x["before"] for x in review["progressive"]}
    assert files.keys() == prior.keys()
    for item in review["progressive"]:
        assert sha(stage(SV / item["path"])) == item["after"]
    install(files, files, prior)
    dump(receipt, review)
    print(k, "progressive published", flush=True)


if __name__ == "__main__":
    key = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "plan":
        for k in KEYS if key == "all" else [key]:
            print(k, dict(plan(k, False)[2]["totals"]), flush=True)
    elif sys.argv[2:] == ["install"]:
        install_prepared(key)
    else:
        progressive(key, prepare_only=sys.argv[2:] == ["prepare"])
