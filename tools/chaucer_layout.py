"""Compose and reopen the four aligned columns with the established book compositor."""

from tools.chaucer_source import *
from tools.translation_policy import validate_edition
from tools import riemann_layout as layout
from tools.riemann_pack import publish
from concurrent.futures import ProcessPoolExecutor
from vayrshemon import language
from vayrshemon.archive_language import base
import os


def setup():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from copy import deepcopy
    from vayrshemon import reading, page_numbering

    layout.app = layout.QApplication.instance() or layout.QApplication([])
    session = layout.session = layout.FileSession(ROOT, source_fonts=False, recovery=False)
    session.remember = lambda *a, **kw: None
    session.log.emit = lambda *a, **kw: None
    template = ROOT / "data/book-fonts/four-column.json"
    digest = layout.book_fonts.open_template(session).sha256
    page_numbering.ensure_fonts(session)
    proto = layout.proto = session.capture()
    proto.update(revision=0, language=language.initial(), pageNumbering=layout.new_document_defaults())
    cfg = next(c for c in proto["typesetting"]["frames"].values() if c["enabled"])
    for f in layout.frames(proto["pages"]):
        proto["typesetting"]["frames"][f["frameId"]] = deepcopy(cfg)
    for p in proto["typesetting"]["profiles"]:
        p.update(emergency=True, revision=p["revision"] + 1)
    layout.fonts = [session.fonts.faces["font:" + reading.SCRIPT_SHA + ":0"]] + [
        reading.font(session, "transliteration")
    ] * 3
    layout.literal = session.fonts.faces["font:" + digest + ":0"]
    layout.metrics_signature = layout.stamp(
        [
            digest,
            session.fingerprint()["qt"],
            [f.sha256 for f in layout.fonts],
            hashlib.sha256(template.read_bytes()).hexdigest(),
            hashlib.sha256(Path(layout.__file__).read_bytes()).hexdigest(),
        ]
    )
    layout.METRICS = CACHE / "metrics"
    layout.METRICS.mkdir(exist_ok=True)
    layout.proto.update(documentId="document.chaucer.tales", title=TITLE)
    for f in layout.frames(layout.proto["pages"]):
        f["content"]["document"]["documentId"] = layout.proto["documentId"]


def lang_state(lex):
    data = language.empty_data()
    parent = read(ROOT / "Saves/Archive/Shakespeare Project 0.13/current-snapshot.json")["snapshot"][
        "language"
    ]
    for field in ("orthographies", "transliterations", "numberConventions", "inputLayouts"):
        data[field] = parent[field]
    sid = "chaucer.tales"
    data["sources"] = parent["sources"] + [
        dict(
            base(sid, "Geoffrey Chaucer · " + TITLE, None, "", status="draft"),
            kind="other",
            path=SOURCE.relative_to(ROOT).as_posix(),
            sha256=HASH,
        )
    ]
    for k, e in lex.items():
        key = "ct.lex." + k
        data["lexicon"].append(
            dict(
                base(key, e["label"], sid, k, status="draft"),
                headword=e["form"],
                orthographyId="thimfora-79",
                pronunciation=e["roman"],
                ipa="",
                partOfSpeech=e["pos"],
                senses=[
                    dict(
                        id=key + ".s",
                        definition=e.get("meaning") or e["label"],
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
    language.append_revision(state, data, "Geoffrey Chaucer · " + TITLE)
    return state


def measure(task):
    try:
        return layout.measure(task)
    except ValueError as exc:
        if len(task) == 1:
            return {"problem" + task[0]["id"]: str(exc)}
        n = len(task) // 2
        return {**measure(task[:n]), **measure(task[n:])}


def run():
    if "preview" in sys.argv:
        d = read(CACHE / "debug.json.gz")
        units = d["units"]
        lex = d["lex"]
        lex["kjv_jesus_matthew"]["label"] = "Jesus"
    else:
        units = read(WORK / "ledger.json.gz")["units"]
        lex = read(WORK / "used-vocabulary.json.gz")
    validate_edition(units, lex)
    metrics = {}
    with ProcessPoolExecutor(10, initializer=setup) as pool:
        for j, m in enumerate(pool.map(measure, layout.batches(units))):
            metrics.update(m)
            if not j % 100:
                print("Measured", len(metrics), flush=True)
    problems = {k: v for k, v in metrics.items() if k.startswith("problem")}
    if problems:
        save(CACHE / "width.json", problems)
        raise ValueError((len(problems), list(problems.items())[:2]))
    setup()
    forced = [j for j, u in enumerate(units) if u["sourceLine"] in set(START) - {6447, 16145, 17935}]
    groups = layout.make_plan(units, metrics, forced)
    print("Planned", len(groups) * 2, "pages", flush=True)
    if "preview" in sys.argv:
        return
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
        section_samples={u["chapter"] for u in units},
        book_language=lang_state(lex),
        id_prefix="ct",
    )


if __name__ == "__main__":
    run()
