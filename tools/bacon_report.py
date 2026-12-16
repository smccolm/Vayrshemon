"""Connect every original passage ID to its review and its final reading."""

from tools.bacon_literary import read, old, OLD, compact
from tools.bacon_revision import NATIVE, OLD_HASH, REVIEW, manual
from tools.bacon_register import sha, save, WORK, CACHE, ROOT, DATE, BOOK, HASH
from tools.bacon_source import LINES, SOURCE
from tools.bacon_proof import source_check
from tools.translation_policy import validate_edition, display
from collections import Counter, defaultdict
from html import escape
import gzip, re, json
from shutil import copy2


def results(phase):
    return {
        k: (digest, s)
        for k, digest, s in map(json.loads, (CACHE / (phase + ".jsonl")).read_text("utf8").splitlines())
    }


def run():
    REVIEW.mkdir(exist_ok=True)
    before, oldlex = old()
    originals = {x["id"]: x for x in before}
    rows = read(WORK / "ledger.json.gz")["units"]
    units = {x["id"]: x for x in rows}
    reasons = read(WORK / "editorial-decisions.json.gz")
    lex = read(WORK / "used-vocabulary.json.gz")
    nums = read(WORK / "unta-readings.json")
    blind = results("blind")
    comparison = results("comparison")
    recheck = results("recheck")
    assert len(originals) == 3509 and originals.keys() == blind.keys() == comparison.keys()
    assert units.keys() == recheck.keys() == reasons.keys()
    assert set(originals) - set(units) == {"bac.0011.001"}
    assert sha(OLD.parent / NATIVE.name) == OLD_HASH
    layout = read(WORK / "layout-validation.json")
    assert layout["sha256"] == sha(NATIVE)
    pages = {k: s["leftPage"] for s in read(WORK / "page-index.json")["spreads"] for k in s["unitIds"]}
    assert list(pages) == list(units)
    assert source_check(rows) == 82325 and sha(SOURCE) == HASH
    names = validate_edition(rows, lex)
    assert {u["id"] for u in rows if "bac_onym_london" in u["keys"]} == {"bac.0007.001", "bac.0602.006"}
    assert all(lex[k]["roman"] == "Nilomvaril" for k in names if lex[k]["label"] == "London")
    ort = read(ROOT / "Saves/Archive/Shakespeare Project 0.13/Language/orthography.json")
    roman = str.maketrans(ort["romanBySlot"])
    oldrows = {k: x for k, x in originals.items() if k in units}
    revised = manual()
    details = []
    changes = Counter()
    case = read(WORK / "capitalization.json")
    amounts = []
    marks = Counter()
    for uid, source in originals.items():
        if uid not in units:
            details.append(
                dict(
                    id=uid,
                    line=source["sourceLine"],
                    decision="Omitted standalone production notice.",
                    blindInput=blind[uid][0],
                    comparisonInput=comparison[uid][0],
                )
            )
            continue
        x = units[uid]
        page = pages[uid]
        n = x["sourceLine"]
        key = uid[4:]
        fields = [f for f in ("text", "gloss", "analysis", "source", "sourceOffsets") if source[f] != x[f]]
        changes.update(fields)
        categories = []
        if key in revised:
            categories.append("Individual reading")
        if any(k in nums for k in x["keys"]):
            categories.append("Number")
        if any(k in names for k in x["keys"]):
            categories.append("Name")
        if "text" in fields:
            categories.append("Changed native")
        if "analysis" in fields:
            categories.append("Changed construction")
        if any("capitalization" in s for s in reasons[uid]):
            categories.append("Capitalization")
        if "sourceOffsets" in fields:
            categories.append("Clause boundary")
        if any(m in x["source"] for m in ["〈", "•", "…"]):
            categories.append("Source gap or note")
        if comparison[uid][1].startswith("!"):
            categories.append("First reader query")
        marks.update(categories)
        notes = [s for s in reasons[uid] if "capitalization" not in s and "proper names" not in s]
        words = [k for k in x["keys"] if k in nums]
        for k in words:
            num, kind, den, mode, form = nums[k]
            amounts.append(
                dict(
                    id=uid,
                    page=page,
                    key=k,
                    numerator=num,
                    denominator=den,
                    kind=kind,
                    notation=mode,
                    form=form,
                    reading=lex[k]["roman"],
                    gloss=lex[k]["label"],
                )
            )
        chk = recheck[uid][1]
        specific = []
        for fragment in re.split("[;,]", chk):
            if fragment.count("=>") != 1:
                continue
            a, b = [s.strip() for s in fragment.split("=>")]
            if (
                a.casefold() != b.casefold()
                and a.lower() in compact(source, oldlex, False).lower()
                and "wrong word" not in a
                and len(a) > 2
                and b
            ):
                specific.append([a, b])
        detail = dict(
            id=uid,
            line=n,
            page=page,
            chapter=x["chapter"],
            source=x["source"],
            offsets=x["sourceOffsets"],
            earlierOffsets=source["sourceOffsets"],
            categories=categories,
            changed=fields,
            firstBlindReading=blind[uid][1],
            firstComparison=display(comparison[uid][1]),
            secondPassInput=recheck[uid][0],
            secondPassCandidates=specific,
            notes=notes,
            properNames=[k for k in x["keys"] if k in names],
            numbers=words,
            previous=display(source["text"]).translate(roman),
            revised=x["text"].translate(roman),
            gloss=x["gloss"],
            previousAnalysis=source["analysis"].replace("[", "").replace("]", ""),
            analysis=x["analysis"],
        )
        details.append(detail)
    assert len(details) == 3509
    assert len(amounts) == sum(k in nums for x in rows for k in x["keys"])
    gz = REVIEW / "passage-comparisons.jsonl.gz"
    gz.write_bytes(
        gzip.compress("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in details).encode(), mtime=0)
    )
    save(REVIEW / "quantities.json", dict(forms=nums, occurrences=amounts))
    save(
        REVIEW / "proper-names.json",
        {
            k: dict(lex[k], count=count, passages=[u["id"] for u in rows if k in u["keys"]])
            for k, count in names.items()
        },
    )
    for fname in ("token-alignment.json.gz", "sense-context.jsonl"):
        copy2(CACHE / fname, REVIEW / fname)
    summary = dict(
        date=DATE,
        sourceSha256=HASH,
        nativeSha256=sha(NATIVE),
        earlierSha256=OLD_HASH,
        ledgerSha256=sha(WORK / "ledger.json.gz"),
        evidenceSha256=sha(gz),
        nativePages=layout["pages"],
        suppliedWords=len(SOURCE.read_text("utf-8-sig").split()),
        displayWords=source_check(rows),
        sourcePassages=len(originals),
        blindEnglishReadings=len(blind),
        firstComparisons=len(comparison),
        retained=len(units),
        secondPassInputs=len(recheck),
        removed=1,
        changes=changes,
        reviewCategories=marks,
        nativeNames=len(names),
        nameOccurrences=sum(names.values()),
        readingsBySection=Counter(r["chapter"] for r in rows),
        untaForms=len(nums),
        untaOccurrences=len(amounts),
        untaKinds=Counter(x["kind"] for x in amounts),
        numericSourceTokens=sum(len(re.findall(r"\d+", x["source"])) for x in rows),
        capitalization=case,
        method="Computer-assisted whole-text review. Blind reconstructions used the archived native morphemes and lexical senses. A second reader pass on the revised draft supplied word-choice candidates. Source-specific amendments, syntax and lexical rules control publication.",
        limits="Reader comments are fallible suggestions about earlier drafts. They can misread postpositions, number, fragments or quotations. Some second-pass replies echoed the prompt and were discarded. Individual editorial readings are marked. Source lacunae, some senses and new native names remain provisional.",
    )
    save(REVIEW / "passage-comparison-summary.json", summary)
    print(dict(changes), dict(marks), len(amounts), flush=True)
    selected = [x for x in details if "page" in x]
    compacted = [
        {
            k: x[k]
            for k in (
                "id",
                "page",
                "chapter",
                "source",
                "categories",
                "firstBlindReading",
                "firstComparison",
                "notes",
                "previous",
                "revised",
                "gloss",
            )
        }
        for x in selected
    ]
    data = json.dumps(compacted, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Bacon · Passage comparisons</title>
<style>*{box-sizing:border-box}body{background:#faf8f1;color:#252925;margin:auto;max-width:1060px;font:17px/1.55 Georgia,serif;padding:3%}h1{font-weight:400;margin:.35em 0;line-height:1.14}header{border-top:5px solid #35483a;padding-top:1em}small,label,button,select,summary,#status{font:14px/1.5 system-ui;color:#6b543d}input,button,select{padding:.4em .62em;background:#fffefb;border:1px solid #bfbaac;font-size:16px;margin:.2em 0}input{width:42%}a{color:#1b5f56}section{border-top:1px solid #bbaf98;padding:1em 0;margin-top:1em}p{margin:.44em 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:5%}.source{font-size:1.13em}.new{color:#12554b}.old{color:#736558}.gloss{font-size:.93em;color:#514e44}summary,button{cursor:pointer}#status{margin:.4em 0}details{margin:.9em 0}@media(max-width:720px){.pair{display:block}input{width:100%}}</style>
<header><small>FRANCIS BACON &nbsp; / &nbsp; 16 DECEMBER 2026</small><h1>The Advancement of Learning</h1>
<p>All 3,509 original passages entered the comparison. One production notice was removed. Of the 3,508 retained passages, __CHANGED__ changed in native wording or capitalization. __MANUAL__ have individual revision notes.</p>
<p><a href="../Open%20the%20passage%20index.html">Read the four-column text</a> &nbsp; · &nbsp; <a href="quantities.json">Number ledger</a> &nbsp; · &nbsp; <a href="proper-names.json">Name register</a></p>
<details><summary>How to read the comparisons</summary><p>__METHOD__</p><p>__LIMITS__</p><p>Passage numbers use the line in the supplied transcription followed by the local passage number. A boundary change may shift words between neighbouring entries. Both versions below are shown in transliteration.</p></details></header>
<input id="q" type="search" placeholder="Search for London, 0951.004 or a phrase" aria-label="Search comparisons">
<select id="filter" aria-label="Filter by change"><option value="">All passages</option>__OPTIONS__</select>
<button id="prev">Previous</button> <button id="next">Next</button><div id="status"></div><main id="body"></main>
<script type="application/json" id="data">__DATA__</script><script>
const el=s=>document.getElementById(s),rows=JSON.parse(el('data').textContent);
const safe=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
let start=0,items=rows;function draw(){el('body').innerHTML=items.slice(start,start+6).map(x=>'<section><small>'+x.chapter+' · '+x.id.slice(4)+' · <a href="../Open%20the%20passage%20index.html#p'+x.page+'">pp. '+x.page+'–'+(x.page+1)+'</a></small><p class="source">'+safe(x.source)+'</p><div class="pair"><div class="old"><small>EARLIER</small><p>'+safe(x.previous)+'</p></div><div class="new"><small>REVISED</small><p>'+safe(x.revised)+'</p></div></div><p class="gloss">'+safe(x.gloss)+'</p><small>'+x.categories.filter(z=>z!=='First reader query').join(' · ')+'</small>'+x.notes.map(s=>'<p>'+safe(s)+'</p>').join('')+'<details><summary>Automated readings of the earlier draft</summary><p>'+safe(x.firstBlindReading)+'</p><p>'+safe(x.firstComparison)+'</p></details></section>').join('');
el('status').textContent=(items.length?start+1:0)+'–'+Math.min(items.length,start+6)+' of '+items.length;el('prev').disabled=!start;el('next').disabled=start+6>=items.length}
function find(){let q=el('q').value.toLowerCase(),c=el('filter').value;items=rows.filter(x=>(!c||x.categories.includes(c))&&[x.id,x.source,x.revised,x.gloss,...x.notes].some(s=>s.toLowerCase().includes(q)));start=0;draw()}
el('prev').onclick=()=>{start-=6;draw()};el('next').onclick=()=>{start+=6;draw()};el('q').oninput=el('filter').onchange=find;draw();
</script></html>"""
    out = (
        template.replace("__METHOD__", escape(summary["method"]))
        .replace("__LIMITS__", escape(summary["limits"]))
        .replace("__CHANGED__", f"{changes['text']:,}")
        .replace("__MANUAL__", str(len(revised)))
        .replace("__OPTIONS__", "".join("<option>" + k + "</option>" for k in sorted(marks)))
        .replace("__DATA__", data)
    )
    (REVIEW / "Open the passage comparisons.html").write_text(out, "utf8")
    assert json.loads(out.split('id="data">')[1].split("</script>")[0]) == compacted
    notes = """Francis Bacon
The Advancement of Learning
Vayrshemon four-column literary revision · 16 December 2026

Open the passage index.html to search the native book by source, gloss or transliteration. The four columns form a facing spread. Book I begins on page 3 and Book II on page __B__. The editorial review records the earlier and revised readings, source offsets, numerical constructions and names.

The English column follows the supplied text. It omits the isolated production notice on line 11 and the printer’s paragraph sign. Parentheses mark genuine notes in that column. No lost lines, repeated pages or illegible words have been reconstructed as witnessed text. The transcription has existing broken words and unmatched parentheses. Its 475 quotation and note spans have working English readings in quotations.tsv. Conjectures include the greeting on line 506. The fragment on line 729 remains uncertain.

Proficience names progress in learning. Advancement names what furthers that progress. The titles retain the change from “and” to “or”. In the list of rulers on line 159, the source says “sixe Sciences”. The native clause follows the succession of rulers named in the next paragraphs and the later “sixe Princes”. In the passage about the world of knowledge, physics and medicine are distinguished as Bacon instructs on line 385.

The imprint and the comparison of Ortelius’s map use Nilomvaril, a newly composed name for London formed from river and crown. Native names in this edition are proposals for future use. Earlier attestations remain in the reference works. Quantities use Unta and the gloss shows their decimal values. The “25. hundred yeares” of Homer is read as 2,500. The fractions in the tribute passage refer to one tenth of wealth and one seventh of time.

The original manuscript and working inputs are preserved under Saves/Archive/Previous editions/Before Bacon literary review. Contextual senses are provisional. WordNet candidate definitions are covered by the accompanying licence. Updated vocabulary, examples and rules are in data/language/bacon-prose. The reference supplement links its examples to the corresponding spreads.

Rebuild with tools.bacon_revision, tools.bacon_layout, tools.bacon_index and tools.bacon_proof. The companion tools are tools.bacon_definitions, tools.bacon_register, tools.bacon_reference and tools.bacon_indexes. Use tools.bacon_report for the passage comparisons.
"""
    (WORK / "textual-notes.txt").write_text(notes.replace("__B__", str(pages["bac.0247.001"])), "utf8")


if __name__ == "__main__":
    run()
