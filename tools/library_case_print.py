"""Apply reviewed case deltas to saved Letter records, preserving page and link identity."""

import io
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject
from PySide6.QtCore import QRectF
from PySide6.QtWidgets import QApplication

from tools.corpus_clause_pdf import play_page
from tools.library_capitalization import (
    REVIEW,
    ROOT,
    STAGE,
    SV,
    baseline,
    blocks,
    dump,
    folders,
    install,
    ledgers,
    load,
    old,
    opening_preview,
    ordered_hash,
    replace_block,
    sha,
    stage,
    store,
)
from tools.shakespeare_collected import Typesetter
from tools.shakespeare_collected_pdf import Canvas, VectorPrint
from vayrshemon import print_edition as pe
from vayrshemon.native_storage import unpack


def targets(k):
    before = {}
    after = {}
    for slug, path in ledgers(k):
        pre = load(old(path))["units"]
        post = load(path)["units"]
        for a, b in zip(pre, post, strict=True):
            uid = slug + "/" + a["id"] if k == "shakespeare" else a["id"]
            assert dict(a, text=b["text"], gloss=b["gloss"]) == b
            before[uid] = a["text"]
            after[uid] = b["text"]
    return before, after


def record(r, pages):
    return "".join(pages[f["pageId"]][f["start"] : f["end"]] for f in r["fragments"])


def update_records(k, state, before, after):
    ed = state["printEdition"]
    pages = {p["pageId"]: pe.text_of(p) for p in state["pages"]}
    lines = {}
    seen = set()
    verified = 0
    changes = {uid for uid in before if before[uid] != after[uid]}
    for r in ed["verses"]:
        key = r["id"]
        t = record(r, pages)
        target = t
        if key in before and t in (before[key], after[key]):
            target = after[key]
            seen.add(key)
            verified += 1
        elif key in changes:
            raise ValueError(("print variant", key, t[:70], before[key][:70]))
        elif key.startswith("nav/front"):
            for uid in changes:
                if len(before[uid]) > 14:
                    target = target.replace(before[uid], after[uid])
        if target == t:
            continue
        r["sha256"] = pe.hash_text(target)
        off = 0
        for f in r["fragments"]:
            pid = f["pageId"]
            start, end = f["start"], f["end"]
            raw = target[off : off + end - start]
            off += end - start
            if pages[pid][start:end] != raw:
                lines.setdefault(pid, list(pages[pid]))[start:end] = raw
        assert off == len(t)
    if changes - seen:
        raise ValueError(("missing", len(changes - seen), sorted(changes - seen)[:12]))
    for pid, x in lines.items():
        pages[pid] = "".join(x)
    for r in ed["verses"]:
        if r["id"] in seen:
            assert record(r, pages) == after[r["id"]]
    if k == "riemann":
        from itertools import groupby

        units = load(ledgers(k)[0][1])["units"]
        records = {r["id"]: record(r, pages) for r in ed["verses"]}
        verified = 0
        for num, items in groupby(
            (u for u in units if u["chapter"] != "Contents"), key=lambda u: u["sourceParagraph"]
        ):
            rows = list(items)
            key = "rh.paragraph." + str(num) if rows[0]["kind"] == "prose" else rows[0]["id"]
            assert records[key] == " ".join(u["text"] for u in rows)
            verified += len(rows)
        assert verified == 45359
    return {k: pages[k] for k in lines}, verified


def rewrap(proof, lines, start, txt, left, right):
    """Try moving whole words forward, stopping as soon as the old break is recovered.

    Never cross a page, a paragraph or a quantity. Reject a trial if its ink
    would touch another line. Keep the issued body face, baselines and measure.
    """
    trial = deepcopy(lines)
    a = trial[start]["start"]
    for j in range(start, len(lines)):
        line = trial[j]
        if line.get("sizePt", 26) != 26 or line["prefix"] or abs(line["bounds"][0] - left) > 2:
            return []
        stop = line["end"]
        if j != start and "\n" in txt[lines[j - 1]["end"] : line["start"]]:
            return []
        if any(x.isdigit() for x in txt[a:stop]):
            return []
        ends = [m.end() + a for m in re.finditer(r"\S+", txt[a:stop])]
        if not ends or ends[-1] != stop:
            return []
        if j + 1 < len(lines) and stop < len(txt) and not txt[stop].isspace():
            return []
        end = next(
            (e for e in reversed(ends) if proof.ink(txt[a:e], 26).width() <= right - left - 0.01), None
        )
        if not end or (end < stop and not line.get("wordGapPt")):
            return []
        line.update(start=a, end=end)
        line["bounds"][0] = left
        if line.get("wordGapPt"):
            gaps = len(txt[a:end].split()) - 1
            if gaps < 1 or (right - left - proof.ink(txt[a:end], 26).width()) / gaps > 10:
                return []
            line["bounds"][2] = right - left
        position(proof, txt[a:end], line, left, right, Counter())
        if line.get("sizePt", 26) != 26:
            return []
        if end == stop:
            affected = range(start, j + 1)
            if any(
                QRectF(*trial[i]["bounds"]).intersects(QRectF(*r["bounds"]))
                for i in affected
                for index, r in enumerate(trial)
                if index != i
            ):
                return []
            lines[start : j + 1] = trial[start : j + 1]
            return affected
        a = end
        while a < stop and txt[a] == " ":
            a += 1
    return []


def position(proof, t, line, left, right, counts):
    gap = line.get("wordGapPt", 0)
    sz = line.get("sizePt", 26)
    prior = QRectF(*line["bounds"])
    mid = prior.center().x()
    center = abs(mid - (left + right) / 2) < 0.03 and not gap
    start = prior.left()
    # Resolve marginal overrun with the closest available integer type size.
    # Avoid changing the page map or moving a numeral or verse across a line.
    size = sz
    while True:
        ink = proof.ink(t, size)
        if ink.width() <= right - start + 0.005:
            break
        size -= 1
        assert size >= sz - 1, (sz, t)
    if size != sz:
        line["sizePt"] = size
        counts["onePointFits"] += 1
    if gap:
        n = len(t.split()) - 1
        assert n > 0
        gap = max(0, (prior.width() - ink.width()) / n)
        line["wordGapPt"] = gap
        ink = ink.adjusted(0, 0, gap * n, 0)
    x = (mid - ink.width() / 2 if center else start) - ink.left()
    bounds = ink.translated(x, line["baseline"])
    assert bounds.left() >= left - 0.01 and bounds.right() <= right + 0.01, (left, right, t, bounds)
    line.update(x=x, width=bounds.width(), bounds=list(bounds.getRect()))


def compose_runin(n):
    from tools.corpus_clause_bible_print import layout

    _app = QApplication.instance() or QApplication([])
    layout.STAGE = STAGE / "runin"
    layout.compose_book(n)


def bible_pages(state, before, after, q, counts):
    """A verse shares the remainder of a line with the following verse.
    Use the Printing 2 compositor from the start of each affected book.
    """
    from tools.corpus_clause_bible_print import centered, shift, verses_from_print

    ed = state["printEdition"]
    assert verses_from_print(state) == list(before.items())
    books = {int(key[:2]) for key in before if before[key] != after[key]}
    us = load(ledgers("bible")[0][1])["units"]
    work = STAGE / "runin"
    jobs = []
    for n in sorted(books):
        path = work / "input" / f"{n:02}.json"
        out = work / "books" / path.name
        dump(
            path,
            [
                {f: u[f] for f in ("id", "text", "chapter", "verse", "reference")}
                for u in us
                if int(u["id"][:2]) == n
            ],
        )
        if not out.exists() or load(out)["inputSha256"] != sha(path):
            jobs.append(n)
    if jobs:
        with ProcessPoolExecutor(9) as pool:
            list(pool.map(compose_runin, jobs))
    indexes = {r["number"]: r for r in load(q / "book-index.json")}
    chapters = load(baseline(q / "chapter-index.json"))
    chapter = {(x["book"], x["chapter"]): x for x in chapters}
    records = {r["id"]: r for r in ed["verses"]}
    refs = {u["id"]: u["reference"] for u in us}
    changed = []
    for n in sorted(books):
        idx = indexes[n]
        first = idx["firstNativePage"]
        last = idx["lastNativePage"]
        batch = load(work / "books" / f"{n:02}.json")["pages"]
        assert len(batch) == last - first + 1, (n, len(batch), last - first + 1)
        for key, r in records.items():
            if int(key[:2]) == n:
                r.update(sha256=pe.hash_text(after[key]), fragments=[])
        for num, item in enumerate(batch, first):
            pg = state["pages"][num - 1]
            pid = pg["pageId"]
            spec = ed["pages"][pid]
            for ch in item["chapters"]:
                chapter[idx["name"], ch]["nativePage"] = num
            assert spec["kind"] == item["kind"]
            if spec["side"] == "left":
                shift(item, -18.0)
            if item["kind"] == "opening":
                header = spec["paths"]
                end = next(
                    (j for j, v in enumerate(header) if v["role"] == "chapter-rule-left"), len(header)
                )
                begin = next(
                    (j - 1 for j, v in enumerate(item["paths"]) if v["role"] == "chapter-heading"),
                    len(item["paths"]),
                )
                paths = header[:end] + centered(item["paths"][begin:], pg)
            else:
                paths = centered(item["paths"], pg)
            text = item["text"]
            if text != pe.text_of(pg) or item["lines"] != spec["lines"] or paths != spec["paths"]:
                spec.update(lines=item["lines"], paths=paths, sourceSha256=pe.hash_text(text))
                frame = pg["frames"][0]
                pg["name"] = frame["name"] = frame["content"]["document"]["title"] = (
                    refs[item["rows"][0]["id"]] + " – " + refs[item["rows"][-1]["id"]]
                )
                (run,) = blocks(frame)[0]["runs"]
                run["text"] = text
                changed.append((num, pg, spec))
            for r in item["rows"]:
                records[r["id"]]["fragments"].append(dict(pageId=pid, start=r["start"], end=r["end"]))
    assert verses_from_print(state) == list(after.items())
    counts["booksRecomposed"] = len(books)
    dump(stage(q / "chapter-index.json"), chapters)
    return changed


def page_edits(k, st, proof, updates, counts):
    changed = []
    ed = st["printEdition"]
    for n, page in enumerate(st["pages"], 1):
        pid = page["pageId"]
        if pid not in updates:
            continue
        spec = ed["pages"][pid]
        oldtxt = pe.text_of(page)
        txt = updates[pid]
        (block,) = blocks(page["frames"][0])
        replace_block(block, txt, 0)
        assert txt == pe.text_of(page)
        spec["sourceSha256"] = pe.hash_text(txt)
        left = int(page["margins"]["left"]) / 1e6
        right = 612 - int(page["margins"]["right"]) / 1e6
        changed_lines = set()
        for j, line in enumerate(spec["lines"]):
            if j in changed_lines:
                continue
            a, b = line["start"], line["end"]
            if oldtxt[a:b] == txt[a:b]:
                continue
            counts["lines"] += 1
            changed_lines.add(j)
            if (
                k not in ("galileo", "poems", "bible", "reference")
                and line.get("wordGapPt")
                and proof.ink(txt[a:b], 26).width() > right - left + 0.005
            ):
                moved = rewrap(proof, spec["lines"], j, txt, left, right)
                if moved:
                    counts["rewrappedLines"] += len(moved)
                    changed_lines.update(moved)
                    continue
            position(proof, txt[a:b], line, left, right, counts)
        assert changed_lines, (n, "no visible changes")
        for j in changed_lines:
            line = spec["lines"][j]
            bounds = QRectF(*line["bounds"])
            for h, other in enumerate(spec["lines"]):
                if j != h and bounds.intersects(QRectF(*other["bounds"])):
                    raise ValueError(("ink clearance", n, j, h, bounds, other["bounds"]))
        changed.append((n, page, spec))
    return changed


def write_pdf(k, state, proof, changed, pdf, *, source=None, target=None):
    if not changed:
        return
    output = io.BytesIO()
    c = Canvas(output, pagesize=(612, 792), pageCompression=1)
    if k == "bible":
        sys.path.insert(0, str(pdf.parent / "Authoring"))
        from binding_pdf import Printer

        printer = Printer(c, state)
    else:
        printer = VectorPrint(c, proof)
    for n, page, spec in changed:
        if k == "bible":
            printer.page(page, spec)
        else:
            if k == "reference":
                c.saveState()
                c.setFillColorRGB(17 / 255, 17 / 255, 17 / 255)
                for rule in spec["paths"]:
                    assert rule["role"] == "dictionary-running-head-rule"
                    x, y, width, height = rule["bounds"]
                    c.rect(x, 792 - y - height, width, height, stroke=0, fill=1)
                c.restoreState()
                spec = dict(spec, paths=[])
            play_page(c, printer, proof, state, page, spec)
    c.save()
    output.seek(0)
    fresh = PdfReader(output)
    original = PdfReader(source or baseline(pdf))
    writer = PdfWriter(clone_from=original)
    offset = len(original.pages) - len(state["pages"])
    assert offset in (0, 1, -1)
    for (n, pg, spec), page in zip(changed, fresh.pages, strict=True):
        idx = n - 1 + offset
        for fld in ("/Contents", "/Resources"):
            writer.pages[idx][NameObject(fld)] = page.raw_get(fld).clone(writer)
    target = target or stage(pdf)
    with target.open("wb") as f:
        writer.write(f)
    check = PdfReader(target)
    assert len(check.pages) == len(original.pages) and check.page_layout == original.page_layout

    def outline(source):
        def lst(nodes):
            return [
                lst(e) if isinstance(e, list) else (e.title, source.get_destination_page_number(e))
                for e in nodes
            ]

        return lst(source.outline)

    assert outline(check) == outline(original)
    for (n, page, spec), freshpage in zip(changed, fresh.pages, strict=True):
        idx = n - 1 + offset
        actual = check.pages[idx].get_contents().get_data()
        assert actual == freshpage.get_contents().get_data()
        if k != "bible":
            entries = [
                bytes.fromhex(s.decode()).decode("utf-16-be")
                for s in re.findall(rb"/ActualText <FEFF([0-9a-f]+)>", actual)
            ]
            txt = pe.text_of(page)
            assert entries[: len(spec["lines"])] == [
                txt[line["start"] : line["end"]] for line in spec["lines"]
            ]


def check_preview(key, source, review):
    """An older progressive build could retain the earlier opening thumbnail.
    Update the shell header only, leaving the verified compressed state intact."""
    from vayrshemon.json_stream import write_atomic
    from vayrshemon.saved_preview import validate

    wire = load(source)
    expected = wire["shellPreview"]["stateSha256"]
    if wire["shellPreview"]["pngSha256"] != load(old(source))["shellPreview"]["pngSha256"]:
        return
    book = unpack(wire)
    opening_preview(book)
    preview = book["shellPreview"]
    preview["stateSha256"] = expected
    validate(preview, book["state"])
    if preview == wire["shellPreview"]:
        return
    wire["shellPreview"] = preview
    write_atomic(stage(source), wire)
    assert load(stage(source)) == wire
    entry = next(f for f in review["progressive"] if SV / f["path"] == source)
    install([source], {source: entry["before"]}, {source: entry["after"]})
    entry["after"] = sha(source)
    dump(REVIEW / (key + ".json.gz"), review)


def publish(k):
    p, q = folders(k)
    review = load(REVIEW / (k + ".json.gz"))
    for v in review["progressive"]:
        assert sha(SV / v["path"]) == v["after"]
    if not q:
        return
    if k == "bible":
        check_preview(k, next(p.glob("*.vay")), review)
    book = next(q.glob("*.vay"))
    pdf = next(q.glob("*.pdf"))
    manifest = q / "edition-manifest.json"
    paths = {x: sha(baseline(x)) for x in [book, pdf, manifest]}
    before, after = targets(k)
    doc = unpack(load(baseline(book)))
    st = doc["state"]
    ed = st["printEdition"]
    meta = load(baseline(manifest))
    from vayrshemon.book_fonts import proof_source
    proof = (
        Typesetter(proof_source(st))
        if k != "bible"
        else None
    )
    stats = Counter()
    if k == "bible":
        changed = bible_pages(st, before, after, q, stats)
        verified = len(after)
        index = q / "chapter-index.json"
        if load(baseline(index)) != load(stage(index)):
            paths[index] = sha(baseline(index))
        meta["commonOrderedVerseTextSha256"] = ordered_hash(after)
        meta["printComparison"] = dict(
            nativePages=[n for n, pg, s in changed], method="Printing 2 capitalization review"
        )
    else:
        updates, verified = update_records(k, st, before, after)
        changed = page_edits(k, st, proof, updates, stats)
    print(k, "print", verified, "records checked", len(changed), "pages changed", stats, flush=True)
    for v in review["progressive"]:
        for field in ["sourceSha256", "ledgerSha256"]:
            if ed[field] == v["before"]:
                ed[field] = v["after"]
        for field in ["sourceSha256", "sourceProgressiveSha256", "fourColumnSha256", "ledgerSha256"]:
            if meta.get(field) == v["before"]:
                meta[field] = v["after"]
    if k == "shakespeare":
        ed["ledgerSha256"] = pe.hash_text("\n".join(sha(file) for slug, file in ledgers(k)))
        meta.update(sourceProgressiveSha256=sha(next(p.glob("*.vay"))), ledgerSha256=ed["ledgerSha256"])
    pe.validate(st)
    store(doc, stage(book))
    write_pdf(k, st, proof, changed, pdf)
    if not changed:
        paths.pop(pdf)
    meta["nativeSha256"] = sha(stage(book))
    meta["printSha256" if k == "bible" else "pdfSha256"] = sha(stage(pdf) if changed else pdf)
    meta["capitalizationReview"] = str((REVIEW / (k + ".json.gz")).relative_to(ROOT))
    if k in ("boyle", "dampier"):
        printed = {p["pageId"]: pe.text_of(p) for p in st["pages"]}
        meta["printedNativeTextSha256"] = pe.hash_text(
            "\n".join(record(r, printed) for r in ed["verses"] if not r["id"].startswith("nav/"))
        )
        if k == "boyle":
            meta["sourceNativeTextSha256"] = pe.hash_text("\n".join(after.values()))
    dump(stage(manifest), meta)
    prior = {SV / x["path"]: x["after"] for x in review.get("print", {}).get("files", [])}
    review["print"] = dict(
        verifiedRecords=verified,
        nativePages=len(st["pages"]),
        pdfPages=len(PdfReader(stage(pdf) if changed else pdf).pages),
        changedPages=[n for n, pg, s in changed],
        measurements=stats,
        files=[dict(path=str(x.relative_to(SV)), before=paths[x], after=sha(stage(x))) for x in paths],
    )
    install(paths, paths, prior)
    dump(REVIEW / (k + ".json.gz"), review)
    print(k, "print published", sha(book), flush=True)


def refresh(k):
    """Propagate a gloss-only revision to the Letter source references.
    Verify every mapped native passage before retaining the existing PDF.
    """
    p, q = folders(k)
    receipt = REVIEW / (k + ".json.gz")
    review = load(receipt)
    files = review["print"]["files"]
    for f in review["progressive"] + files:
        assert sha(SV / f["path"]) == f["after"]
    book = next(q.glob("*.vay"))
    manifest = q / "edition-manifest.json"
    previous = {SV / f["path"]: f["after"] for f in files}
    paths = {file: sha(old(file)) for file in [book, manifest]}
    doc = unpack(load(book))
    st = doc["state"]
    ed = st["printEdition"]
    meta = load(manifest)
    before, after = targets(k)
    updates, verified = update_records(k, st, before, after)
    assert not updates and verified == review["print"]["verifiedRecords"]
    assert k not in ("shakespeare", "bible", "riemann")
    ed["sourceSha256"] = sha(next(p.glob("*.vay")))
    ed["ledgerSha256"] = sha(ledgers(k)[0][1])
    meta["sourceSha256" if k == "poems" else "sourceProgressiveSha256"] = ed["sourceSha256"]
    if "ledgerSha256" in meta:
        meta["ledgerSha256"] = ed["ledgerSha256"]
    pe.validate(st)
    store(doc, stage(book))
    meta["nativeSha256"] = sha(stage(book))
    dump(stage(manifest), meta)
    for f in files:
        if SV / f["path"] in paths:
            f["after"] = sha(stage(SV / f["path"]))
    install(paths, paths, previous)
    dump(receipt, review)
    print(k, "confirmed published print passages", verified, flush=True)


if __name__ == "__main__":
    app = QApplication([])
    if sys.argv[2:] == ["refresh"]:
        refresh(sys.argv[1])
    else:
        publish(sys.argv[1])
