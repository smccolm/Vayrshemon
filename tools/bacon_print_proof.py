"""Compare the Bacon printing with native Reader pages, type, folios and destinations."""

from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import re
import subprocess
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageOps
from pypdf import PdfReader
from PySide6.QtCore import QRectF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from Reader import storage
from Reader.app import Window
from Reader.render import Engine, read_image
from tools.bacon_print import ARCHIVE, DEST, STAGE, NATIVE, PDF, REFERENCE, TITLE_ART, APPROVED_SHA, sc
from tools import engraved_title
from tools.bacon_proof import read
from tools.riemann_print_proof import workbench_links


def check_design(state, m):
    ref = sc.unpack(sc.read(REFERENCE))["state"]
    ed = state["printEdition"]
    assert m["galileoTemplateSha256"] == sc.digest(REFERENCE)
    assert state["pageNumbering"] == ref["pageNumbering"]
    assert ed["typography"] == ref["printEdition"]["typography"]
    for n, p in enumerate(state["pages"]):
        other = ref["pages"][n if n < 5 else 6 - n % 2]
        assert p["margins"] == other["margins"]
        spec = ed["pages"][p["pageId"]]
        assert spec["folio"] == (n - 3 if n >= 4 else None)
        assert not spec["paths"]
        if n:
            assert not spec["images"]
    setting = m["titleTypography"]
    title = sc.pe.text_of(state["pages"][0])
    assert setting["sizePt"] == 60 and len(setting["nativeLines"]) == 2
    assert title == " ".join(setting["nativeLines"])
    first = ed["pages"][state["pages"][0]["pageId"]]
    assert not first["lines"] and first["kind"] == "title"
    assert sc.pe.illustrated_title_text(first, title) == title
    (placement,) = first["images"]
    x, y, w, h = placement["rect"]
    plate = m["titleArtwork"]
    assert plate["sha256"] == placement["asset"] == sc.digest(TITLE_ART) == APPROVED_SHA
    assert placement["rect"] == plate["rectPt"] and 0 <= x <= 612-w and 0 <= y <= 792-h
    assert b64decode(ed["assets"][APPROVED_SHA]["png"], validate=True) == TITLE_ART.read_bytes()
    family, stamps = engraved_title.engraved_lines(setting["nativeLines"], 60)
    assert family == setting["font"] == "Thimfora Engraved 09 Charcoal Etching"
    with Image.open(TITLE_ART) as full:
        assert full.size == tuple(plate["pixels"]) == (4408, 5708)
        assert abs(w / h - full.width / full.height) < 1e-6
        expected = Image.new("L", (max(s.width for s in stamps), sum(s.height for s in stamps) + 100), 255)
        left, top = (full.width - expected.width) // 2, 579 * 4
        pixels = full.crop((left, top, left + expected.width, top + expected.height))
        for stamp, dy in zip(stamps, (0, pixels.height - stamps[1].height), strict=True):
            expected.paste(stamp.convert("L"), ((pixels.width - stamp.width) // 2, dy), stamp.getchannel("A"))
        assert expected.tobytes() == pixels.tobytes()
    return title


def compare_previous(state, bound, m):
    if "previousPdfSha256" not in m:
        return {}
    prior = next(p for p in (DEST, ARCHIVE)
                 if (p / NATIVE).is_file() and sc.digest(p / NATIVE) == m["previousNativeSha256"])
    assert sc.digest(prior / PDF) == m["previousPdfSha256"]
    before = sc.unpack(sc.read(prior / NATIVE))["state"]
    assert before["pages"] == state["pages"] and before["language"] == state["language"]
    old, new = before["printEdition"], state["printEdition"]
    pid = state["pages"][0]["pageId"]
    assert engraved_title.verify(before, sc.pe.text_of(state["pages"][0])) == m["titleTypography"]["assetSha256"]
    # Compare every layout field except the single plate and its asset dictionary.
    assert set(old["assets"]) == {m["titleTypography"]["assetSha256"]}
    assert set(new["assets"]) == {APPROVED_SHA}
    old["pages"][pid]["images"] = new["pages"][pid]["images"]
    assert dict(old, assets=new["assets"]) == new
    with PdfReader(prior / PDF) as original:
        assert original.page_labels == bound.page_labels
        assert bound.get_destination_page_number(bound.open_destination) == 1
        for i, (a, b) in enumerate(zip(original.pages, bound.pages, strict=True)):
            assert a.mediabox == b.mediabox
            assert a.indirect_reference.idnum == b.indirect_reference.idnum
            if i != 1:
                assert a.get_contents().get_data() == b.get_contents().get_data(), i+1
    return dict(identicalSubsequentNativePages=len(state["pages"])-1,
                identicalOtherPdfDrawingStreams=len(bound.pages)-1)


def reader_links(engine, expected):
    with patch("Reader.control.Server"):
        window = Window()
    window.meta = engine.index.meta
    window.schedule = lambda: None
    window.fit_mode = None
    window.zoom = 0.67
    window.resize(1450, 840)
    window.show()
    QApplication.processEvents()
    index = {page["pageId"]: i for i, page in enumerate(window.meta["headers"], 1)}
    links = {index[k]: rows for k, rows in window.meta["contentsLinks"].items()}
    assert expected == links
    clicks = 0
    for mode in ("one", "two"):
        window.mode = mode
        for toc, rows in sorted(links.items()):
            for row in rows:
                window.navigate(page=toc)
                area = dict(window.canvas.geometry_pages())[toc]
                point = (area.topLeft() + QRectF(*row["bounds"]).center() * (96 / 72)) * window.zoom
                point += window.canvas.page_origin()
                assert window.canvas.link_at(point) == row["page"]
                QTest.mouseClick(window.canvas.viewport(), Qt.MouseButton.LeftButton, pos=point.toPoint())
                assert window.page == row["page"]
                clicks += 1
    window.meta = None
    window.close()
    return clicks


def check_printed_text(state, bound):
    """Read the PDF's text spans back independently and compare with the four-column ledger."""
    words = []
    carry = False
    body_lines = 0
    for n, page in enumerate(state["pages"], 1):
        if n in (1, 2, 4):
            continue
        text = sc.pe.text_of(page)
        lines = state["printEdition"]["pages"][page["pageId"]]["lines"]
        stream = bound.pages[n].get_contents().get_data()
        spans = [
            bytes.fromhex(run.decode()).decode("utf-16-be")
            for run in re.findall(rb"/ActualText <FEFF([0-9a-f]+)>", stream)
        ]
        if n >= 5:
            assert spans.pop() == sc.digits(n - 4)
            # Continuations have a preserved space at the break. Paragraphs begin after a newline.
            if carry:
                assert len(lines) >= 2 and "\n" not in text[lines[0]["end"] : lines[1]["start"]], n
            carry = text.endswith(" ")
            if carry:
                assert len(lines) >= 2 and "\n" not in text[lines[-2]["end"] : lines[-1]["start"]], n
            body_lines += len(lines)
        assert " ".join(spans).split() == text.split(), n
        words.extend(" ".join(spans).split())
    assert not carry
    units = read("ledger.json.gz")["units"]
    assert words == " ".join(row["text"] for row in units).split()
    return dict(pdfSourceWordsChecked=len(words), bodyLines=body_lines, noIsolatedParagraphLines=True)


def prove():
    native, pdf = STAGE / NATIVE, STAGE / PDF
    m = sc.read(STAGE / "edition-manifest.json")
    state = sc.unpack(sc.read(native))["state"]
    assert sc.digest(native) == m["nativeSha256"] and sc.digest(pdf) == m["pdfSha256"]
    title = check_design(state, m)
    ed = state["printEdition"]
    page_numbers = {p["pageId"]: n for n, p in enumerate(state["pages"], 1)}
    links = {page_numbers[pid]: rows for pid, rows in sc.pe.contents_links(state).items()}
    number_links = sum(map(len, links.values()))
    with PdfReader(pdf) as bound:
        assert len(bound.pages) == m["nativePages"] + 1 == m["pdfPages"]
        coverage = check_printed_text(state, bound)
        unchanged = compare_previous(state, bound, m)
        for n in (0, 2):
            assert not bound.pages[n].images and not bound.pages[n].extract_text().strip()
        stream = bound.pages[1].get_contents().get_data()
        assert re.findall(rb"/ActualText <FEFF([0-9a-f]+)>", stream) == [
            title.encode("utf-16-be").hex().encode()
        ]
        (img,) = bound.pages[1].images
        x, y, w, h = m["titleArtwork"]["rectPt"]
        assert any(op == b"cm" and max(abs(float(a)-b) for a,b in zip(row, (w,0,0,h,x,792-y-h))) < .001
                   for row,op in bound.pages[1].get_contents().operations)
        raw = b64decode(ed["assets"][APPROVED_SHA]["png"])
        with Image.open(BytesIO(raw)) as original:
            assert (
                img.image.size == original.size
                and img.image.convert("RGB").tobytes() == original.convert("RGB").tobytes()
            )
        for n, rows in links.items():
            for ref, row in zip(bound.pages[n]["/Annots"], rows, strict=True):
                assert ref.get_object()["/Dest"][0] == bound.pages[row["page"]].indirect_reference
    assert number_links == m["contentsLinks"] == 2
    clicks = workbench_links(native, links)
    assert clicks == number_links * 2
    second = m["chapterFolios"]["Book II"] + 4
    last = m["nativePages"]
    selected = {
        1,
        2,
        3,
        4,
        5,
        6,
        15,
        16,
        second - 1,
        second,
        second + 1,
        second + 2,
        second + (last - second) // 2,
        last - 2,
        last - 1,
        last,
    }
    for row in ed["verses"]:
        if row["id"] in {"bac.0626.001", "bac.0630.001", "bac.0644.001", "bac.0649.001"}:
            selected.add(page_numbers[row["fragments"][0]["pageId"]])
    selected = sorted(selected)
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
            engravedTitlePixelsMatch=True,
            approvedTitleSha256=APPROVED_SHA,
            titlePixelsCompared=m["titleArtwork"]["pixels"],
            searchableNativeTitlePreserved=True,
            **unchanged,
            galileoTypographyAndMarginsMatch=True,
            renderedNativePages=selected,
            readerAndPdfInkBoundsMatch=True,
            visuallyReviewedPages=[],
            **coverage,
        ),
    )
    print("Proof pages", selected, flush=True)


if __name__ == "__main__":
    app = QApplication([])
    prove()
