"""Install a verified staging edition and its matching shared language supplement."""
import json
from pathlib import Path
import re
import shutil
import os
from tools.astronomical_register import PACKAGE
from tools.galileo_review import ARCHIVE,CACHE,ROOT,REVIEW,load
from tools.galileo_release import sha
from tools.galileo_source import BOOK,PUBLIC_BOOK,TITLE,WORK
from tools.galileo_title_page import TEXTUAL_NOTE


def files(folder):
    return {p.relative_to(folder).as_posix():sha(p) for p in folder.rglob("*") if p.is_file()}


def replace_paragraph(path,opening,paragraph,after_heading=False):
    data=path.read_text("utf8")
    if opening in data:
        pos=data.index(opening)
        end=data.find("\n\n",pos)
        data=data[:pos]+paragraph+(data[end:] if end>=0 else "\n")
    elif after_heading:
        first,rest=data.split("\n",1)
        data=first+"\n\n"+paragraph+"\n"+rest
    else:data=data.rstrip()+"\n\n"+paragraph+"\n"
    path.write_text(data,"utf8")


def add_portal_link(html):
    from tools.galileo_portal import connect
    return connect(html,indexed=(PACKAGE/"dictionary-search.js").is_file())


def publish():
    if BOOK==PUBLIC_BOOK or not BOOK.resolve().is_relative_to(CACHE.resolve()):
        raise ValueError("Expected a verified Galileo staging edition")
    report=load(WORK/"completion-report.json")
    review=load(REVIEW/"review-verification.json")
    summary=load(REVIEW/"passage-comparison-summary.json")
    register=REVIEW/"Astronomical register"
    reg=load(register/"manifest.json")
    receipts=load(WORK/"visual-review.json")
    native=BOOK/(BOOK.name+".vay")
    assert report["sha256"]==review["nativeSha256"]==receipts["sha256"]==sha(native)
    assert report["fourReopenedColumnsMatch"] and receipts["visuallyInspected"]
    assert summary["accepted"]==review["accepted"] and reg["editionLedgerSha256"]==summary["ledgerSha256"]==sha(WORK/"ledger.json.gz")
    assert all(sha(register/k)==v for k,v in reg["files"].items())
    assert (REVIEW/"Open the passage comparisons.html").is_file()
    notes=WORK/"Textual notes.txt"
    paragraph=(f'The computer-assisted literary review compares the native construction with Salusbury’s wording. '
               f'{review["accepted"]:,} of {review["priorPassages"]:,} passage readings have been accepted. '
               f'{review["open"]:,} remain open. Open “Open the passage comparisons.html” in the Editorial review folder '
               'to read the English, the revised native text, its construction gloss, and the editorial evidence. '
               'The astronomical register includes the cited source passages for its vocabulary and grammar.')
    oldtext=notes.read_text("utf8")
    for marker in ("This is a computer-assisted working translation.","The computer-assisted literary review compares"):
        if marker in oldtext:
            notes.write_text(oldtext[:oldtext.index(marker)]+paragraph+"\n","utf8")
            break
    grouped=load(WORK/"ledger.json.gz")["units"]
    if (REVIEW/"facsimile-readings.json").exists():
        with notes.open("a",encoding="utf8") as f:
            witnesses=load(REVIEW/"facsimile-readings.json")
            f.write("\nReadings from the 1661 impression\n\nThe passage comparisons give the scan leaf for restored readings. The fourth column retains the supplied transcription, including its lacuna marks. At gal.4551.002 the supplied English reads “and not as”. The impression reads “and as”. The native follows the supplied negative. ")
            if "corroboratingWitness" in witnesses:
                f.write("A separate copy at Nagoya University Library (Hobbes I//248) supplies the fractions on printed page 200 and confirms the figures on pages 268, 271 and 279. On page 200 the printed note gives both 150 and two fifths Florentine braccia to 100 English yards and three quarters of an English yard to one braccio. Both claims stand as printed. Two damaged index numerals are restored by matching the entries to the actual discussions on printed pages 490 and 493. ")
            elif witnesses["quantitiesIndistinct"]:
                f.write("Three passages on scan leaf 227 contain quantities whose figures remain indistinct in this witness. ")
            f.write("Editorial review/facsimile-readings.json documents the witnesses and individual readings.\n")
    if any(u["id"]=="gal.4596.001" and "sourcePassages" in u for u in grouped):
        with notes.open("a",encoding="utf8") as f:
            f.write("\nReadings in the Third Dialogue\n\nThe twelve comparisons of observations beginning with Maurolicus and Hainzelius retain the printed observers, inequalities and fractions. In this table m. and sec. denote minutes and seconds of arc. Semid. is a terrestrial semidiameter. Three estimates explicitly measure from the surface. The other comparisons keep their own wording about the reference point.\n\nOn printed page 297 (scan leaf 325), the text gives apposition in the discussion of Venus. Simplicius immediately explains the configuration as opposition to the Sun. The marginal respective is rendered as corresponding. The following full sentence supplies the evening and morning conjunctions and supports reading maintine as matutine. The supplied English remains visible in the fourth column.\n")
    if summary.get("parallelIndexReadings"):
        with notes.open("a",encoding="utf8") as f:
            f.write(f"\nMarginal notes and the index\n\n{summary['parallelIndexReadings']} index entries repeat the wording of complete marginal notes. The passage reader links these occurrences. Each pair uses the same native construction and preserves its own English spelling, capitalization and punctuation.\n")
            f.write("\nIn the passage about the letters on sunspots, Augusta is Augsburg, where Marcus Velserus held office. Salusbury calls him ‘Sheriffe’ and adds ‘Duumviro’ in the margin. See ETH Library’s account of the letters at https://library.ethz.ch/en/collections-and-archives/platforms/virtual-exhibitions/galileo-galilei/galileos-works/the-sun-and-sunspots.html\n")
    with notes.open("a",encoding="utf8") as f:
        f.write("\nHistorical title page\n\n"+TEXTUAL_NOTE+"\n")
    state=CACHE/"installed-publication.json"
    old=load(state) if state.exists() else {"book":files(ARCHIVE),"register":{}}
    current=files(PUBLIC_BOOK)
    amended=[k for k,h in old["book"].items() if current.get(k)!=h]
    if amended:raise ValueError("Reconcile existing manuscript edits before replacement: "+", ".join(amended[:12]))
    if PACKAGE.exists() and files(PACKAGE)!=old["register"]:raise ValueError("Reconcile edits in the shared register")
    incoming=CACHE/("incoming-"+report["sha256"][:16])
    held=CACHE/("previous-"+sha(PUBLIC_BOOK/(PUBLIC_BOOK.name+".vay"))[:16])
    if incoming.exists() or held.exists():raise FileExistsError("Staging installation path already exists")
    proof_files={f"page-{n:05}.png" for n in report["samplePages"]}
    def ignore(folder,names):
        if Path(folder)==WORK/"Proofs":return [p for p in names if re.fullmatch(r"page-\d+\.png",p) and p not in proof_files]
        return []
    shutil.copytree(BOOK,incoming,ignore=ignore)
    for k in current.keys()-old["book"].keys():
        if (incoming/k).exists() and sha(incoming/k)!=current[k]:raise ValueError("Conflicting new file "+k)
        (incoming/k).parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(PUBLIC_BOOK/k,incoming/k)
    print("Installing verified manuscript",flush=True)
    PUBLIC_BOOK.rename(held)
    try:incoming.rename(PUBLIC_BOOK)
    except OSError:
        held.rename(PUBLIC_BOOK)
        raise
    PACKAGE.mkdir(parents=True,exist_ok=True)
    for p in register.iterdir():
        temp=PACKAGE/(p.name+".new")
        shutil.copyfile(p,temp);os.replace(temp,PACKAGE/p.name)
    assert files(PACKAGE)==files(register)
    assert sha(PUBLIC_BOOK/native.name)==report["sha256"]
    portal=ROOT/"Saves/Vayrshemon Dictionary/Open the Dictionary.html"
    backup=ARCHIVE.parent/"Dictionary portal before Galileo.html"
    if not backup.exists():shutil.copy2(portal,backup)
    page=portal.read_text("utf8");linked=add_portal_link(page)
    if page!=linked:portal.write_text(linked,"utf8")
    completed=not review["open"]
    scope=(f'The literary review covers all {review["priorPassages"]:,} source passages.' if completed else
           f'The literary review is in progress. {review["accepted"]:,} of {review["priorPassages"]:,} source passages have accepted readings.')
    paragraph=(f'Galileo Galilei’s *{TITLE}* is in `Saves/{PUBLIC_BOOK.name}/`. {scope} '
        f'The {report["nativePages"]:,}-page native manuscript (SHA256 `{report["sha256"]}`) has {review["alignedBlocks"]:,} aligned blocks '
        f'and changes the native wording of {review["nativePassagesChanged"]:,} passages from the archived edition. '
        'The English follows the supplied Salusbury transcription and its two restored folios. '
        'The historical title page gives the Alcinous epigraph in transliteration and omits the London imprint and Salusbury’s translator credit. '
        'Open `Working/Editorial review/Open the passage comparisons.html` for the cited readings. '
        'The register in `data/language/astronomical-prose/` loads with `tools.astronomical_register.load_into(language)`. '
        'The preceding manuscript is in `Saves/Archive/Previous editions/Before Galileo literary review/`.')
    replace_paragraph(ROOT/"AGENTS.md","Galileo Galilei’s *"+TITLE+"*",paragraph,True)
    line=(f'For astronomical and physical prose, use `tools.astronomical_register.load_into(language)` after the mathematical register. '
          f'The Galileo supplement in `data/language/astronomical-prose/` contains {reg["entries"]:,} source-cited entries and {reg["grammarRules"]} constructions. '
          'The searchable register includes the native example, Transliteration 7 headword, English witness, construction gloss and passage locator. '
          'Its sense distinctions identify context-specific replacements. The independent language pin and inherited dictionary senses remain available.')
    replace_paragraph(ROOT/"docs/CURRENT_LANGUAGE.md","For astronomical and physical prose",line,True)
    state.write_text(json.dumps(dict(book=files(PUBLIC_BOOK),register=files(PACKAGE)),indent=2),"utf8")
    print(report["sha256"],scope,flush=True)


if __name__=="__main__":publish()
