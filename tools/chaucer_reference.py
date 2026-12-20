"""Publish the native dictionary supplement with its facing source passages."""

from tools.chaucer_register import SW, SC, SUP, NAME, read, sha, ROOT, HASH, save
from tools.chaucer_layout import setup, layout, lang_state, measure, publish
from tools.translation_policy import validate_edition
from concurrent.futures import ProcessPoolExecutor
from vayrshemon import saved_preview
from vayrshemon.file_api import FileSession
from tools.compose_historical_book import texts


def run():
    rows = read(SW / "ledger.json.gz")["units"]
    vocab = read(SW / "used-vocabulary.json.gz")
    validate_edition(rows, vocab)
    met = {}
    with ProcessPoolExecutor(9, initializer=setup) as pool:
        for i, m in enumerate(pool.map(measure, layout.batches(rows))):
            met.update(m)
            if not i % 35:
                print("Measured", len(met), flush=True)
    bad = {k: v for k, v in met.items() if k.startswith("problem")}
    assert not bad, list(bad.items())[:2]
    setup()
    layout.proto.update(documentId="document.chaucer.reference", title=NAME)
    for f in layout.frames(layout.proto["pages"]):
        f["content"]["document"]["documentId"] = layout.proto["documentId"]
    starts = set()
    pairs = [
        i
        for i, v in enumerate(rows)
        if v["id"].startswith(("d.", "n.", "g.")) or v["chapter"] == "Idioms" and v["id"].endswith("a")
    ]
    for _ in range(14):
        plan = layout.make_plan(rows, met, forced_starts=starts)
        pages = {i: k for k, group in enumerate(plan) for i, t in group}
        move = {i for i in pairs if i not in starts and pages[i] != pages[i + 1]}
        if not move:
            break
        starts.update(move)
    assert all(pages[i] == pages[i + 1] for i in pairs)
    print("Publishing", len(plan) * 2, "pages", flush=True)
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
        section_samples={v["chapter"] for v in rows},
        book_language=lang_state(vocab),
        id_prefix="ctref",
    )
    s = FileSession(ROOT, source_fonts=False, recovery=False)
    s.log.emit = lambda *a, **kw: None
    s.remember = lambda *a, **kw: None
    native = SUP / (NAME + ".vay")
    s.open(native, advance_revision=False)
    assert s.saved_hash == sha(native) and saved_preview.state_hash(s.state) == s.saved_preview["stateSha256"]
    assert len(s.state["pages"]) == 2 * len(plan)
    items = iter(rows)
    for a, b in zip(s.state["pages"][::2], s.state["pages"][1::2], strict=True):
        cols = [texts(f) for p in (a, b) for f in sorted(p["frames"], key=lambda f: int(f["x"]))]
        for fields in zip(*cols, strict=True):
            v = next(items)
            assert fields == (v["text"], v["text"], v["gloss"], v["source"]), v["id"]
    assert next(items, None) is None
    validate_edition(rows, vocab)
    save(
        SW / "reopening.json",
        dict(
            sha256=s.saved_hash,
            pages=2 * len(plan),
            rows=len(rows),
            fourColumns=True,
            previewIdentity=True,
            keptPairs=len(pairs),
        ),
    )
    print("Reopened and matched", len(rows), "rows", flush=True)


if __name__ == "__main__":
    run()
