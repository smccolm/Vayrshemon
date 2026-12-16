"""Publish the dictionary, word choices, idioms and usage examples in one source-linked supplement."""

from tools.bacon_register import NAME, SUP, SW, SC, HASH, read, sha, ROOT
from tools.bacon_layout import setup, layout, language_state, publish
from tools.translation_policy import validate_edition
from concurrent.futures import ProcessPoolExecutor
import sys, os


def run(preview=False):
    d = SC if preview else SW
    rows = read(d / "ledger.json.gz")["units"]
    validate_edition(rows, read(d / "used-vocabulary.json.gz"))
    for i, r in enumerate(rows, 1):
        r["reference"] = str(i)
    met = {}
    with ProcessPoolExecutor(8, initializer=setup) as pool:
        for i, m in enumerate(pool.map(layout.measure, layout.batches(rows))):
            met.update(m)
            if not i % 40:
                print("Measured", len(met), "reference rows", flush=True)
    setup()
    layout.proto.update(documentId="document.bacon.reference", title=NAME)
    for f in layout.frames(layout.proto["pages"]):
        f["content"]["document"]["documentId"] = layout.proto["documentId"]
    available = int(layout.proto["pages"][0]["frames"][0]["height"]) / 1e6
    # Keep headword and definition together. Move the whole example with them whenever they fit.
    starts = {0}
    pairs = [
        (i, i + 3)
        for i, r in enumerate(rows)
        if r["id"].startswith("d.") or r["chapter"] == "Idioms" and r["id"].endswith("a")
    ]
    for it in range(9):
        plan = layout.make_plan(rows, met, forced_starts=starts)
        pages = {i: k for k, group in enumerate(plan) for i, _ in group}
        move = {i for i, b in pairs if i not in starts and pages[i] != pages[b - 1]}
        if not move:
            break
        starts.update(move)
    assert all(pages[i] == pages[i + 1] for i, _ in pairs)
    print(
        len(rows),
        "rows",
        len(plan) * 2,
        "pages",
        sum(pages[i] != pages[b - 1] for i, b in pairs),
        "long examples on next spread",
        flush=True,
    )
    if preview:
        return
    publish(
        rows,
        plan,
        met,
        layout.proto,
        layout.session,
        layout.fill,
        layout.frames,
        book=SUP,
        work=SW,
        cache=SC,
        title=NAME,
        source_sha=HASH,
        section_samples=set(r["chapter"] for r in rows),
        book_language=language_state(SW),
        id_prefix="bacref",
    )
    from PySide6.QtWidgets import QApplication
    from vayrshemon.file_api import FileSession
    from vayrshemon import saved_preview

    s = FileSession(ROOT, source_fonts=False, recovery=False)
    s.log.emit = lambda *a, **k: None
    native = SUP / (NAME + ".vay")
    s.open(native, advance_revision=False)
    assert s.saved_hash == sha(native) and saved_preview.state_hash(s.state) == s.saved_preview["stateSha256"]
    assert len(s.state["pages"]) == 2 * len(plan)
    print("Reopened supplement, preview and all columns verified")


if __name__ == "__main__":
    run("--preview" in sys.argv)
