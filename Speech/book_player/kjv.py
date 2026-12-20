"""Attach the published Bible's chapter references and multiword gloss ranges."""
from functools import lru_cache
import re

from ..native import require
from .catalog import checked


def gloss_reader():
    """Resolve the historical forms without substituting modern spellings."""
    from tools.editorial_language import TOKEN, WORD
    from tools.kjv_archive import load_register

    language,_ = load_register("0.10-kjv.285")

    @lru_cache(maxsize=16384)
    def form(token):
        if token.startswith("{{"):
            return token[2:-2]
        if WORD.fullmatch(token):
            return language.word(token.rstrip(":"))[0]+(":" if token.endswith(":") else "")
        return token

    def slots(entry):
        forms = []
        for token in TOKEN.findall(entry["analysis"]):
            if token in ".!?;,:" and forms:
                forms[-1] += token
            else:
                forms.append(form(token))
        words = list(re.finditer(r"\S+",entry["text"]))
        labels = re.finditer(r"[^·\s](?:[^·]*[^·\s])?",entry["gloss"])
        result = {}
        for part,label in zip(forms,labels,strict=True):
            group = words[len(result):len(result)+len(part.split())]
            surface = " ".join(w[0] for w in group)
            require(language.maxima(surface)==language.maxima(part),
                    "Check historical word grouping at "+entry["reference"])
            for word in group:
                result[word.start()] = list(label.span())
        require(len(result)==len(words),"Incomplete gloss at "+entry["reference"])
        return result
    return slots


def verses(folder,book,manifest):
    """Use the ledger only for its own edition, after comparing all three texts."""
    path = (folder/"complete-translation-ledger.json").resolve()
    if not path.is_relative_to(folder) or not path.is_file():
        return {}
    require(path.stat().st_size<=128*1024**2,"Bible ledger exceeds the import limit")
    ledger = checked(path,manifest["ledgerSha256"])
    entries = ledger["units"]
    require(manifest["pages"]==book.pages and manifest["verses"]==len(entries)==len(book.units)
            and ledger["version"]==manifest["version"],"Bible edition and ledger disagree")
    groups = gloss_reader() if ledger["version"]=="0.10-kjv.285" else None
    result = {}
    for unit,entry in zip(book.units.values(),entries,strict=True):
        ref = entry["reference"]
        require((unit.text,unit.gloss,unit.source)==(entry["text"],entry["gloss"],entry["source"])
                and ref.endswith(f' {entry["chapter"]}:{entry["verse"]}'),
                "Bible verse disagrees with the manuscript at "+ref)
        meta = dict(chapter=ref.rsplit(":",1)[0],verseReference=ref)
        if groups and len(unit.text.split())!=unit.gloss.count("·")+1:
            meta["kjvGlossSlots"] = groups(entry)
        result[unit.key] = meta,unit
    return result
