"""Install the shared vocabulary supplement without renumbering any issued book."""
import gzip
import json
from shutil import copy2
from urllib.parse import quote

from tools.automation_register import BOOK, DATE, REGISTER, TITLE, save, sha

SAVES = BOOK.parent
PREVIOUS = SAVES / "Archive/Previous editions/Before automation register"
PAGES = {
    "dictionary": SAVES / "Vayrshemon Dictionary/Open the Dictionary.html",
    "thesaurus": SAVES / "Vayrshemon Thesaurus/Open the Thesaurus.html",
    "reciprocal": SAVES / "Vayrshemon Dictionary and Thesaurus - Reciprocal Vocabulary/Open the dictionary and thesaurus.html",
}
# Stable published word IDs are independent of the order of the displayed list.
BASE = {"dictionary": 60432, "thesaurus": 60432, "reciprocal": 56674}
GROUP = 10052
CHOICE = "Movement, work, automation and artificial intelligence"
NEIGHBOURS = {
    "automaton": ["ir", "dajzh", "sünal", "venormem", "dãthpônsür"],
    "robot": ["ir", "dãth", "sünal", "dãthsünal", "dãthpônsür"],
    "automation": ["ir", "dãth", "daral āngbēr’i venor jemoiowya", "yemsēthelir", "vīklon"],
    "artificial_intelligence": ["vesnapô", "nevpel", "nev", "pel", "pelnapel"],
}
URL = "../"+quote(TITLE)+"/"
NAV = '<a href="'+URL+'Open%20the%20supplement.html">Automation and artificial intelligence</a>'


def install(page, content):
    old = page.read_bytes()
    if b'\r\n' in old:
        content = content.replace('\n', '\r\n')
    if content.encode() == old:
        return
    before = PREVIOUS / page.relative_to(SAVES)
    if not before.exists():
        before.parent.mkdir(parents=True, exist_ok=True)
        copy2(page, before)
    page.write_bytes(content.encode())


def update_page(page, kind):
    text = page.read_text("utf8")
    if "register.js" in text:
        assert NAV in text and 'automation.show(' in text and 'automation.exact(' in text
        return
    reciprocal = kind == "reciprocal"
    hook = ('volume-status.js' if reciprocal else 'locations.js') + '"></script>'
    markup = (f'<link rel="stylesheet" href="{URL}register.css"><script src="{URL}Working/entries.js"></script>'
              f'<script data-reference="{kind}" src="{URL}register.js"></script>')
    edits = {hook:hook+markup, ('<nav class="vol">' if reciprocal else '<nav>'):
             ('<nav class="vol">' if reciprocal else '<nav>')+NAV}
    if reciprocal:
        edits.update({
            'hits.push([id,score])':'hits.push([id,automation.exact(id,q)?10:score])',
            'let n;try{n=':"if(automation.show(id,$('entry')))return;let n;try{n=",
            "$('entry').innerHTML=html;":"$('entry').innerHTML=html+automation.backlinks(id);",
        })
    else:
        edits.update({
            'all.push([fold(w[2])':'all.push([automation.exact(w[0],s)?-1:fold(w[2])',
            "entry.innerHTML='<div class=\"native\">'":"if(automation.show(w[0],entry))return;\n entry.innerHTML='<div class=\"native\">'",
            ' if('+str(kind=='dictionary').lower()+')fill(w[4]':
                " entry.insertAdjacentHTML('beforeend',automation.backlinks(w[0]));\n if("+str(kind=='dictionary').lower()+')fill(w[4]',
        })
        if kind=="dictionary":
            edits["60,432 headwords and 66,509 senses."]="60,436 headwords and 66,513 senses including the four-word supplement."
        else:
            edits["10,051 word-choice groups with 30,143 illustrated readings. Look up any of the 27,323 headwords"]=(
                "10,052 word-choice groups with 30,147 illustrated readings including the supplement. Look up any of the 27,327 headwords")
    for old,new in edits.items():
        if old not in text:
            raise ValueError(f"Unexpected catalogue layout in {page.name} near {old}")
        text = text.replace(old,new,1)
    install(page,text)


def neighbours(kind, page, entries):
    reciprocal = kind=="reciprocal"
    index = page.parent/"Index data"/("words.js" if reciprocal else "locations.js")
    raw = index.read_text("utf8")
    rows,_ = json.JSONDecoder().raw_decode(raw.split("=",1)[1])
    if reciprocal:
        assert all(i == row[6] for i,row in enumerate(rows))
    ids = {w[0] if reciprocal else w[2]: i if reciprocal else w[0] for i,w in enumerate(rows)}
    assert max(ids.values()) < BASE[kind] and not any(e["roman"] in ids for e in entries)
    if kind=="thesaurus":
        groups = json.loads(raw.split("window.referenceGroups=")[1].rstrip("; \n"))
        assert str(GROUP) not in groups and len(groups)==GROUP-1
    return {e["key"]:[[ids[name],name] for name in NEIGHBOURS[e["key"]] if name in ids] for e in entries}


def write_corpus(reg, entries):
    from Speech.engine.composition import reading, roman
    sounds = {}
    definitions = []
    for e in entries:
        key = e["key"]
        phones, slots = reading(e["form"])
        assert slots and roman(e["form"])==e["roman"]
        sounds[key] = dict(roman=e["roman"],ipa=phones,slots=slots)
        d,x = e["definition"],e["example"]
        definitions.append(dict(id="automation-"+key,form=e["form"],roman=e["roman"],label=e["label"],
            pos=e["pos"],meaning=e["meaning"],definition=d["text"],gloss=d["gloss"],
            definitionAnalysis=d["analysis"],example=x["text"],exampleEnglish=x["english"],
            exampleGloss=x["gloss"],examplePassage=key+".ex",exampleAnalysis=x["analysis"],
            aliases=e["aliases"],origin=e["origin"],source=TITLE,usage=e["usage"]))
    save(REGISTER.with_name("pronunciation.json"),dict(date=DATE,register=sha(REGISTER),
         method="Speech.engine.composition.reading, provisional chart readings",entries=sounds))
    senses=dict(lexiconSha256=sha(REGISTER),ledgerSha256=sha(BOOK/"Working/ledger.json"),entries=definitions)
    (PAGES["dictionary"].parent/"Working/automation-senses.json.gz").write_bytes(
        gzip.compress(json.dumps(senses,ensure_ascii=False).encode(),mtime=0))
    grammar = SAVES/"Comprehensive Vayrshemon Grammar - Four-Column Progressive Edition/Working"
    examples, index = [], []
    for e in entries:
        x=e["example"]
        examples.append(f'E | {x["analysis"]} | {x["english"]} {e["usage"]}')
        index.append(f'{e["label"].capitalize()} | {e["key"]} | {x["english"]}')
    (grammar/"automation.txt").write_text("\n".join(examples)+"\n", encoding="utf8")
    (grammar/"automation-index.txt").write_text("\n".join(index)+"\n", encoding="utf8")
    save(grammar/"automation-rules.json",dict(date=DATE,register=sha(REGISTER),rules=reg["rules"],
         examples=[e["example"] for e in entries]))
    package = REGISTER.parent
    rules = {}
    for key, rule in zip(("robot","automation","artificial_intelligence","automaton"),reg["rules"][:4],strict=True):
        e = reg["entries"][key]
        rules[key] = dict(label=e["label"],rule=rule,
                          example=dict(e["example"],passage=key+".ex",section=TITLE))
    save(package/"grammar.json",dict(register=TITLE,rules=rules))
    save(package/"sense-distinctions.json",dict(scope=CHOICE,readings=[
        dict(key=e["key"],usage=e["usage"],related=e["related"],compare=NEIGHBOURS[e["key"]])
        for e in entries],mathematicalReading=reg["rules"][4]))
    save(package/"manifest.json",dict(title=TITLE,date=DATE,parentHead=reg["parentHead"],entries=len(entries),
         grammarRules=len(rules),editionLedgerSha256=senses["ledgerSha256"],
         files={name:sha(package/name) for name in
                ("lexicon.json","grammar.json","sense-distinctions.json","pronunciation.json")}))
    return sounds


def build():
    reg = json.loads(REGISTER.read_bytes())
    pub = json.loads((BOOK/"Working/publication.json").read_bytes())
    assert pub["register"]==sha(REGISTER)
    assert all(sha(BOOK/path)==digest for path,digest in pub["files"].items())
    entries = [dict(reg["entries"][key],key=key,locations=loc) for key,loc in pub["locations"].items()]
    near = {kind:neighbours(kind,p,entries) for kind,p in PAGES.items()}
    assert all(len(near["dictionary"][k])==len(v) for k,v in NEIGHBOURS.items())
    for e in entries:
        for other in e["related"]:
            assert e["key"] in reg["entries"][other]["related"]
    sounds = write_corpus(reg,entries)
    for e in entries:
        e["phones"]=sounds[e["key"]]["ipa"]
    ids = {k:[BASE[k]+i for i in range(len(entries))] for k in PAGES}
    paths = {k:"../"+quote(p.relative_to(SAVES).as_posix()) for k,p in PAGES.items()}
    data=dict(title=TITLE,date=DATE,group=GROUP,choice=CHOICE,entries=entries,rules=reg["rules"],
              neighbours=near,ids=ids,paths=paths,base=URL,files=[quote(f) for f in pub["files"]])
    (BOOK/"Working/entries.js").write_text("window.automationData="+json.dumps(data,ensure_ascii=False,indent=2)+";\n",
                                         encoding="utf8",newline="\n")
    for kind,p in PAGES.items():
        update_page(p,kind)
        save(p.parent/"Working/automation-index.json",dict(date=DATE,register=sha(REGISTER),title=TITLE,
            reader=URL+"Open%20the%20supplement.html",entries={
                e["key"]:dict(id=ids[kind][i],headword=e["roman"],related=near[kind][e["key"]]+[
                    [ids[kind][j],other["roman"]] for j,other in enumerate(entries) if other["key"] in e["related"]],
                    locations=e["locations"]) for i,e in enumerate(entries)},
            **({"group":GROUP,"choice":CHOICE,"examples":[e["example"] for e in entries]} if kind=="thesaurus" else {})))
    for page in SAVES.glob("Vayrshemon */Expanded vocabulary.html"):
        text=page.read_text("utf8")
        if NAV not in text:
            install(page,text.replace("</h1>","</h1><p>"+NAV+"</p>",1))
    for work,anchor in [("Comprehensive Vayrshemon Grammar","grammar"),("Vayrshemon Idiom Inventory","idiom-723")]:
        for version in ("Four-Column Progressive Edition","Letter Print Edition"):
            folder=SAVES/(work+" - "+version)
            message = ("How to form the four nouns and where to put their endings" if anchor=="grammar"
                       else "The gate keeps moon-time · Usage note for idiom 723 and automation")
            (folder/(TITLE+".html")).write_text('<!doctype html><meta charset="utf-8"><title>'+TITLE+
                '</title><meta http-equiv="refresh" content="0;url='+URL+'Open%20the%20supplement.html#'+anchor+
                '"><a href="'+URL+'Open%20the%20supplement.html#'+anchor+'">'+message+'</a>',encoding="utf8")
    print({k:dict(zip(pub["locations"],v)) for k,v in ids.items()})


if __name__=="__main__":
    build()
