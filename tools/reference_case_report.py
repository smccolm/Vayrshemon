"""Verify the issued pairs and write a local index with before-and-after examples."""

import html
import os
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote
from tools.reference_case import (
    SV,
    OLD,
    REVIEW,
    TMP,
    BOOKS,
    R,
    D,
    LT,
    LEX,
    sha,
    load,
    dump,
    ledger,
    stamp,
    base,
    cache,
    lc,
)

LABELS = {
    "dictionary": "Dictionary",
    "thesaurus": "Thesaurus",
    "reciprocal": "Dictionary and Thesaurus",
    "idioms": "Idiom Inventory",
    "original-dictionary": "Earlier Dictionary",
    "original-thesaurus": "Earlier Thesaurus",
}


class VerifyLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.count = 0

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = unquote(dict(attrs)["href"])
            p = (REVIEW / href).resolve()
            assert p.is_relative_to(SV) and p.is_file(), p
            self.count += 1


def link(p, title):
    url = quote(os.path.relpath(p, REVIEW).replace("\\", "/"), safe="/")
    return '<a href="' + url + '">' + html.escape(title) + "</a>"


def verify(k, d):
    for item in d["progressive"] + d["print"]:
        f = item["path"]
        assert sha(OLD / f) == item["before"] and sha(SV / f) == item["after"], f
    assert sha(SV / d["printBook"]) == d["master"]["sha"]
    assert sha(SV / d["pdf"]) == d["master"]["pdf"]
    if k in BOOKS:
        root = BOOKS[k]
        for n, v in enumerate(d["volumes"], 1):
            q = load(ledger(k, n))
            assert sha(ledger(k, n)) == v["key"]
            for form, field in [("progressive", "rows"), ("print", "print")]:
                m = load(root / f"Working/Publication/{form}-{n:02}.json")
                book = SV / d["books"][n] if form == "progressive" else root / LT / f"Volume {n:02}.vay"
                assert m["ledger"] == stamp(q[field])
                assert m["sha256"] == sha(book)
                if form == "print":
                    assert (
                        m["pdfSha256"]
                        == v["pdf"]
                        == sha(book.with_name(book.stem + " - Duplex Print.pdf"))
                    )
        if k == "reciprocal":
            assert sha(LEX) == load(R / "Working/verification.json")["lexicalLedgerSha256"]
            for path, digest in load(R / "Working/library-links.json").items():
                assert sha(Path(path)) == digest, path
        else:
            pub = load(root / "Working/publication.json")
            assert pub["printedSha256"] == d["master"]["sha"]
            assert pub["pdfSha256"] == d["master"]["pdf"]
            for form, n, digest in pub["volumeHashes"]:
                assert digest == load(root / f"Working/Publication/{form}-{n:02}.json")["sha256"]
    else:
        m = load((SV / d["printBook"]).parent / "edition-manifest.json")
        assert m.get("sourceProgressiveSha256", m.get("sourceSha256")) == sha(SV / d["main"])
    print("Verified", k, flush=True)


def examples(k):
    if k in BOOKS:
        first = load(cache(k, 1, True))["rows"]
        second = load(ledger(k, 1))["rows"]
        samples = []
        for a, b in zip(first, second, strict=True):
            if a["gloss"] == b["gloss"] or a["id"] == "title":
                continue
            if len(b["gloss"]) > 160:
                continue
            samples.append((a["gloss"], b["gloss"]))
            if len(samples) == 2:
                break
    else:
        from tools.library_capitalization import texts, frames

        d = load(REVIEW / (k + ".json"))
        book = SV / d["main"]
        a, b = [
            texts(frames([next(iter(pages))])[0]) for pages in (iter_pages(base(book)), iter_pages(book))
        ]
        samples = [(x, y) for x, y in zip(a, b, strict=True) if x != y][:2]
    return "".join(
        '<div class="pair"><span>'
        + html.escape(a)
        + "</span><strong>"
        + html.escape(b)
        + "</strong></div>"
        for a, b in samples
    )


def iter_pages(path):
    from tools.dictionary_corpus import page_stream

    pp = page_stream(path)
    next(pp)
    yield next(pp)


def main():
    summary = {}
    total = Counter()
    htmlrows = []
    details = []
    cross = load(TMP / "proofs/crosscheck.json")
    for k, label in LABELS.items():
        d = load(REVIEW / (k + ".json"))
        verify(k, d)
        c = d["counts"]
        total.update(c)
        result = dict(
            counts=c,
            opening=d["main"],
            native=d["printBook"],
            pdf=d["pdf"],
            nativeSha256=d["master"]["sha"],
            pdfSha256=d["master"]["pdf"],
            rerenderedFrames=cross[k],
            onePointFits=d["master"]["edits"].get("onePointFits", 0),
        )
        if k in ("dictionary", "thesaurus"):
            result["pdfCheck"] = load(TMP / "proofs" / (k + "-pdf.json"))
        summary[k] = result
        htmlrows.append(
            "<tr><th>"
            + link(SV / d["main"], label)
            + "</th>"
            + "".join(f"<td>{c[x]:,}</td>" for x in ("rows", "nativeRows", "glossRows", "pdfPagesUpdated"))
            + "<td>"
            + link(SV / d["printBook"], "Letter")
            + " &nbsp; "
            + link(SV / d["pdf"], "PDF")
            + "</td></tr>"
        )
        vols = " ".join(
            link(
                SV / p,
                "Guide" if not i and len(d["books"]) > 1 else f"{i:02}" if i else "Progressive manuscript",
            )
            for i, p in enumerate(d["books"])
        )
        details.append(
            "<details><summary>"
            + html.escape(label)
            + '</summary><p class="volumes">'
            + vols
            + "</p>"
            + examples(k)
            + "<p>"
            + link(REVIEW / (k + ".json"), "Publication checks")
            + " · "
            + link(REVIEW / (k + "-changes.json.gz"), "Character changes")
            + " · "
            + link(OLD / d["books"][0], "Earlier copy")
            + "</p></details>"
        )
    for k in ["galileo", "riemann"]:
        intake = load(D / f"Working/{k}-senses.json.gz")
        src = lc.ledgers(k)[0][1]
        assert intake["ledgerSha256"] == sha(src)
        units = {v["id"]: v for v in load(src)["units"]}
        for s in intake["entries"].values():
            if s["examplePassage"]:
                r = units[s["examplePassage"]]
                assert [s[f] for f in ("example", "exampleGloss", "exampleEnglish")] == [
                    r[f] for f in ("text", "gloss", "source")
                ]
    print(total)
    dump(REVIEW / "verified-publications.json", dict(counts=total, books=summary))
    body = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Capitalization in the language resources</title>
<style>
body{background:#fbf8f1;color:#193f39;margin:4vw auto;padding:0 20px;max-width:75rem;font:17px/1.6 Georgia,serif}
header{border-bottom:2px solid #217463;padding:0 0 1em}
h1{font-size:clamp(1.85rem,4vw,2.75rem);line-height:1.12;margin:.4em 0}
h2{font-weight:normal;font-size:1.7rem}p{max-width:83ch}a{color:#00614d;text-underline-offset:3px}
header strong,table{font:15px/1.5 system-ui,sans-serif}
header strong{font-size:13px;letter-spacing:.12em;text-transform:uppercase}
table{width:100%;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums}
th,td{padding:12px 8px;border-bottom:1px solid #c4d3ca;white-space:nowrap}
th:first-child{text-align:left}thead{background:#e0ede6}
details{border-top:1px solid #c4d3ca;padding:.85em 0}
summary{cursor:pointer;font-size:1.2rem}.pair{display:grid;gap:16px;grid-template-columns:1fr 1fr;border-top:1px dotted #b5b9b1;padding:.75em}
.pair span{color:#655a4f}.volumes a{display:inline-block;margin-right:8px}
</style>
<header><strong>Vayrshemon &nbsp; / &nbsp; Reference library</strong><h1>Capitalization in the language resources</h1>
<p>Open a resource by its title or select its Letter manuscript or PDF. The earlier editions are listed separately because their entries also appear in the newer books.</p></header>
<div style="overflow:auto"><table><thead><tr><th>Resource</th><th>Rows checked</th><th>Native rows revised</th><th>Gloss rows revised</th><th>PDF pages revised</th><th>Print files</th></tr></thead><tbody>"""
    body += (
        "".join(htmlrows)
        + """</tbody></table></div>
<p>Each native correction also appears in Transliteration 7. The counts include guides and repeated examples in separate resources. A row can have changes in both columns. The PDF count covers the complete editions, with each page counted once.</p>
<h2>How to read the corrections</h2>
<p>Ordinary headwords, inline definition fragments and index terms keep their lexical case. Sentence openings and names in construction glosses follow the sense and the accompanying text. Excerpts preserve their position within a sentence. The 1,289 Galileo and 2,471 Riemann citations were compared by passage ID with the revised translations. The English source and example wording remains as supplied.</p>
<p>The review used automated comparisons, checks on individual senses and selected visual proofs. Pagination is unchanged. Ten lines in the two complete print editions use type one point smaller to fit the original measure.</p>
<h2>Volumes and examples</h2><p>Each comparison shows the previous gloss on the left and the revised gloss on the right.</p>"""
        + "".join(details)
    )
    body += (
        "<p>"
        + link(REVIEW / "verified-publications.json", "All checks and publication hashes")
        + "</p></html>"
    )
    check = VerifyLinks()
    check.feed(body)
    (REVIEW / "Open the reference capitalization review.html").write_text(body, encoding="utf8")
    print(check.count, "links verified")


if __name__ == "__main__":
    main()
