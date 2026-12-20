"""Connect the Chaucer supplement to the existing offline readers, preserving earlier additions."""

from tools.chaucer_register import SW, SUP, NAME, BOOK, WORK, PACKAGE, DATE, TITLE, SOURCE, sha, read, save
from tools.automation_indexes import PAGES
from tools.chaucer_source import ROOT
from tools.bacon_indexes import HTML, LOOKUP, compact
from base64 import b64encode
from shutil import copy2
from urllib.parse import quote
import json
import re

SAVES = SUP.parent
PREVIOUS = SAVES / "Archive/Previous editions/Before Chaucer register"
INDEX = "Open the Chaucer supplement.html"
BASE = "../" + quote(NAME) + "/"
LINK = BASE + quote(INDEX)
NAV = '<a href="' + LINK + '">Chaucer · The Canterbury Tales</a>'
REVIEW = "../" + quote(BOOK.name) + "/Working/Editorial%20review/Open%20the%20line%20comparisons.html"


def install(p, s):
    b = s.encode("utf8")
    if p.exists():
        if p.read_bytes() == b:
            return
        archive = PREVIOUS / p.relative_to(SAVES)
        archive.parent.mkdir(parents=True, exist_ok=True)
        if not archive.exists():
            copy2(p, archive)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b)


def build():
    data = read(SW / "register.json.gz")
    m = read(PACKAGE / "manifest.json")
    proof = read(SW / "reopening.json")
    assert proof["sha256"] == sha(SUP / (NAME + ".vay")) and m["nativeSha256"] == sha(SOURCE)
    pages = {k: s["leftPage"] for s in read(SW / "page-index.json")["spreads"] for k in s["unitIds"]}
    loc = {x["id"]: [x["sourceLine"], x["reference"]] for x in read(WORK / "ledger.json.gz")["units"]}
    words = {**data["entries"], **data["linked"]}
    table = {}
    forms = read(PACKAGE / "forms.json.gz")
    for k, e in words.items():
        item = {
            j: e[j]
            for j in (
                "label",
                "form",
                "roman",
                "pos",
                "example",
                "ipa",
                "meaning",
                "usage",
                "related",
                "aliases",
                "spellings",
                "occurrences",
                "status",
            )
            if j in e
        }
        if k in data["linked"]:
            item["meaning"] = e["label"] + " · established reading in this manuscript."
        typ = (
            "Native name"
            if e["pos"] == "proper"
            else "Dictionary"
            if k in data["entries"]
            else "Unta"
            if k.startswith("unta_")
            else "Related word"
        )
        item.update(
            type=typ,
            page=pages.get("d." + k, pages.get("n." + k)),
            instances=[loc[pid] for pid in e["passages"]],
            forms=[[x["roman"], x["gloss"], x["uses"]] for x in forms.get(k, [])],
        )
        table[k] = item
    for g in data["groups"]:
        table[g["id"]] = dict(g, type="Word choice", page=pages["g." + g["id"]])
    for e in data["idioms"]:
        table[e["id"]] = dict(e, type="Idiom", page=pages[e["id"] + "a"])
    for key, r in data["rules"].items():
        table["rule-" + key] = dict(
            type="Grammar",
            label=key.replace("-", " ").capitalize(),
            meaning=r["rule"],
            example=r["example"],
            page=pages["r." + key],
        )
    # A historical spelling may have been rendered as an entire clause.
    # Index the decision itself so "maynpris" can reach Ote's offer of surety.
    if (WORK / "reading-review.json").exists():
        audit = read(WORK / "reading-review.json")
        book_pages = {
            k: s["leftPage"] for s in read(WORK / "page-index.json")["spreads"] for k in s["unitIds"]
        }
        for line, rec in audit["flags"].items():
            forms = re.findall(r"“([^”]+)” →", rec["previous"])
            assert forms, line
            if forms == ["c"]:
                forms = ["&c."]
            if forms[-1] == "º":
                forms = ["".join(forms)]
            passages = [audit["passageChanges"][k]["after"] for k in rec["passages"]]
            table["reading-" + line] = dict(
                type="Reviewed line",
                label=" · ".join([*forms, "TXT " + line]),
                meaning=rec["decision"],
                reading=int(line),
                sources=[
                    dict(
                        text=v["text"],
                        roman=v["transliteration"],
                        gloss=v["gloss"],
                        english=v["source"],
                        section=v["chapter"],
                        line=int(line),
                        reference="TXT " + v["reference"],
                        page=book_pages[v["id"]],
                    )
                    for v in passages
                ],
            )
    for k, e in table.items():
        assert all(a in table for a in e.get("related", []) + e.get("keys", []) + e.get("usage", []))
        if "example" in e:
            assert e["example"]["line"] == loc[e["example"]["passage"]][0]
    counts = f"{m['entries']:,} Chaucer readings · {m['groups']} word groups · {m['idioms']} idioms and images · {m['rules']} grammar examples"
    font = b64encode((ROOT / "data/runtime-fonts/Thimfora_79.ttf").read_bytes()).decode()
    h = (
        HTML.replace("Francis Bacon · 1605", "Geoffrey Chaucer")
        .replace("The Advancement of Learning", TITLE)
        .replace("Bacon", "Chaucer")
        .replace("bac_onym_london", "ct_name_canterbury")
        .replace("bac_learning", "ct_pilgrim_shower")
        .replace("London, learning, dust", "Caunterbury, knight, rain")
        .replace("revised manuscript", "four-column draft")
    )
    h = (
        h.replace("book+'#p'+x.page", "book+'#L'+x.line")
        .replace("book+'#p'+p", "book+'#L'+p")
        .replace(
            "<option>Related word</option>",
            "<option>Related word</option><option>Unta</option><option>Reviewed line</option>",
        )
        .replace("if(e.example)t+=", "if(e.sources)t+=e.sources.map(passage).join('');if(e.example)t+=")
        .replace(
            "x.meaning,x.form,",
            "x.meaning,x.form,...(x.aliases||[]),...Object.keys(x.spellings||{}),...(x.forms||[]).map(i=>i[0]),",
        )
    )
    h = h.replace(
        "if(e.definition)t+=passage(e.definition);",
        """if(e.status)t+='<small>'+esc(e.status)+'</small>';
 if(e.aliases?.length)t+='<p>Recorded names · '+e.aliases.map(esc).join(', ')+'</p>';
 if(e.forms?.length)t+='<h3>Forms in the manuscript</h3>'+e.forms.map(([f,g,c])=>'<div>'+esc(f)+' · '+esc(g)+' × '+c+'</div>').join('');
 if(e.spellings&&Object.keys(e.spellings).length)t+='<p class="source">Source spellings · '+Object.keys(e.spellings).map(esc).join(', ')+'</p>';""",
    )
    h = h.replace(
        '<a href="#grammar">Grammar</a>',
        '<a href="#grammar">Grammar</a><a href="#unta_times_d_over_b">Unta</a>',
    )
    h = (
        h.replace("__FONT__", font)
        .replace("__BOOK__", quote(NAME + ".vay"))
        .replace("__INDEX__", REVIEW)
        .replace("__COUNTS__", counts)
        .replace("__DATA__", compact(table))
    )
    assert "Bacon" not in h[:1200] and "unta_times_d_over_b" in table
    assert json.loads(h.split('id="data" type="application/json">')[1].split("</script>")[0]) == table
    lookup = (
        LOOKUP.replace("Bacon", "Chaucer")
        .replace("bacon-search", "chaucer-search")
        .replace("__URL__", compact(LINK))
    )
    search = [
        [
            k,
            e["label"],
            e.get("roman", ""),
            " ".join(
                [
                    e["meaning"],
                    e.get("form", ""),
                    *e.get("aliases", []),
                    *e.get("spellings", {}),
                    *[f[0] for f in e.get("forms", [])],
                ]
            ),
        ]
        for k, e in table.items()
        if k not in data["linked"] or e["type"] != "Related word" or e["usage"] or e["related"]
    ]
    lookup = lookup.replace("__DATA__", compact(search))
    install(SUP / INDEX, h)
    install(SW / "chaucer-search.js", lookup)
    reg = sha(PACKAGE / "lexicon.json")
    idx = dict(
        date=DATE,
        register=reg,
        reader=LINK,
        supplement=NAME,
        counts=counts,
        entries={
            k: dict(
                label=e["label"],
                type=e["type"],
                page=e.get("page"),
                link=LINK + "#" + quote(k),
                related=e.get("related", []),
            )
            for k, e in table.items()
        },
    )
    changed = {}
    for category, p in PAGES.items():
        s = p.read_bytes().decode("utf8")
        assert "bacon-search.js" in s and "</header>" in s and "</html>" in s
        if "<!-- Chaucer vocabulary -->" in s:
            start = s.index(NAV, s.index("<!-- Chaucer vocabulary -->")) + len(NAV)
            end = s.index("</div>", start)
            s = s[:start] + " · " + counts + s[end:]
        else:
            s = s.replace(
                "</header>",
                '<!-- Chaucer vocabulary --><div style="margin:.5em 0;font-size:.89em">'
                + NAV
                + " · "
                + counts
                + "</div></header>",
                1,
            )
            s = s.replace(
                "</html>", '<script src="' + BASE + 'Working/chaucer-search.js"></script></html>', 1
            )
        assert s.count("chaucer-search.js") == 1 and s.count("bacon-search.js") == 1
        install(p, s)
        changed[str(p.relative_to(SAVES))] = sha(p)
        w = p.parent / "Working"
        save(w / "chaucer-index.json", idx)
        if category == "dictionary":
            copy2(SW / "chaucer-senses.json.gz", w / "chaucer-senses.json.gz")
        elif category == "thesaurus":
            save(
                w / "chaucer-groups.json",
                dict(
                    register=reg,
                    groups=[
                        dict(g, examples=[table[k]["example"] for k in g["keys"]]) for g in data["groups"]
                    ],
                ),
            )
        else:
            save(w / "chaucer-reciprocal.json.gz", dict(register=reg, nodes=table))
    for p in SAVES.glob("Vayrshemon */Expanded vocabulary.html"):
        h = p.read_bytes().decode("utf8")
        if NAV not in h and "</h1>" in h:
            install(p, h.replace("</h1>", "</h1><p>" + NAV + "</p>", 1))
    companions = []
    for title, key, details in [
        ("Comprehensive Vayrshemon Grammar", "grammar", data["rules"]),
        ("Vayrshemon Idiom Inventory", "idioms", data["idioms"]),
        ("Vayrshemon Dictionary", "ct_pilgrim_shower", idx["entries"]),
        ("Vayrshemon Thesaurus", "choice-1", data["groups"]),
    ]:
        for edition in ("Four-Column Progressive Edition", "Letter Print Edition"):
            folder = SAVES / (title + " - " + edition)
            assert folder.is_dir()
            page = folder / (TITLE + ".html")
            url = LINK + "#" + key
            install(
                page,
                '<!doctype html><meta charset="utf-8"><title>Chaucer · '
                + title
                + '</title><meta http-equiv="refresh" content="0;url='
                + url
                + '"><a href="'
                + url
                + '">'
                + TITLE
                + " · "
                + title
                + "</a>",
            )
            save(folder / "Working/chaucer-supplement.json", dict(register=reg, reader=url, entries=details))
            companions.append(str(page.relative_to(SAVES)))
    assert len(companions) == 8
    pub = dict(
        m,
        supplementSha256=proof["sha256"],
        supplementPages=proof["pages"],
        register=reg,
        lookupRecords=len(table),
        reviewedLines=sum(e["type"] == "Reviewed line" for e in table.values()),
        searchRecords=len(search),
        reciprocalLinks=sum(len(v.get("related", [])) for v in table.values()) // 2,
        lookupPages=changed,
        companions=companions,
        reader=sha(SUP / INDEX),
        script=sha(SW / "chaucer-search.js"),
    )
    save(SW / "publication.json", pub)
    print(
        counts,
        len(table),
        "lookup records",
        len(changed),
        "integrated indexes",
        len(companions),
        "companion folders",
    )


if __name__ == "__main__":
    build()
