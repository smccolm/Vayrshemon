"""Verify original and revised PDF streams, destinations, page labels and rendered proof pages."""

from pathlib import Path
import hashlib
import json
import subprocess
import sys
import pymupdf as fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SV = ROOT / "Saves"
TMP = ROOT / ".local/reference-case/final"
OLD = SV / "Archive/Previous editions/Before reference capitalization review"


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(report):
    path = next(Path(x) for x in report["paths"] if x.endswith(".pdf"))
    current = TMP / "revised" / path
    issued = OLD / path if (OLD / path).exists() else SV / path
    assert digest(current) == report["pdf"]
    old = fitz.open(issued)
    new = fitz.open(current)
    assert len(new) == len(old) and new.get_toc() == old.get_toc()
    assert new.get_page_labels() == old.get_page_labels()
    offset = len(new) - report["pages"]
    changed = {i - 1 + offset for i in report["changed"]}
    assert offset in (0, 1) and changed
    for i in range(len(new)):
        a, b = old[i], new[i]
        assert a.rect == b.rect and a.rotation == b.rotation
        assert a.get_links() == b.get_links()
        assert (a.read_contents() != b.read_contents()) == (i in changed), (i, path)
        if i in {0, offset, len(new) - 1} and i not in changed:
            assert a.get_pixmap().samples == b.get_pixmap().samples
        if i in changed:
            assert (
                a.get_pixmap(matrix=fitz.Matrix(0.85, 0.85)).samples
                != b.get_pixmap(matrix=fitz.Matrix(0.85, 0.85)).samples
            )
    return dict(
        file=path.as_posix(), physicalPages=len(new), changed=len(changed), outlines=len(new.get_toc())
    )


def compare(k):
    release = json.loads((TMP / "releases" / (k + ".json")).read_bytes())
    results = [verify(r) for r in [release["master"], *release["volumes"]] if r["changed"]]
    master = release["master"]
    proofs = sorted(master["changed"])
    samples = [proofs[0], proofs[len(proofs) // 2], proofs[-1]]
    img = Image.new("RGB", (3 * 510, 660), "white")
    for j, i in enumerate(samples):
        dest = TMP / (k + str(i))
        subprocess.run(
            [
                "pdftoppm",
                "-singlefile",
                "-r",
                "98",
                "-f",
                str(i),
                "-l",
                str(i),
                "-png",
                str(TMP / "revised" / release["pdf"]),
                str(dest),
            ],
            check=True,
        )
        page = Image.open(dest.with_suffix(".png")).convert("RGB")
        img.paste(page.resize((510, 660), Image.Resampling.LANCZOS), (j * 510, 0))
    img.save(TMP / (k + ".png"))
    print(k, len(results), sum(r["physicalPages"] for r in results), samples, flush=True)
    (TMP / "proofs" / (k + "-pdf.json")).write_text(
        json.dumps(dict(results=results, rasterPages=samples)), encoding="utf8"
    )


if __name__ == "__main__":
    for key in sys.argv[1:]:
        compare(key)
