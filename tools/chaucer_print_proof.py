"""Check the Letter book against its saved native text and exercise the two reading applications."""

from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
import re
import subprocess
import sys
import shutil
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw, ImageOps
from pypdf import PdfReader
from PySide6.QtWidgets import QApplication
from Reader import storage
from Reader.render import Engine, read_image
from tools.bacon_print_proof import workbench_links, reader_links
from tools.chaucer_print import (
    APPROVED_SHA,
    ARCHIVE,
    ROOT,
    TITLE_ART,
    STAGE,
    DEST,
    NATIVE,
    PDF,
    REFERENCE,
    sc,
    engraved_title,
    read,
    save,
    sha,
    WORK,
    SOURCE,
)
from tools.chaucer_register import PACKAGE, SW


def check_title(state, bound, m):
    page = state["pages"][0]
    title = sc.pe.text_of(page)
    ed = state["printEdition"]
    first = ed["pages"][page["pageId"]]
    assert first["kind"] == "title" and not first["lines"] and not first["paths"]
    assert sc.pe.illustrated_title_text(first, title) == title
    assert [title] == m["titleTypography"]["nativeLines"]
    (placement,) = first["images"]
    assert placement["asset"] == m["titleArtwork"]["sha256"] == sha(TITLE_ART) == APPROVED_SHA
    assert set(ed["assets"]) == {APPROVED_SHA}
    assert b64decode(ed["assets"][APPROVED_SHA]["png"], validate=True) == TITLE_ART.read_bytes()
    assert placement["rect"] == m["titleArtwork"]["rectPt"]
    x, y, w, h = placement["rect"]
    assert 0 <= x <= 612-w and 0 <= y <= 792-h
    printed = bound.pages[1]
    assert any(op == b"cm" and max(abs(float(a)-b) for a,b in zip(row, (w,0,0,h,x,792-y-h))) < .001
               for row,op in printed.get_contents().operations)
    (img,) = printed.images
    with Image.open(TITLE_ART) as full:
        assert full.size == tuple(m["titleArtwork"]["pixels"]) == img.image.size == (4408, 5708)
        assert abs(w / h - full.width / full.height) < 1e-6
        assert img.image.convert("RGB").tobytes() == full.convert("RGB").tobytes()
        lettering = full.crop((994, 2380, 3414, 2752)).convert("L")
    if "previousNativeSha256" not in m:
        family, (stamp,) = engraved_title.engraved_lines([title], m["titleTypography"]["sizePt"])
        assert family == m["titleTypography"]["font"]
        paper = Image.new("L", stamp.size, 255)
        paper.paste(stamp.convert("L"), mask=stamp.getchannel("A"))
        assert paper.size == lettering.size and paper.tobytes() == lettering.tobytes()
        return {}
    prior = next(p for p in (DEST, ARCHIVE)
                 if (p / NATIVE).is_file() and sha(p / NATIVE) == m["previousNativeSha256"])
    assert sha(prior / PDF) == m["previousPdfSha256"]
    before = sc.unpack(sc.read(prior / NATIVE))["state"]
    previous = before["printEdition"]
    original_key = engraved_title.verify(before, title)
    assert original_key == m["titleTypography"]["assetSha256"]
    with Image.open(BytesIO(b64decode(previous["assets"][original_key]["png"]))) as original:
        assert original.size == lettering.size and lettering.tobytes() == original.convert("L").tobytes()
    previous["pages"][page["pageId"]]["images"] = first["images"]
    assert dict(previous, assets=ed["assets"]) == ed
    assert before["pages"] == state["pages"] and before["language"] == state["language"]
    assert before["pageNumbering"] == state["pageNumbering"]
    assert sha(prior / "passage-pages.json.gz") == sha(STAGE / "passage-pages.json.gz")
    with PdfReader(prior / PDF) as original:
        assert original.page_labels == bound.page_labels
        for i, (a, b) in enumerate(zip(original.pages, bound.pages, strict=True)):
            assert a.mediabox == b.mediabox and a.indirect_reference.idnum == b.indirect_reference.idnum
            if i != 1:
                assert a.get_contents().get_data() == b.get_contents().get_data(), i+1
    return dict(identicalSubsequentNativePages=len(state["pages"])-1,
                identicalOtherPdfDrawingStreams=len(bound.pages)-1, passageIndexUnchanged=True)


def prove():
    native, pdf = STAGE / NATIVE, STAGE / PDF
    m = sc.read(STAGE / "edition-manifest.json")
    state = sc.unpack(sc.read(native))["state"]
    assert sha(native) == m["nativeSha256"] and sha(pdf) == m["pdfSha256"]
    assert sha(SOURCE) == m["sourceProgressiveSha256"] == read(SW / "publication.json")["nativeSha256"]
    assert sha(WORK / "ledger.json.gz") == m["ledgerSha256"]
    assert sha(PACKAGE / "lexicon.json") == m["registerSha256"]
    ed = state["printEdition"]
    ref = sc.unpack(sc.read(REFERENCE))["state"]
    assert sha(REFERENCE) == m["galileoTemplateSha256"]
    assert ref["printEdition"]["typography"] == ed["typography"]
    assert state["pageNumbering"] == ref["pageNumbering"]
    sc.pe.validate(state)
    page_numbers = {p["pageId"]: n for n, p in enumerate(state["pages"], 1)}
    links = {page_numbers[pid]: rows for pid, rows in sc.pe.contents_links(state).items()}
    number_links = sum(map(len, links.values()))
    assert [link["page"] for n in sorted(links) for link in links[n]] == [
        v + 6 for v in m["chapterFolios"].values()
    ]
    lines = words = 0
    with PdfReader(pdf) as bound:
        assert len(bound.pages) == m["nativePages"] + 1 == m["pdfPages"]
        unchanged = check_title(state, bound, m)
        print("Title, engraving and unchanged pages verified", unchanged, flush=True)
        assert bound.get_destination_page_number(bound.open_destination) == 1
        for n in (0, 2):
            assert not bound.pages[n].images and not bound.pages[n].extract_text().strip()
        assert all((p.mediabox.width, p.mediabox.height) == (612, 792) for p in bound.pages)
        for n, page in enumerate(state["pages"], 1):
            spec = ed["pages"][page["pageId"]]
            assert page["margins"] == ref["pages"][0 if n == 1 else 5 + (n % 2)]["margins"], n
            assert spec["folio"] == (n - 6 if n >= 7 else None)
            text = sc.pe.text_of(page)
            stream = bound.pages[n].get_contents().get_data()
            spans = [
                bytes.fromhex(run.decode()).decode("utf-16-be")
                for run in re.findall(rb"/ActualText <FEFF([0-9a-f]+)>", stream)
            ]
            if n >= 7:
                assert spans.pop() == sc.digits(n - 6), n
            assert " ".join(spans).split() == text.split(), (n, spans[:2], text[:60])
            words += len(text.split())
            lines += len(spec["lines"])
            if n >= 7:
                for a, b in zip(spec["lines"], spec["lines"][1:]):
                    assert b["baseline"] > a["baseline"], (n, a, b)
        for n, rows in links.items():
            for ref, row in zip(bound.pages[n]["/Annots"], rows, strict=True):
                assert ref.get_object()["/Dest"][0] == bound.pages[row["page"]].indirect_reference
    assert number_links == m["contentsLinks"] == 51
    print("Verified searchable text, typography, folios and destinations", lines, words, flush=True)
    clicks = workbench_links(native, links)
    assert clicks == number_links * 2
    print("Workbench clicks", clicks, flush=True)
    ids = read(STAGE / "passage-pages.json.gz")["nativePages"]
    selected = sorted(
        {
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            30,
            31,
            32,
            98,
            139,
            170,
            195,
            204,
            217,
            243,
            244,
            297,
            318,
            319,
            343,
            357,
            425,
            480,
            554,
            566,
            587,
            633,
            634,
            643,
            m["nativePages"] - 1,
            m["nativePages"],
            *(
                ids[k][0]
                for k in (
                    "CT07210",
                    "CT08122",
                    "CT19854",
                    "CT21041",
                    "CT21446.2",
                    "CT22016",
                    "CT22603",
                    "CT22823",
                    "CT22875",
                    "CT22989",
                    "CT23105",
                    "CT23240",
                )
            ),
            next(n for n, p in enumerate(state["pages"], 1) if "\u2014" in sc.pe.text_of(p)),
            *(ids[k][0] for k in m["longVerses"][:3]),
        }
    )
    out = STAGE / "proofs"
    out.mkdir(exist_ok=True)

    def render(n):
        subprocess.run(
            [
                "pdftoppm",
                "-f",
                str(n + 1),
                "-l",
                str(n + 1),
                "-r",
                "96",
                "-singlefile",
                "-png",
                str(pdf),
                str(out / f"pdf-{n}"),
            ],
            check=True,
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(render, selected))
    engine = Engine(storage.build(native)["cache"])
    try:
        reader_clicks = reader_links(engine, links)
        assert reader_clicks == number_links * 2
        for n in selected:
            with Image.open(out / f"pdf-{n}.png") as printed:
                im = read_image(engine.render(n, "white", "two", 1)["path"])
                assert im.save(str(out / f"native-{n}.png"))
                with Image.open(out / f"native-{n}.png") as saved:
                    assert saved.size == printed.size
                    bounds = [
                        ImageOps.invert(p.convert("L")).point(lambda x: 255 if x > 65 else 0).getbbox()
                        for p in (saved, printed)
                    ]
                    if n == 2:
                        assert bounds == [None, None]
                    else:
                        assert max(abs(a - b) for a, b in zip(*bounds)) <= 2, (n, bounds)
    finally:
        engine.index.close()
    for i in range(0, len(selected), 9):
        batch = selected[i : i + 9]
        sheet = Image.new("RGB", (3 * 270, ((len(batch) + 2) // 3) * 362), "#e0e0e0")
        draw = ImageDraw.Draw(sheet)
        for j, n in enumerate(batch):
            with Image.open(out / f"pdf-{n}.png") as im:
                im.thumbnail((257, 332))
                x = j % 3 * 270 + 6
                y = j // 3 * 362 + 5
                sheet.paste(im, (x, y))
                draw.text((x, y + 336), f"Native {n} / PDF {n + 1}", fill="black")
        sheet.save(out / f"sheet-{i // 9 + 1}.jpg", quality=90)
    sc.write(
        STAGE / "proof-validation.json",
        dict(
            nativeSha256=m["nativeSha256"],
            pdfSha256=m["pdfSha256"],
            readerContentsClicks=reader_clicks,
            workbenchContentsClicks=clicks,
            pdfContentsLinks=number_links,
            engravedTitleVerified=True,
            approvedTitleSha256=APPROVED_SHA,
            titlePixelsCompared=m["titleArtwork"]["pixels"],
            engravedTitlePixelsMatch=True,
            **unchanged,
            searchableNativeTitlePreserved=True,
            galileoTypographyAndMarginsMatch=True,
            renderedNativePages=selected,
            readerAndPdfInkBoundsMatch=True,
            visuallyReviewedPages=[],
            pdfTextWordsIncludingNavigation=words,
            linesExcludingFoliosAndEngravedTitle=lines,
            printedFolios=m["nativePages"] - 6,
            verifiedPdfPages=m["pdfPages"],
        ),
    )
    print("Proof pages", selected, flush=True)


def install():
    # Run only after inspecting the contact sheets for this pair of hashes.
    m = read(STAGE / "edition-manifest.json")
    proof = read(STAGE / "proof-validation.json")
    replace = DEST.exists()
    if replace:
        if ARCHIVE.exists():
            raise FileExistsError(ARCHIVE)
        assert m["previousNativeSha256"] == sha(DEST / NATIVE)
        assert m["previousPdfSha256"] == sha(DEST / PDF)
        assert proof["identicalSubsequentNativePages"] == m["nativePages"] - 1
        assert proof["identicalOtherPdfDrawingStreams"] == m["pdfPages"] - 1
        assert proof["passageIndexUnchanged"]
    assert m["titleArtwork"]["sha256"] == proof["approvedTitleSha256"] == sha(TITLE_ART) == APPROVED_SHA
    assert proof["engravedTitlePixelsMatch"] and proof["titlePixelsCompared"] == m["titleArtwork"]["pixels"]
    assert proof["readerContentsClicks"] == proof["workbenchContentsClicks"] == 2 * m["contentsLinks"]
    assert proof["pdfContentsLinks"] == m["contentsLinks"] and 1 in proof["renderedNativePages"]
    assert m["nativeSha256"] == sha(STAGE / NATIVE) == proof["nativeSha256"]
    assert m["pdfSha256"] == sha(STAGE / PDF) == proof["pdfSha256"]
    assert m["sourceProgressiveSha256"] == sha(SOURCE)
    assert m["registerSha256"] == sha(PACKAGE / "lexicon.json")
    assert m["ledgerSha256"] == sha(WORK / "ledger.json.gz")
    assert m["pdfPages"] == m["nativePages"] + 1 and m["firstBodyPage"] == 7
    proof["visuallyReviewedPages"] = proof["renderedNativePages"]
    proof["visualReviewFormat"] = (
        "Contact sheets of Poppler renders, labelled by native and physical PDF page"
    )
    with TemporaryDirectory(dir=DEST.parent) as temp:
        book = Path(temp) / DEST.name
        sheets = book / "Working" / "Proofs"
        if replace:
            shutil.copytree(DEST, book)
            old_proof = read(DEST / "proof-validation.json")
            if "additionalPrintedProof" in old_proof:
                proof["additionalPrintedProof"] = old_proof["additionalPrintedProof"]
        sheets.mkdir(parents=True, exist_ok=True)
        for f in (PDF, NATIVE, "edition-manifest.json", "passage-pages.json.gz"):
            shutil.copy2(STAGE / f, book / f)
            assert sha(STAGE / f) == sha(book / f)
        for j in range((len(proof["renderedNativePages"]) + 8) // 9):
            shutil.copy2(STAGE / "proofs" / f"sheet-{j + 1}.jpg", sheets)
        for kind in ("native", "pdf"):
            shutil.copy2(STAGE / "proofs" / f"{kind}-1.png", sheets / f"title-{kind}.png")
        save(book / "proof-validation.json", proof)
        (book / "Printing notes.txt").write_text(
            f"""Geoffrey Chaucer
The Canterbury Tales · Vayrshemon · Letter print edition

Use The Canterbury Tales - Duplex Print.pdf for printing. Choose US Letter
(8.5 × 11 inches), portrait, actual size (100%), two-sided, flip on the long
edge. Print all {m["pdfPages"]} pages in order on {m["duplexSheets"]} sheets. Keep blank pages enabled.
The mirrored margins already include the binding allowance.

Keep PDF page 1 blank. The illustrated title is on PDF page 2, its verso is
blank, and the historical title follows on page 4. The contents on pages
5 through 7 link to 51 section openings. Printed folio 1 begins on PDF
page 8. The appendix includes The Tale of Gamelyn.

For the editable native book, open The Canterbury Tales.vay in facing-page
view. Add one to a native page number to find its physical PDF page.
The contents give printed Unta folios. Add seven to a numbered folio
to locate it in the PDF.

The illustrated title pairs Chaucer with Chanticleer and the fox above the
road to Canterbury. The embedded plate retains all 4,408 × 5,708 pixels
and the original searchable Vayrshemon title.

This printing includes the review of all 108 previously flagged lines.
Other readings remain provisional. The supplement records the alternate name
for Nebuchadnezzar at TXT 9194. For textual evidence see the four-column
edition's Working/Editorial review/Open the line comparisons.html.
The proof checks cover reproduction and layout. The source review remains
computer-assisted.
""",
            encoding="utf8",
        )
        if replace:
            # Preserve the preceding index alongside its book. Change only this printing's entries.
            index = WORK / "Editorial review/verified-publications.json"
            receipt = read(index)
            prefix = DEST.relative_to(ROOT).as_posix() + "/"
            for name, digest in receipt["files"].items():
                if name.startswith(prefix):
                    assert sha(ROOT / name) == digest, name
            for f in book.rglob("*"):
                if f.is_file():
                    receipt["files"][prefix + f.relative_to(book).as_posix()] = sha(f)
            receipt["files"][TITLE_ART.relative_to(ROOT).as_posix()] = APPROVED_SHA
            updated = Path(temp) / index.name
            save(updated, receipt)
            ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(index, ARCHIVE.parent / index.name)
            DEST.rename(ARCHIVE)
        try:
            book.rename(DEST)
            if replace:
                updated.replace(index)
        except OSError:
            if replace:
                if not book.exists():
                    DEST.rename(book)
                ARCHIVE.rename(DEST)
            raise
    print("Installed", DEST, m["nativeSha256"], m["pdfSha256"])


if __name__ == "__main__":
    if sys.argv[1:] == ["install-reviewed"]:
        install()
    elif not sys.argv[1:]:
        app = QApplication([])
        prove()
    else:
        raise SystemExit("Use no arguments to proof, then install-reviewed after visual inspection.")
