"""Inventory the Word text and its cached contents fields, with source offsets."""

from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TITLE = "The Riemann Hypothesis for Dirichlet Characters and Abelian Number Fields"
BOOK = ROOT / "Saves" / (TITLE + " - Four-Column Progressive Edition")
WORK = BOOK / "Working"
SOURCE = ROOT / "Inputs/Sources" / (TITLE + ".docx")
SOURCE_SHA = "21327fc2cd3454b74329ee09accd96ca29883542a4e3beead01d6a074a5c3c92"
CACHE = ROOT / ".local/riemann-parser"
MODEL = CACHE / "english-ewt-ud-2.5-191206.udpipe"
MODEL_SHA = "784bd0fa85e3d831fd02a55290d0acfd05c953159dc38cc33d52e1b28add9957"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def inventory():
    assert sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_SHA
    with ZipFile(SOURCE) as file:
        body = ET.fromstring(file.read("word/document.xml")).find(W + "body")
        assert all(el.tag in (W + "p", W + "sectPr") for el in body)
        for part in ("footnotes", "endnotes"):
            assert not ET.fromstring(file.read("word/" + part + ".xml")).findall(".//" + W + "t")
    rows = []
    titles, toc = {}, {}
    chapter = 0
    for i, p in enumerate(body.findall(W + "p")):
        style = p.find(W + "pPr/" + W + "pStyle")
        kind = style.get(W + "val") if style is not None else "prose"
        text = "".join(
            e.text or "" if e.tag == W + "t" else "\t"
            for run in p.iter(W + "r")
            for e in run
            if e.tag in (W + "t", W + "tab")
        )
        row = dict(p=i, kind=kind, original=text, source=text, parse=text)
        if kind == "Contentsentry":
            n = len(toc) + 1
            label, tail = text.split(". ", 1)
            title, folio = tail.rsplit("\t", 1)
            anchor = p.find(W + "hyperlink").get(W + "anchor")
            toc[n] = (label.lower(), title, anchor)
            row.update(
                source=f"{n}. {title}\t{folio}",
                parse=title,
                number=n,
                sourceFolio=int(folio),
                anchor=anchor,
            )
        elif kind == "Heading1":
            chapter += 1
            label, title = text.removeprefix("Chapter ").split(". ", 1)
            anchor = p.find(W + "bookmarkStart").get(W + "name")
            titles[chapter] = (label.lower(), title, anchor)
            row.update(parse=title, number=chapter, anchor=anchor)
        row["chapter"] = chapter
        rows.append(row)
    assert len(toc) == len(titles) == 299 and toc == titles
    assert len(rows) == 5866 and all(r["source"].strip() for r in rows)
    return rows


def setup_parser():
    global pipeline, error_type, model
    sys.path.insert(0, str(CACHE))
    from ufal.udpipe import Model, Pipeline, ProcessingError

    model = Model.load(str(MODEL))
    pipeline = Pipeline(model, "tokenizer=ranges", "", "", "conllu")
    error_type = ProcessingError


def parse(row):
    e = error_type()
    output = pipeline.process(row["parse"], e)
    if e.occurred():
        raise RuntimeError(e.message)
    sentences = []
    for block in output.strip().split("\n\n"):
        words = []
        for line in block.splitlines():
            if line.startswith("#"):
                continue
            i, word, lemma, pos, tag, features, head, rel, _, misc = line.split("\t")
            if not i.isdigit():
                raise ValueError(line)
            start, end = map(int, re.search(r"TokenRange=(\d+):(\d+)", misc).groups())
            assert row["parse"][start:end] == word, (row["p"], line)
            words.append([word, lemma, pos, tag, int(head), rel, start, end])
        if words:
            sentences.append(words)
    return sentences


def parse_all():
    rows = inventory()
    assert sha256(MODEL.read_bytes()).hexdigest() == MODEL_SHA
    WORK.mkdir(parents=True, exist_ok=True)
    target = WORK / "source-syntax.jsonl.gz"
    with (
        ProcessPoolExecutor(max_workers=12, initializer=setup_parser) as pool,
        gzip.open(target.with_suffix(".tmp"), "wt", encoding="utf8", compresslevel=3) as out,
    ):
        for i, res in enumerate(pool.map(parse, rows, chunksize=5)):
            out.write(json.dumps(res, ensure_ascii=False, separators=(",", ":")) + "\n")
            if i % 1000 == 0:
                print(i, flush=True)
    target.with_suffix(".tmp").replace(target)


if __name__ == "__main__":
    parse_all()
