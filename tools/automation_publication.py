"""A single companion to the reviewed reference books, with its own folios."""
import json
import os

from tools.automation_forge import additions
from tools.automation_register import BOOK, DATE, REGISTER, ROOT, TITLE, save, sha
from tools.conventional_reference import part, print_part
from tools.conventional_reference_proof import printed_pages, spread_pages
from tools.dictionary_lexicon import save_gzip
from tools.dictionary_rows import collate
from tools.editorial_language import load_current
from tools.reciprocal_publication import ReferenceEdition, digit, volume

EDITION = ReferenceEdition("Vayrshemon reference supplement", "automation", BOOK/"Working",
    ROOT/".local/automation-publication", {"progressive":BOOK/"Four-Column Progressive Edition",
                                         "print":BOOK/"Letter Print Edition"})
NATIVE = EDITION.folders["progressive"]/(TITLE+".vay")
LETTER = EDITION.folders["print"]/(TITLE+".vay")
PDF = LETTER.with_name(TITLE+" - Duplex Print.pdf")


def ledger():
    lang, _ = load_current()
    entries = json.loads(REGISTER.read_bytes())["entries"]
    title = lang.compile("word:pl of work and mind")
    guide = lang.compile("each word and its/example read:imp.")
    rows = [part("title","opening",TITLE,title["text"]+" "+digit(1)+". "+guide["text"],
                 title["gloss"]+". 1. "+guide["gloss"],
                 "Words of work and mind. Read each word and its example. "
                 "Four words approved by Naraphim on 16 December 2026. The examples were composed for this edition.")]
    heads, printed = [], []
    for key, e in sorted(entries.items(),key=lambda item:collate(item[1]["form"])):
        head = e["form"]
        heads.append(key)
        d, ex = e["definition"], e["example"]
        text = head+": "+d["text"]
        rows.append(part(key,"words",e["roman"],text,
                         e["derivationGloss"]+". "+d["gloss"].capitalize(),
                         e["label"].capitalize()+". "+e["meaning"]+" "+e["references"][1]))
        rows.append(part(key+".ex","words",e["roman"],ex["text"],ex["gloss"][0].upper()+ex["gloss"][1:],
                         ex["english"]+" "+e["usage"]))
        printed.extend([print_part(key,head,"definition",text),print_part(key+".ex",head,"example",ex["text"])])
    meta = dict(title=title["text"],guide=guide["text"],name=TITLE,headRows=heads,heads=len(heads))
    return dict(rows=rows,print=printed,meta=meta,language=additions())


def build():
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    doc = ledger()
    stage = EDITION.stage/"volumes"
    stage.mkdir(parents=True,exist_ok=True)
    save_gzip(stage/"01.json.gz",doc)
    save(EDITION.work/"ledger.json",doc)
    for kind in ("progressive","print"):
        print(volume(kind,1,EDITION))
    spread = spread_pages(NATIVE,doc["rows"])
    # printed_pages includes the binding blank in the physical page numbers.
    physical = printed_pages(LETTER, expected_title=doc["meta"]["title"]+" "+digit(1))
    loc = {k:dict(progressive=spread[k],letter=physical[k]-1,pdf=physical[k]) for k in doc["meta"]["headRows"]}
    receipt = dict(date=DATE,register=sha(REGISTER),locations=loc,
                   files={p.relative_to(BOOK).as_posix():sha(p) for p in [NATIVE,LETTER,PDF]})
    save(EDITION.work/"publication.json",receipt)
    return receipt


if __name__=="__main__":
    build()
