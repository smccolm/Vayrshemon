"""Publish and reread the large native edition with bounded serialization memory."""

import base64
import gzip
from hashlib import sha256
import json
import zlib
from tools.riemann_source import ROOT, CACHE, WORK, SOURCE, SOURCE_SHA, BOOK, TITLE
from tools.compose_historical_book import texts
from tools.dampier_completion_audit import state_chunks
from vayrshemon import language, saved_preview, pages
from vayrshemon.archive_language import base
from vayrshemon.native_storage import MAX_EXPANDED_BYTES, MAX_COMPRESSED_BYTES, MAX_FILE_BYTES
from vayrshemon.json_stream import write_atomic
from vayrshemon.typesetting import Composition, frame_rect


def encode(v, sort=False):
    return json.dumps(v, ensure_ascii=True, sort_keys=sort, separators=(",", ":"), allow_nan=False).encode(
        "ascii"
    )


def lang_state():
    source = "riemann.monograph"
    with gzip.open(WORK / "compiled-language.json.gz", "rt", encoding="utf8") as f:
        lex = json.load(f)
    additions = json.loads((WORK / "dictionary-additions.json").read_bytes())["entries"]
    parent = json.loads(
        (ROOT / "Saves/Archive/Shakespeare Project 0.13/current-snapshot.json").read_bytes()
    )["snapshot"]["language"]
    data = language.empty_data()
    data["sources"] = parent["sources"] + [
        dict(
            base(source, TITLE, None, "", status="draft"),
            kind="other",
            path=SOURCE.relative_to(ROOT).as_posix(),
            sha256=SOURCE_SHA,
        )
    ]
    for k in ("orthographies", "transliterations", "numberConventions", "inputLayouts"):
        data[k] = parent[k]
    for k, inherited in lex.items():
        e = additions.get(k, inherited)
        label = e["label"]
        eid = "riemann.lex." + k
        loc = ", ".join(e.get("sourceUnits", [])) or k
        data["lexicon"].append(
            dict(
                base(eid, label, source, loc, status="draft"),
                headword=e["form"],
                orthographyId="thimfora-79",
                pronunciation=e.get("roman", ""),
                ipa="",
                partOfSpeech=e.get("pos", "root"),
                senses=[
                    dict(
                        id=eid + ".s",
                        definition=e["meaning"],
                        status="draft",
                        citations=[dict(sourceId=source, locator=loc)],
                    )
                ],
                variants=[],
                etymology=e.get("origin", "Inherited"),
                exampleIds=[],
                audioLinks=[],
            )
        )
    grammar = json.loads((ROOT / "data/language/mathematical-prose/grammar.json").read_bytes())
    for k, e in grammar["rules"].items():
        data["grammar"].append(
            dict(
                base("riemann.rule." + k, e["label"], source, e["witness"], status="draft"),
                topic="construction",
                statement=e["rule"],
                morphologyIds=[],
                exampleIds=[],
                alternatives=[],
            )
        )
    state = language.initial()
    language.append_revision(
        state, data, "Mathematical prose · Dirichlet characters and abelian number fields"
    )
    return state


def verify_column_stream(path, units, groups):
    # Scan the exact pages array and continue through the trailer so that CRC, length
    # and digest are all checked by the native stream reader.
    container = json.loads(path.read_bytes())
    dec = json.JSONDecoder()
    chunks = iter(state_chunks(container.pop("stateEncoding")))
    buf = ""
    marker = '"pages":[{"pageId":'
    for ch in chunks:
        buf += ch
        if marker in buf:
            buf = buf.split('"pages":[', 1)[1]
            break
        buf = buf[-len(marker) :]
    actual = 0
    for group in groups:
        for side in (0, 1):
            while True:
                try:
                    page, used = dec.raw_decode(buf)
                    break
                except json.JSONDecodeError:
                    buf += next(chunks)
            actual += 1
            buf = buf[used:]
            if not buf:
                buf = next(chunks)
            if buf.startswith(","):
                buf = buf[1:]
            fields = ("text", "text") if side == 0 else ("gloss", "source")
            for f, field in zip(sorted(page["frames"], key=lambda f: int(f["x"])), fields):
                assert texts(f) == [units[i][field] for i, _ in group], (actual, field)
        if actual % 5000 == 0:
            print("Compared four saved columns through page", actual, flush=True)
    assert buf.startswith("]") and actual == 2 * len(groups)
    for ch in chunks:
        pass
    return actual


def publish(units, groups, metrics, proto, session, fill, frames, *,
            book=BOOK, work=WORK, cache=CACHE, title=TITLE, source_sha=SOURCE_SHA,
            section_samples=None, book_language=None, id_prefix="rh"):
    if len(groups) * 2 > 32768:
        raise ValueError("Native page limit")
    stage = cache / (id_prefix+"-full.vay")
    native = book / (book.name + ".vay")
    previous = None
    if native.exists():
        receipt = json.loads((work / "layout-validation.json").read_bytes())
        previous = sha256(native.read_bytes()).hexdigest()
        if previous != receipt.get("sha256") or receipt.get("sourceSha256") != source_sha:
            raise ValueError("The native edition contains changes outside the last verified build")
    proofdir = work / "Proofs"
    proofdir.mkdir(exist_ok=True)
    streams = [cache / "pages-wire.tmp", cache / "pages-canonical.tmp"]
    configs = {}
    index = []
    preview = None
    tests = {0, 1, len(groups) - 1}
    selected = {
        "Contents",
        "Chapter 1",
        "Chapter 2",
        "Chapter 45",
        "Chapter 149",
        "Chapter 298",
        "Chapter 299",
    }
    tests.update(next(j for j, g in enumerate(groups) if units[g[0][0]]["chapter"] == s)
                 for s in (selected if section_samples is None else section_samples))
    checked = []
    sampled_error = 0.0
    if book_language is None:
        book_language = lang_state()
    docid = proto["documentId"]
    with streams[0].open("wb") as wire, streams[1].open("wb") as canonical:
        for j, g in enumerate(groups):
            left = j * 2 + 1
            rows = [units[i] for i, _ in g]
            # The language belongs to the whole book. Only a tiny opening
            # language state is needed for local geometry and page painting.
            state = fill(rows, [margin for i, margin in g])
            pp = state["pages"]
            ff = frames(pp)
            for c, f in enumerate(ff):
                old = f["frameId"]
                new = f"frame.{id_prefix}.{left + c // 2}.{c % 2}"
                configs[new] = proto["typesetting"]["frames"][old]
                f["frameId"] = new
                f["content"]["document"]["documentId"] = docid
            for side, p in enumerate(pp):
                num = left + side
                p.update(
                    pageId=f"page.{id_prefix}.{num}",
                    name=f"{rows[0]['chapter']} · {rows[0]['reference']} – {rows[-1]['reference']}",
                )
                if num > 1:
                    wire.write(b",")
                    canonical.write(b",")
                wire.write(encode(p))
                canonical.write(encode(p, True))
            index.append(dict(leftPage=left, rightPage=left + 1, unitIds=[r["id"] for r in rows]))
            if j in tests:
                sample = dict(
                    state,
                    activeFrameId=ff[0]["frameId"],
                    typesetting=dict(
                        proto["typesetting"], frames={f["frameId"]: configs[f["frameId"]] for f in ff}
                    ),
                )
                session._restore(sample)
                session._state = session.capture()
                session.invalidate_composition()
                comp = Composition(session, line_metrics=True)
                colstarts = []
                for f in ff:
                    rect = frame_rect(f)
                    pars = comp.stories[f["frameId"]]["paragraphs"]
                    first = {p["blockId"]: None for p in pars}
                    for line in comp.lines:
                        if line["frameId"] != f["frameId"]:
                            continue
                        x, y, w, h = line["advanceBounds"]
                        assert x + w <= rect.right() + 1.001 and y + h <= rect.bottom() + 0.08, (
                            left,
                            x,
                            y,
                            w,
                            h,
                        )
                        if first[line["blockId"]] is None:
                            first[line["blockId"]] = line["baseline"]
                    colstarts.append(list(first.values()))
                err = max(max(r) - min(r) for r in zip(*colstarts)) / (96 / 72)
                if err > 0.04:
                    raise ValueError(("saved baseline", left, err))
                sampled_error = max(sampled_error, err)
                if not preview:
                    preview = saved_preview.create(session, session.capture(), "two")
                for side, p in enumerate(pp):
                    # Render page proofs of these paired columns. Folios are checked
                    # on the reopened whole book so numbering has its true offset.
                    proof = proofdir / f"page-{left + side:05}.png"
                    staged_proof = (
                        cache
                        / f"proof-{left + side:05}-{p['frames'][0]['content']['document']['stories'][0]['blocks'][0]['blockId']}.png"
                    )
                    pages.render(
                        session,
                        page_id=p["pageId"],
                        path=staged_proof,
                        mode="mono",
                        page_mode="two",
                        dpi=72,
                    )
                    staged_proof.replace(proof)
                    checked.append(left + side)
            if j % 1500 == 0:
                print("Packed spread", j + 1, "of", len(groups), flush=True)
    core = dict(
        proto,
        language=book_language,
        activeFrameId=f"frame.{id_prefix}.1.0",
        typesetting=dict(proto["typesetting"], frames=configs),
    )

    def stream(sorted_keys):
        yield b"{"
        for j, k in enumerate(sorted(core) if sorted_keys else core):
            if j:
                yield b","
            yield encode(k) + b":"
            if k == "pages":
                yield b"["
                with streams[int(sorted_keys)].open("rb") as f:
                    while part := f.read(4 * 1024 * 1024):
                        yield part
                yield b"]"
            else:
                yield encode(core[k], sorted_keys)
        yield b"}"

    statehash = sha256()
    for piece in stream(True):
        statehash.update(piece)
    preview["stateSha256"] = statehash.hexdigest()
    preview["revision"] = core["revision"]
    compressed = bytearray()
    crc = sha256()
    nbytes = 0
    zipper = zlib.compressobj(4)
    for piece in stream(False):
        crc.update(piece)
        nbytes += len(piece)
        compressed.extend(zipper.compress(piece))
    compressed.extend(zipper.flush())
    if nbytes > MAX_EXPANDED_BYTES or len(compressed) > MAX_COMPRESSED_BYTES:
        raise ValueError(("Storage limit", nbytes, len(compressed)))
    wire = dict(
        shellPreview=preview,
        format="vayrshemon.document",
        formatVersion="0.7.0",
        stateEncoding=dict(
            codec="zlib-json-v1",
            expandedBytes=nbytes,
            sha256=crc.hexdigest(),
            data=base64.b64encode(compressed).decode("ascii"),
        ),
        history=[],
        engine=session.fingerprint(),
    )
    del compressed
    write_atomic(stage, wire, limit=MAX_FILE_BYTES)
    del wire
    pagecount = verify_column_stream(stage, units, groups)
    digest = sha256(stage.read_bytes()).hexdigest()
    with gzip.open(work / "line-measurements.json.gz", "wt", encoding="utf8", compresslevel=4) as file:
        json.dump(metrics, file, separators=(",", ":"))
    from vayrshemon.book_fonts import receipt as font_receipt
    report = dict(
        bookFonts=font_receipt(proto),
        book=title,
        sourceSha256=source_sha,
        sha256=digest,
        pages=pagecount,
        spreads=len(groups),
        units=len(units),
        fourSavedColumnsMatch=True,
        expandedBytes=nbytes,
        measuredRows=len(metrics),
        samplePages=checked,
        maxSampleBaselineErrorPt=sampled_error,
        maxMeasuredRightExcessPx=max(c[3] for m in metrics.values() for c in m),
    )
    (work / "page-index.json").write_bytes(encode(dict(spreads=index)))
    if (sha256(native.read_bytes()).hexdigest() if native.exists() else None) != previous:
        raise RuntimeError("Concurrent native edit")
    stage.replace(native)
    (work / "layout-validation.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf8")
    for path in streams:
        path.unlink(missing_ok=True)
    print("Saved", native, pagecount, digest, flush=True)
