"""Compare the paired duplex masters and rasterize changed pages for proofing."""

import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pymupdf as fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SV = ROOT / "Saves"
OLD = SV / "Archive/Previous editions/Before library capitalization review"
REVIEW = SV / "Archive/Editorial reviews/Library capitalization"
TMP = ROOT / ".local/library-capitalization/proofs"


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(k):
    receipt = json.loads(gzip.open(REVIEW / (k + ".json.gz"), "rb").read())
    data = receipt["print"]
    folder = (SV / data["files"][0]["path"]).parent
    pdf = next(folder.glob("*.pdf"))
    previous = OLD / pdf.relative_to(SV)
    if not previous.exists():
        assert not data["changedPages"]
        previous = pdf
    old = fitz.open(previous)
    new = fitz.open(pdf)
    assert len(old) == len(new) == data["pdfPages"]
    assert old.get_toc() == new.get_toc()
    offset = len(new) - data["nativePages"]
    changed = {n + offset - 1 for n in data["changedPages"]}
    links = 0
    for i in range(len(new)):
        p = new[i]
        q = old[i]
        assert p.rect == q.rect and p.rotation == q.rotation

        # An unspecified horizontal destination is NaN in the anthology.
        def nav(pg):
            return [(x.get("kind"), x.get("page"), x["from"], repr(x.get("to"))) for x in pg.get_links()]

        a = nav(p)
        b = nav(q)
        assert a == b, (k, i, len(a), len(b))
        links += len(a)
        if i not in changed:
            assert p.read_contents() == q.read_contents(), (k, i)
        if i in {max(0, offset), len(new) - 1, 0} and i not in changed:
            assert p.get_pixmap().samples == q.get_pixmap().samples
    proof = sorted(changed) if changed else [min(len(new) - 1, offset + 15)]
    samples = sorted({proof[0], proof[len(proof) // 2], proof[-1]})
    TMP.mkdir(exist_ok=True, parents=True)
    strip = Image.new("RGB", (3 * 408, 528), "white")
    for pos, n in enumerate(samples):
        dest = TMP / (k + "-" + str(n + 1))
        subprocess.run(
            [
                "pdftoppm",
                "-png",
                "-singlefile",
                "-r",
                "88",
                "-f",
                str(n + 1),
                "-l",
                str(n + 1),
                str(pdf),
                str(dest),
            ],
            check=True,
        )
        page = Image.open(dest.with_suffix(".png")).convert("RGB")
        assert page.convert("L").getextrema()[0] < 120
        strip.paste(page.resize((408, 528), Image.Resampling.LANCZOS), (408 * pos, 0))
    if len(samples) < 3:
        strip = strip.crop((0, 0, len(samples) * 408, 528))
    strip.save(TMP / (k + ".png"))
    r = dict(
        pdfSha256=digest(pdf),
        pages=len(new),
        contentsLinks=links,
        outlines=len(new.get_toc()),
        preservedPageStreams=len(new) - len(changed),
        proofer="Poppler",
        rasterSamples=[i + 1 for i in samples],
    )
    (TMP / (k + ".json")).write_text(json.dumps(r), encoding="utf8")
    print(k, r["pages"], links, len(changed), r["rasterSamples"], flush=True)


if __name__ == "__main__":
    for key in sys.argv[1:]:
        verify(key)
