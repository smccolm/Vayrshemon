"""Compose the four author-approved additions from the sealed dramatic vocabulary."""
import hashlib
import json
from pathlib import Path

from tools.editorial_language import EditorialLanguage, ROOT

PACKAGE = ROOT / "data/language/automation"
REGISTER = PACKAGE / "lexicon.json"
BOOK = ROOT / "Saves/Automation and artificial intelligence"
PIN = ROOT / "data/language/current.json"
PARENT = "79767b9725864b57d06dfdd6b5707ac79657d7dc981ae16adb70543036c3646c"
DATE = "2026-12-16"
TITLE = "Automation and artificial intelligence"
AUTHORITY = "Naraphim, vocabulary decision of 16 December 2026"
HOBBES = "Leviathan, Introduction, Hobbes_0161_65.3"

# The example sentences are editorial examples, never quotations from the witnesses.
READINGS = {
    "automaton": dict(
        label="automaton", aliases=["automata", "self-moving engine"],
        formation="self+move+engine", roman="irdajzhsünal",
        meaning="A device made to move by its own mechanism.",
        usage="Choose this word for the movement itself. A clockwork bird can spread its wings without doing a job for anyone.",
        definition="instrument which itself move:pr.",
        example="automaton its/wing:pl:a open:pa.",
        english="The automaton spread its wings.",
        sources=[HOBBES + " uses the phrase irdajzh’na sünalun, self-moving engines."],
        related=["robot", "automation"], roots=["self", "move", "engine"]),
    "automation": dict(
        label="automation", aliases=["automating", "self-working process"],
        formation="self+work:ev", roman="ef’irdãth",
        meaning="Arranging for work to proceed without someone directing each step.",
        usage="Name the process here. A gate that closes as the water rises is one way to put a task under automatic control.",
        definition="work which without new:m command continue:pr.",
        example="through automation gate close:psv:pr when water rise:pr.",
        english="Through automation the gate closes when the water rises.",
        sources=["Compare The Tempest, 00397a, the fish weir, and the idiom The gate keeps moon-time."],
        related=["robot", "automaton"], roots=["self", "work"]),
    "robot": dict(
        label="robot", aliases=["robots", "self-working instrument"],
        formation="self+work+instrument", roman="irdãthsünal",
        meaning="An instrument made to carry out a task without a hand guiding each movement.",
        usage="Choose this word for the worker. The task matters, whether the device takes a human shape or any other form.",
        definition="instrument which task:a without help of hand do:pr:can.",
        example="robot bell:a strike:pa while wepl sleep:pa.",
        english="The robot struck the bell while we slept.",
        sources=["Compare dãthsünal, tool, and sünal, instrument or engine."],
        related=["automaton", "automation", "artificial_intelligence"], roots=["self", "work", "instrument"]),
    "artificial_intelligence": dict(
        label="artificial intelligence", aliases=["AI", "A.I.", "robot alien baby", "robot + alien + baby"],
        formation="robot+foreign+young+child", roman="irdãthsünalvesnapônevpel",
        meaning="Artificial intelligence. A made intelligence understood as a child of a different origin, still learning.",
        usage="The author's calque is robot + alien + baby. Alien concerns origin. The last element, baby, names the being addressed.",
        definition="foreign:m young+child which by human hand:pl make:psv:pa and learn:pr:can.",
        example="artificial_intelligence our/song:a learn:pa and sing:pa.",
        english="The AI learned our song and sang it.",
        sources=["Compare vesnapô, foreign in origin, and nevpel, baby. The calque is the author's."],
        related=["robot"], roots=["robot", "foreign", "young", "child"]),
}


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8", newline="\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_into(language, package=PACKAGE):
    """Also usable from an independent edition or the later maritime register."""
    data = json.loads((Path(package)/"lexicon.json").read_bytes())
    for key, entry in data["entries"].items():
        if key in language.lexicon and any(language.lexicon[key].get(f) != entry[f]
                                           for f in ("form", "pos", "meaning")):
            raise ValueError("Conflicting automation sense: " + key)
        if language.reading(entry["form"]) != entry["roman"]:
            raise ValueError("Unexpected orthography: " + key)
    for key, entry in data["entries"].items():
        language.lexicon[key] = entry
        language.glosses[key] = entry["label"]
    return data["rules"]


def compose():
    pointer = json.loads(PIN.read_bytes())
    if pointer["forgeHead"] != PARENT:
        raise ValueError("Review derivations against the new parent first")
    lang = EditorialLanguage(ROOT / pointer["package"])
    entries = {}
    for key, spec in READINGS.items():
        form, gloss, keys = lang.word(spec["formation"])
        assert keys == spec["roots"] and lang.reading(form) == spec["roman"]
        assert key not in lang.lexicon and not any(x["form"] == form for x in lang.lexicon.values())
        entry = dict(form=form, roman=spec["roman"], pos="noun", label=spec["label"],
                     semanticId="lex."+key, meaning=spec["meaning"], usage=spec["usage"],
                     aliases=spec["aliases"], formation=spec["formation"], derivationKeys=keys,
                     derivationGloss=gloss, register="automation", origin=AUTHORITY,
                     status="author-approved", references=[AUTHORITY, *spec["sources"]], related=spec["related"])
        entries[key] = lang.lexicon[key] = entry
        lang.glosses[key] = spec["label"]
    for key, spec in READINGS.items():
        for field in ("definition","example"):
            analysis = spec[field]
            row = lang.compile(analysis)
            entry = entries[key]
            entry[field] = dict(analysis=analysis, text=row["text"], roman=lang.reading(row["text"]),
                                gloss=row["gloss"], english=spec["english" if field=="example" else "meaning"])
        assert any(h in entry["example"]["text"].split() for h in (entry["form"], lang.maxima(entry["form"])))
    rules = [
        "Qualifying stems precede the head. Number and case attach once at the end of the whole compound.",
        "In ef’irdãth, ef’ nominalizes self + work. Preserve the apostrophe and join it continuously in speech.",
        "In irdãthsünalvesnapônevpel, read irdãthsünal + vesnapô + nevpel. The head nevpel is young + child.",
        "Keep the historical phrase irdajzh’na sünalun in Hobbes. The single-word automaton is a later formation.",
        "Vīklon names an automatic consequence in mathematical prose. It remains a separate sense.",
    ]
    data = dict(title=TITLE, date=DATE, parentHead=PARENT, rules=rules, entries=entries)
    save(REGISTER, data)
    relative = REGISTER.relative_to(ROOT).as_posix()
    others = [r for r in pointer.get("registers", []) if r["path"] != relative]
    pointer["registers"] = others + [dict(path=relative, sha256=sha(REGISTER))]
    save(PIN, pointer)
    save(BOOK/"Working/dictionary-additions.json", dict(entries=entries))


if __name__ == "__main__":
    compose()
