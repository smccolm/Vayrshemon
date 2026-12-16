"""Render selected high-value readings from the saved state already verified by FileSession."""

from tools.bacon_proof import start_worker, read, BOOK, WORK, CACHE
from tools import bacon_proof
from vayrshemon import pages
from tools.galileo_working import save
from pathlib import Path
import os


def run():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    start_worker(BOOK / (BOOK.name + ".vay"), read("completion-report.json")["sha256"])
    book = bacon_proof.book
    focus = {"0073.015", "0288.002", "0385.001", "0602.006", "0608.008", "0679.010", "0951.004", "0951.005"}
    groups = read("page-index.json")["spreads"]
    loc = {uid[4:]: s["leftPage"] for s in groups for uid in s["unitIds"] if uid[4:] in focus}
    assert set(loc) == focus
    for left in sorted(set(loc.values())):
        for n in (left, left + 1):
            p = book.state["pages"][n - 1]
            stage = CACHE / f"selected-{n}.png"
            pages.render(book, page_id=p["pageId"], path=stage, mode="mono", page_mode="two", dpi=84)
            stage.replace(WORK / "Proofs" / f"page-{n:05}.png")
    save(WORK / "Editorial review" / "focus-pages.json", loc)
    print(loc)


if __name__ == "__main__":
    run()
