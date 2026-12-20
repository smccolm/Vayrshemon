"""Rebuild the Book Player's gloss inventories from reviewed ledgers."""
from collections import defaultdict
from copy import copy
from functools import lru_cache
import json
from pathlib import Path

from tools.editorial_language import EditorialLanguage, TOKEN, WORD
from ..engine.columns import MULTIWORD, gloss_key
from ..native import ROOT, require
from .catalog import checked


def readings(current=None):
    if current is None:
        current = EditorialLanguage(ROOT/"Saves/Archive/Shakespeare Project 0.13/Language")
        # Some earlier readings (e.g. mermaid) have a different number of words.
        earlier = copy(current)
        base = ROOT/"data/language/later-dramatic-0.13/lexicon.json"
        earlier.lexicon = {**current.lexicon, **json.loads(base.read_bytes())["entries"]}
        languages = (current,earlier)
    else:
        languages = (current,)

    @lru_cache(maxsize=None)
    def options(token):
        if token.startswith("{{"):
            return {token[2:-2]}
        if not WORD.fullmatch(token):
            return {token}
        return {lang.word(token.rstrip(":"))[0]+(":" if token.endswith(":") else "")
                for lang in languages}

    def groups(entry):
        choices = []
        for token in TOKEN.findall(entry["analysis"]):
            if token in ".!?;,:" and choices:
                choices[-1] = {x+token for x in choices[-1]}
            else:
                choices.append(options(token))
        words = entry["text"].split()
        start = 0
        for forms,slot in zip(choices,entry["gloss"].split("·"),strict=True):
            matches = set()
            for form in forms:
                width = len(form.split())
                surface = " ".join(words[start:start+width])
                if surface in (form,current.maxima(form)):
                    matches.add((surface,width))
            require(len(matches)==1,"Check native alignment at "+entry["id"])
            surface,width = matches.pop()
            if width>1:
                yield gloss_key(slot.strip()), surface.rstrip(".,;:!?")
            start += width
        require(start==len(words),"Unmatched written words at "+entry["id"])
    return groups


def rebuild_idioms():
    """Match each subject, entry and example to its published native and gloss text."""
    from tools.astronomical_register import load_into
    from tools.vayrshemon_idioms import FOLDER, TITLE, language_set, manuscript
    from ..native import open_book
    from .gloss import IDIOM_GROUPS
    from .import_book import IDIOM_EDITION

    book = open_book(FOLDER/(TITLE+".vay"))
    require(book.sha256==IDIOM_EDITION,"Check the Idiom Inventory edition")
    language,historical = language_set()
    language.lexicon = {**historical.lexicon,**language.lexicon}
    load_into(language)
    groups = readings(language)
    subjects = manuscript()

    def analyses():
        for subject in subjects:
            yield [subject["head"]]
            for entry in subject["entries"]:
                yield [entry["head"],entry["definition"]["analysis"]]
                for example in entry["examples"]:
                    yield [example["analysis"]]

    inventory = defaultdict(set)
    # The title and introduction precede one pointer per subject.
    body = list(book.units.values())[2+len(subjects):]
    for unit,parts in zip(body,analyses(),strict=True):
        for text,gloss,analysis in zip(unit.text.split(": "),unit.gloss.split(": "),parts,strict=True):
            if len(text.split())!=gloss.count("·")+1:
                for label,surface in groups(dict(id=unit.key,text=text,gloss=gloss,analysis=analysis)):
                    inventory[label].add(surface)
    data = {label:sorted(forms) for label,forms in sorted(inventory.items())}
    IDIOM_GROUPS.write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8")


def rebuild_leviathan():
    from fractions import Fraction
    from tools.paradise_lost_working import HOBBES, load_language
    from tools.unta_language import semantic_key
    from .gloss import LEVIATHAN_GROUPS

    language,_ = load_language()
    numbers = checked(HOBBES/"unta-readings.json","41b74a24cc224ab718ed1868dcb2afa534dff73373748034fd496caa2f4b646c")
    for number in numbers:
        value = Fraction(number["value"])
        key = semantic_key(value.numerator,number["kind"],value.denominator,notation=number["notation"])
        language.lexicon.setdefault(key,dict(form=number["form"],pos="numeral"))
    ledger = checked(HOBBES/"ledger.json","b47d961aee694621fa2ea629042d8083464c785ff1c1fa9d39f32a5a3b23e066")
    groups = readings(language)
    inventory = defaultdict(set)
    for entry in ledger["units"]:
        if len(entry["text"].split())!=entry["gloss"].count("·")+1:
            for label,surface in groups(entry):
                inventory[label].add(surface)
    data = {label:sorted(forms) for label,forms in sorted(inventory.items())}
    LEVIATHAN_GROUPS.write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8")


def rebuild():
    folder = ROOT/"Saves/The Collected Works of William Shakespeare - Four-Column Progressive Edition v0.14"
    manifest = json.loads((folder/"edition-manifest.json").read_bytes())
    groups = readings()
    inventory = defaultdict(set)
    count = 0
    for work in manifest["works"]:
        path = folder/"Working/Ledgers"/Path(work["capitalizationLedger"]).name
        entries = checked(path,work["ledgerSha256"])["units"]
        require(len(entries)==work["units"],"Incorrect ledger length")
        for entry in entries:
            for gloss,surface in groups(entry):
                inventory[gloss].add(surface)
                count += 1
    data = {label:sorted(forms) for label,forms in sorted(inventory.items())}
    MULTIWORD.write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
    print(count,"multiword occurrences,",len(data),"glosses")


if __name__=="__main__":
    rebuild()
