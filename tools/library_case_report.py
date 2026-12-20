"""Check published deltas against their baselines and index the review for the library."""

import os
import re
import sys
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote

from tools.library_capitalization import (
    KEYS,
    PAIRS,
    REVIEW,
    ROOT,
    STAGE,
    SV,
    amendments,
    baseline,
    correct,
    dump,
    folders,
    install,
    ledgers,
    load,
    names,
    old,
    ordered_hash,
    sha,
    stage,
)

ROMAN = load(ROOT / "data/language/archaic-kjv-285/orthography.json")["romanBySlot"]


def spell(word):
    return "".join(ROMAN.get(s, s) for s in word)


def ref(p):
    return p.relative_to(ROOT).as_posix()


def pair(k):
    review = load(REVIEW / (k + ".json.gz"))
    p, q = folders(k)
    ledger_list = ledgers(k)
    files = review["progressive"] + review.get("print", {}).get("files", [])
    for f in files:
        path = SV / f["path"]
        assert sha(path) == f["after"] and sha(old(path)) == f["before"], path
    v = next(p.glob("*.vay"))
    title = p.name.split(" - Four-Column")[0]
    if k == "bible":
        title = "King James Bible"
    record = dict(
        title=title,
        totals=review["totals"],
        progressive=dict(
            path=ref(v),
            sha256=sha(v),
            pages=review["layout"]["pages"],
            alignedUnits=review["layout"]["publishedUnits"],
            measuredFrames=review["layout"]["remeasuredFrames"],
        ),
        prior=ref(old(v)),
        deltas=ref(REVIEW / (k + ".json.gz")),
        sourceAndAnalysesUnchanged=True,
        unitOrderUnchanged=True,
        characterOffsetsWithinUnitsPreserved=True,
        saveReopenIdentical=True,
    )
    if q:
        letter = next(q.glob("*.vay"))
        pdf = next(q.glob("*.pdf"))
        declared = load(q / "edition-manifest.json")
        assert declared["nativeSha256"] == sha(letter)
        assert declared.get("pdfSha256", declared.get("printSha256")) == sha(pdf)
        proof = load(STAGE / "proofs" / (k + ".json"))
        assert proof["pdfSha256"] == sha(pdf)
        proof["changedPages"] = len(review["print"]["changedPages"])
        proof["path"] = ref(pdf)
        record.update(
            letter=dict(
                path=ref(letter),
                sha256=sha(letter),
                pages=review["print"]["nativePages"],
                matchingRecords=review["print"]["verifiedRecords"],
                measurements=review["print"]["measurements"],
            ),
            duplex=proof,
        )
    changes = {(x["work"], x["id"]): x for x in review["changes"]}
    first = []
    count = 0
    subtotals = Counter()
    proper = names(k)
    for slug, path in ledger_list:
        base = load(old(path))
        active = load(path)
        before = base.pop("units")
        after = active.pop("units")
        assert base == active
        prev = ""
        for a, b in zip(before, after, strict=True):
            count += 1
            assert dict(a, text=b["text"], gloss=b["gloss"]) == b
            assert len(a["gloss"]) == len(b["gloss"]) and a["gloss"].lower() == b["gloss"].lower()
            assert all(i == j or PAIRS.get(i) == j for i, j in zip(a["text"], b["text"], strict=True))
            c = Counter()
            expect = correct(k, a, prev, proper, c)
            prev = b["text"]
            assert expect == (b["text"], b["gloss"]), (slug, a["id"])
            subtotals.update(c)
            if a == b:
                continue
            change = changes.pop((slug, a["id"]))
            assert amendments(a["text"], b["text"]) == change["native"]
            assert amendments(a["gloss"], b["gloss"]) == change["gloss"]
            for field, col in [("native", "text"), ("gloss", "gloss")]:
                if not change[field]:
                    continue
                idx = change[field][0][0]
                words = []
                for row in [a, b]:
                    t = row[col]
                    i = next((m[0] for m in re.finditer(r"\S+", t) if m.start() <= idx < m.end()), None)
                    assert i
                    words.append(spell(i) if field == "native" else i)
                if (
                    sum(x["column"] == field for x in first) < 5
                    and words[0] != words[1]
                    and words[0] not in [x["was"] for x in first]
                ):
                    first.append(
                        dict(
                            column=field,
                            ref=slug + "/" + a["id"] if k == "shakespeare" else a["id"],
                            was=words[0],
                            now=words[1],
                        )
                    )
    assert count == review["totals"]["passages"] and not changes
    for key, value in subtotals.items():
        assert value == review["totals"][key], (k, key)
    record["examples"] = first
    if "authorEdits" in review:
        record["authorEdits"] = review["authorEdits"]
    # Baseline proof receipts describe the earlier impression. Keep their claims
    # separate from this check, and update the publication pointers used by builders.
    updates = {}

    def change(path, mutate):
        if not path.exists():
            return
        data = load(baseline(path))
        mutate(data)
        dump(stage(path), data)
        updates[path] = sha(baseline(path))

    def layout(data):
        for f in files:
            for key in ("sha256", "nativeSha256", "releasedNativeSha256", "ledgerSha256"):
                if data.get(key) == f["before"]:
                    data[key] = f["after"]
        data["capitalizationReview"] = record["deltas"]
        if "expandedBytes" in data:
            data["expandedBytes"] = load(v)["stateEncoding"]["expandedBytes"]

    for file in (
        "Working/layout-validation.json",
        "Working/completion-report.json",
        "Working/Editorial review/passage-comparison-summary.json",
    ):
        change(p / file, layout)
    if k == "bible":
        ordered = ordered_hash({u["id"]: u["text"] for u in after})
        assert declared["commonOrderedVerseTextSha256"] == ordered

        def bible_manifest(data):
            layout(data)
            data.update(previousImpressionSha256=sha(old(v)), commonNativeVerseTextSha256=ordered)

        change(p / "edition-manifest.json", bible_manifest)
        change(p / "combined-validation.json", layout)
        for folder in (p, q):

            def bible_seal(data):
                data.update(
                    previousImpressionSha256=data["nativeSha256"],
                    nativeSha256=sha(next(folder.glob("*.vay"))),
                )
                for file, prior in data["files"].items():
                    file_path = folder / file
                    assert sha(baseline(file_path)) == prior, (file_path, prior)
                    data["files"][file] = sha(stage(file_path) if file_path in updates else file_path)

            change(folder / "FROZEN.json", bible_seal)
    if k == "shakespeare":

        def collection(data):
            layout(data)
            data.update(
                priorNativeSha256=sha(old(v)),
                sealedOrderReference=ref(old(letter)),
                verifiedAgainstIssuedPages=False,
                verification=dict(
                    reopened=True,
                    archivedWorks=42,
                    caseOnly=True,
                    activeLedgers=ref(p / "Working/Ledgers"),
                ),
            )
            for row, (slug, path) in zip(data["works"], ledger_list, strict=True):
                row.update(capitalizationLedger=ref(path), ledgerSha256=sha(path))

        change(p / "edition-manifest.json", collection)

        def seal(data):
            data.update(
                status="Capitalization revision of the author-sealed edition",
                previousImpressionSha256=sha(old(letter)),
                nativeSha256=sha(letter),
                pdfSha256=sha(pdf),
            )

        change(q / "FROZEN.json", seal)
    prior = {}
    last = REVIEW / (k + "-publication.json")
    if last.exists():
        prior = {SV / r["path"]: r["after"] for r in load(last).get("metadata", [])}
    record["metadata"] = [
        dict(path=str(x.relative_to(SV)), before=updates[x], after=sha(stage(x))) for x in updates
    ]
    install(updates, updates, prior)
    dump(last, record)
    print(
        k,
        count,
        record["totals"].get("nativeInitials", 0),
        record["totals"]["glossSlotsChanged"],
        "verified",
        flush=True,
    )


def link(path, label):
    href = quote(Path(os.path.relpath(ROOT / path, REVIEW)).as_posix(), safe="/.-")
    return '<a href="' + href + '">' + escape(label) + "</a>"


def collection_counts(k):
    if k not in ("shakespeare", "bible"):
        return ""
    rows = load(REVIEW / (k + ".json.gz"))["sections"]
    if k == "shakespeare":
        from tools.shakespeare_collected import sources

        titles = {item["slug"]: item["title"] for item in sources()}
    else:
        section_list = load(folders(k)[1] / "book-index.json")
        titles = {f"{r['number']:02d}": r["name"] for r in section_list}
    assert set(titles) == set(rows)
    out = [
        "<table><thead><tr><th>Work</th><th>Passages</th><th>Native initials</th><th>Gloss terms</th></tr></thead><tbody>"
    ]
    for key, name in titles.items():
        item = rows[key]
        out.append(
            f"<tr><th>{escape(name)}</th><td>{item['passages']:,}</td><td>{item.get('nativeInitials', 0):,}</td><td>{item['glossSlotsChanged']:,}</td></tr>"
        )
    return "".join(out) + "</tbody></table>"


def index():
    allbooks = {k: load(REVIEW / (k + "-publication.json")) for k in KEYS}
    totals = Counter()
    published = Counter()
    lines = []
    details = []
    for k, b in allbooks.items():
        p = b["progressive"]
        totals.update(b["totals"])
        total = Counter(
            {name: b["totals"].get(name, 0) for name in ("glossSlotsChanged", "nativeInitials")}
        )
        total["passages"] = p["alignedUnits"]
        if k in ("galileo", "prince"):
            from tools.galileo_title_page import OMISSIONS

            changes = load(REVIEW / (k + ".json.gz"))["changes"]
            excluded = OMISSIONS if k == "galileo" else b["authorEdits"]["ledgerUnits"]
            for row in changes:
                if row["id"] in excluded:
                    # The displaced terms in these two witnesses are single-initial edits.
                    assert all(c.islower() for _, c, _ in row["gloss"])
                    total["glossSlotsChanged"] -= len(row["gloss"])
                    total["nativeInitials"] -= len(row["native"])
            if k == "prince":
                for row in b["authorEdits"]["editedBlocks"]:
                    total["glossSlotsChanged"] += len(row["gloss"])
                    total["nativeInitials"] += len(row["native"])
        b["published"] = total
        published.update(total)
        native = total.get("nativeInitials", 0)
        if "letter" in b:
            q = b["letter"]
            pdf = b["duplex"]
            outputs = link(q["path"], "Letter") + " &nbsp; " + link(pdf["path"], "PDF")
            changed = f"{pdf['changedPages']:,}"
        else:
            outputs = "No print edition"
            changed = "—"
        lines.append(
            "<tr><th>"
            + link(p["path"], b["title"])
            + "</th>"
            + f"<td>{total['passages']:,}</td><td>{native:,}</td><td>{total['glossSlotsChanged']:,}</td><td>{changed}</td><td>{outputs}</td></tr>"
        )
        examples = "".join(
            "<li><code>"
            + escape(x["ref"])
            + "</code> "
            + ("Transliteration 7" if x["column"] == "native" else "Gloss")
            + " &nbsp; "
            + escape(x["was"])
            + " → <strong>"
            + escape(x["now"])
            + "</strong></li>"
            for x in b["examples"]
        )
        details.append(
            "<details><summary>"
            + escape(b["title"])
            + "</summary><ul>"
            + examples
            + "</ul>"
            + collection_counts(k)
            + "<p>"
            + link(b["prior"], "Earlier manuscript")
            + " · "
            + link(b["deltas"], "All character changes (.json.gz)")
            + " · "
            + link(ref(REVIEW / (k + "-publication.json")), "Publication checks")
            + "</p></details>"
        )
    dump(REVIEW / "verified-publications.json", dict(totals=totals, published=published, books=allbooks))
    totals = published
    pages = sum(b.get("duplex", {}).get("changedPages", 0) for b in allbooks.values())
    lines.append(
        f"<tr><th>All editions</th><td>{totals['passages']:,}</td><td>{totals['nativeInitials']:,}</td><td>{totals['glossSlotsChanged']:,}</td><td>{pages:,}</td><td></td></tr>"
    )
    header = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Capitalization review · Vayrshemon</title><style>
body{font:17px/1.5 Georgia,serif;color:#183632;background:#faf9f4;max-width:72rem;margin:4vw auto;padding:1rem}
h1,h2{line-height:1.14;color:#124740}h1{font-size:2.45rem}p{max-width:82ch}a{color:#096254;text-underline-offset:3px}
table{border-collapse:collapse;width:100%;font:15px/1.35 system-ui,sans-serif;font-variant-numeric:tabular-nums}
th,td{padding:.75rem;text-align:right;border-bottom:1px solid #ccd9d3}th:first-child,td:last-child,th:last-child{text-align:left}
thead{background:#194c43;color:white}td:last-child{white-space:nowrap}summary{font-weight:bold;cursor:pointer}
details{border-bottom:1px solid #ccd9d3;padding:.8rem 0}code{font-size:.85em;color:#54685d}
</style><body><h1>Capitalization in the translations</h1>
<p>Each title opens the revised four-column manuscript. The last column opens its matching print files. The source wording, including historical capitals, stays as supplied.</p>
<div style="overflow:auto"><table><thead><tr><th>Progressive edition</th><th>Passages</th><th>Native initials</th><th>Gloss terms</th><th>PDF pages changed</th><th>Print edition</th></tr></thead><tbody>"""
    notes = """</tbody></table></div><h2>What the counts mean</h2>
<p>The native script and Transliteration 7 share each corrected initial. A gloss term counts once even if several letters changed. The review follows sentence starts, paragraph breaks, colons, speech cues, names, and the initials of marginal notes. Dots in grammatical labels and abbreviations do not start a new sentence.</p>
<p>Counts refer to the published pages. Galileo’s historical title excludes two source entries. In <i>The Prince</i>, the four blocks edited by the author on pages 837–838 replace seven earlier ledger entries. Their wording is preserved.</p>
<p>The Riemann volume needed gloss changes only. Its existing print pages remain intact. The earlier <i>Paradise Lost</i> review is separate.</p>
<h2>Examples and records</h2>"""
    (REVIEW / "Open the capitalization review.html").write_text(
        header + "".join(lines) + notes + "".join(details) + "</body></html>", encoding="utf8"
    )
    print(dict(totals))


if __name__ == "__main__":
    for k in sys.argv[1:]:
        if k == "index":
            index()
        else:
            pair(k)
