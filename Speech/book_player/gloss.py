"""Rebuild the compact multiword gloss map from the author's lexical analyses."""
import json
from pathlib import Path
import re

from ..engine.columns import MULTIWORD, gloss_slots
from ..native import require
from .catalog import ROOT, COMPANION, checked, LEDGER

GROUPS = Path(__file__).with_name("gloss-groups.json")
IDIOM_GROUPS = Path(__file__).with_name("idiom-glosses.json")
LEVIATHAN_GROUPS = Path(__file__).with_name("leviathan-glosses.json")
PUNCTUATION = re.compile(r"""[‘’“”«»"'()\[\],:;.!?…—–/-]+""")


def restore_groups(rows,*,inventory=MULTIWORD):
    """Fill missing display spans on existing imports, leaving stored scores untouched."""
    for row in rows:
        if not row["gloss"] or all(w["glossRange"] for w in row["words"]):
            continue
        text = row["native"]
        slots = gloss_slots(text,row["gloss"],inventory=inventory)
        if not slots:
            continue
        for word in row["words"]:
            if word["glossRange"] is not None:
                continue
            # The importer folds punctuation such as stage brackets into the
            # adjacent spoken range. Its first character may not be the word.
            a,b = word["nativeRange"]
            for token in re.finditer(r"\S+",text[a:b]):
                if not PUNCTUATION.fullmatch(token[0]):
                    word["glossRange"] = slots.get(a+token.start())
                    break
    return rows


def rebuild():
    from tools.editorial_language import EditorialLanguage, TOKEN, WORD
    from tools.prince_working import PARENT

    folder = ROOT/"Saves"/COMPANION/"Working"
    lang = EditorialLanguage(PARENT/"Language")
    lang.lexicon.update(checked(folder/"dictionary-additions.json",
                       "5b0b9ef6d318f2403fa4fb1ead14d44c0fd775ba52df9111fc16bed4181cc828")["entries"])
    groups = {}
    for r in checked(folder/"ledger.json",LEDGER)["units"][2:]:
        if len(r["text"].split()) == len(r["gloss"].split("·")):
            continue
        parts = [lang.word(t.rstrip(":"))[0] for t in TOKEN.findall(r["analysis"]) if WORD.fullmatch(t)]
        require(len(parts)==len(r["gloss"].split("·")),r["id"])
        tokens = iter(r["text"].split())
        for part in parts:
            text = " ".join(next(tokens) for _ in part.split()).rstrip(".,;:?!")
            require(text in (part,lang.maxima(part)), r["id"])
        require(next(tokens,None) is None,r["id"])
        groups[r["id"]] = {i:len(p.split()) for i,p in enumerate(parts) if " " in p}
    GROUPS.write_text("{\n"+",\n".join(f'  "{k}": {json.dumps(v)}' for k,v in groups.items())+"\n}\n",
                      encoding="utf-8")


def align(rows):
    groups = json.loads(GROUPS.read_bytes())
    for row in rows:
        if row["key"] not in groups:
            continue
        spans = []
        for j,g in enumerate(re.finditer(r"[^·]+",row["gloss"])):
            span = [g.end()-len(g[0].lstrip()),g.start()+len(g[0].rstrip())]
            spans.extend([span]*groups[row["key"]].get(str(j),1))
        for word,span in zip(row["words"],spans,strict=True):
            word["glossRange"] = span
    return rows


if __name__=="__main__":
    rebuild()
