"""Measure mathematical prose in the native compositor and assemble its facing spreads."""

from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path

from PySide6.QtWidgets import QApplication
from tools.compose_historical_book import body
from tools.riemann_source import BOOK, WORK, TITLE, ROOT, CACHE
from vayrshemon.file_api import FileSession
from vayrshemon import page_numbering, reading
from vayrshemon.typesetting import Composition, frame_rect
from vayrshemon.numbering_contracts import new_document_defaults
from vayrshemon.session import SCALE

FIELDS = ("text", "text", "gloss", "source")
LABELS = ("Vayrshemon", "Transliteration 7", "Construction gloss", "Supplied English")
NATIVE = BOOK / (BOOK.name + ".vay")
METRICS = CACHE / "metrics"


def write(p, v):
    p.write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


def stamp(v):
    return sha256(json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def setup():
    global app, session, proto, fonts, literal, metrics_signature
    app = QApplication.instance() or QApplication([])
    session = FileSession(ROOT, source_fonts=False, recovery=False)
    session.remember = lambda *a, **kw: None
    session.log.emit = lambda *a, **kw: None
    session.open(ROOT / "Saves/Archive/Black on white.vay", advance_revision=False)
    page_numbering.ensure_fonts(session)
    from vayrshemon import language

    proto = session.capture()
    proto.update(
        documentId="document.riemann.characters", title=TITLE, revision=0, language=language.initial()
    )
    proto["pageNumbering"] = new_document_defaults()
    cfg = next(v for v in proto["typesetting"]["frames"].values() if v["enabled"])
    for p in proto["pages"]:
        for f in p["frames"]:
            proto["typesetting"]["frames"][f["frameId"]] = deepcopy(cfg)
            f["content"]["document"]["documentId"] = proto["documentId"]
    for profile in proto["typesetting"]["profiles"]:
        profile.update(emergency=True, revision=profile["revision"] + 1)
    fonts = [
        session.fonts.faces["font:" + reading.SCRIPT_SHA + ":0"],
        *[reading.font(session, "transliteration")] * 3,
    ]
    literal = next(
        session.fonts.faces[f["fontId"]]
        for f in proto["fontSources"]
        if Path(f["path"]).name.lower() == "times.ttf"
    )
    engine = session.fingerprint()
    inputs = [
        Path(__file__),
        ROOT / "tools/compose_historical_book.py",
        ROOT / "Saves/Archive/Black on white.vay",
        ROOT / "vayrshemon/typesetting.py",
    ]
    metrics_signature = stamp(
        [
            engine.get("qt"),
            engine.get("pyside"),
            [f.sha256 for f in [*fonts, literal]],
            [sha256(p.read_bytes()).hexdigest() for p in inputs],
        ]
    )


def frames(pages_):
    return [f for p in pages_ for f in sorted(p["frames"], key=lambda f: int(f["x"]))]


def fill(rows, margins=None):
    state = dict(proto, pages=deepcopy(proto["pages"]))
    for c, f in enumerate(frames(state["pages"])):
        body(
            f,
            [r[FIELDS[c]] for r in rows],
            fonts[c],
            literal,
            c,
            tracking=[r.get("tracking", [0] * 4)[c] for r in rows],
        )
        f["name"] = LABELS[c]
        if margins:
            for i, m in enumerate(margins):
                f["content"]["paragraphs"][i]["before"] = m[c]
    return state


def measure(rows):
    contents = [[r[k] for k in ("id", "text", "gloss", "source")] for r in rows]
    cache = METRICS / (stamp([metrics_signature, contents]) + ".json")
    if cache.exists():
        return json.loads(cache.read_bytes())
    for step in range(9):
        state = fill(rows)
        session._restore(state)
        session._state = state
        session.invalidate_composition()
        comp = Composition(session, line_metrics=True)
        result = {r["id"]: [] for r in rows}
        retry = False
        steps = (0, -0.10, 0.15, -0.25, 0.35, -0.45, 0.55, -0.65, -0.85)
        for c, f in enumerate(frames(state["pages"])):
            rect = frame_rect(f)
            story = comp.stories[f["frameId"]]
            assert len(story["paragraphs"]) == len(rows)
            for j, (r, para) in enumerate(zip(rows, story["paragraphs"])):
                lines = para["lines"]
                assert lines
                width = max(line["nativeX"] + line["width"] - rect.width() for line in lines)
                if width > 1:
                    if step + 1 == len(steps):
                        raise ValueError((r["id"], FIELDS[c], width, r[FIELDS[c]]))
                    r.setdefault("tracking", [0] * 4)[c] = steps[step + 1]
                    retry = True
                asc = lines[0]["ascent"] / SCALE
                height = sum(l["height"] for l in lines) / SCALE
                bottom = (
                    sum(l["height"] for l in lines[:-1]) + lines[-1]["ascent"] + lines[-1]["descent"]
                ) / SCALE
                result[r["id"]].append([asc, height, bottom, max(0, width), r.get("tracking", [0] * 4)[c]])
        if not retry:
            break
    temp = cache.with_suffix(".tmp")
    temp.write_text(json.dumps(result, separators=(",", ":")), encoding="utf8")
    temp.replace(cache)
    return result


def ledger():
    with gzip.open(WORK / "ledger.json.gz", "rt", encoding="utf8") as file:
        return json.load(file)["units"]


def batches(units):
    return [
        [{k: r[k] for k in ("id", "source", "gloss", "text")} for r in units[a : a + 28]]
        for a in range(0, len(units), 28)
    ]


def make_plan(units, metrics, forced_starts=()):
    available = int(proto["pages"][0]["frames"][0]["height"]) / 1e6
    groups = []
    group = []
    offset = [0] * 4
    for i, r in enumerate(units):
        m = metrics[r["id"]]
        if group and (i in forced_starts or r["chapter"] != units[group[-1][0]]["chapter"]):
            groups.append(group)
            group = []
            offset = [0] * 4

        def losses():
            baseline = max(o + 1 + a[0] for o, a in zip(offset, m))
            before = [baseline - o - v[0] for o, v in zip(offset, m)]
            bottom = max(o + b + v[2] for o, b, v in zip(offset, before, m))
            return before, bottom

        before, bottom = losses()
        if bottom > available - 0.5 and group:
            groups.append(group)
            group = []
            offset = [0] * 4
            before, bottom = losses()
        if bottom > available - 0.5:
            raise ValueError(("overset", r["id"], bottom, available, r["source"]))
        offset = [o + b + v[1] + 24 for o, b, v in zip(offset, before, m)]
        r["tracking"] = [v[4] for v in m]
        group.append((i, before))
    if group:
        groups.append(group)
    return groups


def main(workers=12, only=False):
    units = ledger()
    METRICS.mkdir(parents=True, exist_ok=True)
    metrics = {}
    tasks = batches(units)
    with ProcessPoolExecutor(max_workers=workers, initializer=setup) as pool:
        for j, result in enumerate(pool.map(measure, tasks, chunksize=1)):
            metrics.update(result)
            if j % 150 == 0:
                print("Measured", len(metrics), "of", len(units), "aligned rows", flush=True)
    setup()
    groups = make_plan(units, metrics)
    print("Planned", 2 * len(groups), "pages", flush=True)
    if only:
        return
    groups = contents(units, groups, metrics)
    assemble(units, groups, metrics)


def contents(units, groups, metrics):
    from tools.unta_language import quantity
    from tools.riemann_source import inventory

    rows = inventory()
    toc = [
        (i, rows[u["sourceParagraph"]]["number"])
        for i, u in enumerate(units)
        if u["kind"] == "Contentsentry"
    ]

    def positions():
        return {
            rows[units[i]["sourceParagraph"]]["number"]: j * 2 + 1
            for j, group in enumerate(groups)
            for i, _ in group
            if units[i]["kind"] == "Heading1"
        }

    originals = {i: {k: units[i][k] for k in set(FIELDS)} for i, _ in toc}
    # Native source and receiving book labels use the book's own recorded
    # vocabulary. A line separator leaves each contents entry a single block.
    with gzip.open(WORK / "compiled-language.json.gz", "rt", encoding="utf8") as file:
        lex = json.load(file)
    source_label = lex["math_source"]["form"]
    edition_label = (
        lex["this"]["form"] + " " + lex["book"]["form"] if "book" in lex else lex["this"]["form"]
    )
    # A changed reference can wrap a title differently and move the cited
    # page backwards again. Keep contents breaks once established. With at
    # most one break per entry the iteration has a finite bound.
    forced_starts = set()
    for _ in range(len(toc) + 3):
        openings = positions()
        for i, n in toc:
            page = openings[n]
            native = quantity(page, notation="digits")["form"]
            u = units[i]
            u.update(originals[i])
            u.pop("tracking", None)
            original_page = rows[u["sourceParagraph"]]["sourceFolio"]
            srcnum = quantity(original_page, notation="digits")["form"]
            u["source"] = (
                u["source"].rsplit("\t", 1)[0] + f"\u2028Source {original_page}   ·   Edition {page}"
            )
            u["gloss"] = (
                u["gloss"].rsplit(", · ", 1)[0] + f"\u2028source {original_page}   ·   this book {page}"
            )
            assert u["text"].endswith(", " + srcnum)
            u["text"] = (
                u["text"][: -len(", " + srcnum)]
                + "\u2028"
                + source_label
                + " "
                + srcnum
                + "   ·   "
                + edition_label
                + " "
                + native
            )
        for block in batches([units[i] for i, n in toc]):
            metrics.update(measure(block))
        groups = make_plan(units, metrics, forced_starts)
        if positions() == openings:
            write(
                WORK / "contents-folios.json",
                dict(
                    convention="The second line of each entry identifies the source folio and the opening left page of this edition.",
                    nativeLabels=[source_label, edition_label],
                    entries=[
                        dict(
                            chapter=n,
                            entry=units[i]["id"],
                            sourcePage=rows[units[i]["sourceParagraph"]]["sourceFolio"],
                            nativePage=openings[n],
                        )
                        for i, n in toc
                    ],
                ),
            )
            return groups
        forced_starts.update(group[0][0] for group in groups if units[group[0][0]]["chapter"] == "Contents")
    raise RuntimeError("Chapter folios did not converge")


def assemble(units, groups, metrics):
    # Stage the ordered page stream to disk. A monograph of this size need not
    # keep the expanded JSON, all live native frames and its gzip in memory together.
    from tools.riemann_pack import publish

    publish(units, groups, metrics, proto, session, fill, frames)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--measure", action="store_true")
    a = p.parse_args()
    main(a.workers, a.measure)
