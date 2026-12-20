"""Compose the checked ledger as a native facing-spread edition."""

from vayrshemon import book_fonts
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import os, sys
import gzip
import json
from pathlib import Path
from tools.bacon_source import ROOT, WORK, BOOK, CACHE, SOURCE, HASH, TITLE
from tools import riemann_layout as layout
from tools.riemann_pack import publish
from vayrshemon import language
from vayrshemon.archive_language import base

original_fill = layout.fill


def setup():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    layout.setup()
    layout.METRICS = CACHE / "metrics"
    layout.METRICS.mkdir(parents=True, exist_ok=True)
    layout.proto.update(documentId="document.bacon.advancement", title=TITLE)
    for f in layout.frames(layout.proto["pages"]):
        f["content"]["document"]["documentId"] = layout.proto["documentId"]
    face = layout.session.fonts.register(book_fonts.signs_path())
    layout.proto["fontSources"].append(dict(fontId=face.font_id, sha256=face.sha256, path=str(face.path)))
    layout.metrics_signature = layout.stamp([layout.metrics_signature, face.sha256])
    layout.fill = partial(original_fill, extra_font=face)


def language_state(folder=WORK):
    data = language.empty_data()
    parent = json.loads((ROOT / "Saves/Archive/Shakespeare Project 0.13/current-snapshot.json").read_bytes())[
        "snapshot"
    ]["language"]
    for field in ("orthographies", "transliterations", "numberConventions", "inputLayouts"):
        data[field] = parent[field]
    sid = "bacon.advancement"
    data["sources"] = parent["sources"] + [
        dict(
            base(sid, "Francis Bacon · " + TITLE, None, "", status="draft"),
            kind="other",
            path=SOURCE.relative_to(ROOT).as_posix(),
            sha256=HASH,
        )
    ]
    entries = json.load(gzip.open(folder / "used-vocabulary.json.gz"))
    if "¶" in json.dumps(entries, ensure_ascii=False):
        raise ValueError("Printer mark in embedded vocabulary")
    for k, e in entries.items():
        key = "bacon.lex." + k
        data["lexicon"].append(
            dict(
                base(key, e["label"], sid, k, status="draft"),
                headword=e["form"],
                orthographyId="thimfora-79",
                pronunciation=e.get("roman", ""),
                ipa="",
                partOfSpeech=e.get("pos", "root"),
                senses=[
                    dict(
                        id=key + ".s",
                        definition=e["meaning"],
                        status="draft",
                        citations=[dict(sourceId=sid, locator=k)],
                    )
                ],
                variants=[],
                etymology=e.get("origin", "Inherited"),
                exampleIds=[],
                audioLinks=[],
            )
        )
    state = language.initial()
    language.append_revision(state, data, "Francis Bacon · The Advancement of Learning · literary revision")
    return state


def run():
    from tools.translation_policy import validate_edition

    folder = CACHE / "proofing" if "--preview" in sys.argv else WORK
    units = json.load(gzip.open(folder / "ledger.json.gz"))["units"]
    validate_edition(units, json.load(gzip.open(folder / "used-vocabulary.json.gz")))
    metrics = {}
    with ProcessPoolExecutor(8, initializer=setup) as pool:
        for j, m in enumerate(pool.map(layout.measure, layout.batches(units))):
            metrics.update(m)
            if not j % 25:
                print("Measured", len(metrics), "of", len(units), flush=True)
    setup()
    available = int(layout.proto["pages"][0]["frames"][0]["height"]) / 1e6
    bad = [u["id"] for u in units if max(v[2] for v in metrics[u["id"]]) > available - 2]
    if bad:
        print("Overset", bad)
    groups = layout.make_plan(units, metrics)
    print(len(groups) * 2, "native pages", flush=True)
    if "--measure" in sys.argv or "--preview" in sys.argv:
        return
    missing = {k for u in units for k in u["keys"]} - json.load(
        gzip.open(folder / "used-vocabulary.json.gz")
    ).keys()
    if missing:
        raise ValueError(missing)
    publish(
        units,
        groups,
        metrics,
        layout.proto,
        layout.session,
        layout.fill,
        layout.frames,
        book=BOOK,
        work=WORK,
        cache=CACHE,
        title=TITLE,
        source_sha=HASH,
        section_samples={r["chapter"] for r in units},
        book_language=language_state(),
        id_prefix="bac",
    )


if __name__ == "__main__":
    run()
