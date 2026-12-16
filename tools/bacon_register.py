"""Source-cited philosophical vocabulary and its shared four-column reference book."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import gzip, json, re, sys
from tools.bacon_source import BOOK, WORK, ROOT, CACHE, HASH, table, TITLE
from tools.bacon_literary import read
from tools.galileo_working import save

SAVES = BOOK.parent
NAME = "The Advancement of Learning - Reference Supplement"
SUP = SAVES / NAME
SW = SUP / "Working"
SC = CACHE / "reference"
PACKAGE = ROOT / "data/language/bacon-prose"
DATE = "2026-12-16"


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def load_into(language, package=PACKAGE):
    package = Path(package)
    entries = read(package / "lexicon.json")["entries"]
    auxiliary = read(package / "definition-vocabulary.json")
    supply = package / "witness-vocabulary.json.gz"
    if supply.exists():
        auxiliary.update(read(supply))
    chart = read(ROOT / "Saves/Archive/Shakespeare Project 0.13/Language/orthography.json")["romanBySlot"]
    # The historical 0.13 language has two fewer chart slots. Extend this instance only.
    for c in ("Õ", "Ô"):
        language.roman.setdefault(c, chart[c])
    for k, e in entries.items():
        old = language.lexicon.get(k)
        if old and old["form"] != e["form"]:
            raise ValueError(("Conflicting Bacon reading", k))
    aliases = {}
    for k, e in auxiliary.items():
        old = language.lexicon.get(k)
        if old and old["form"] != e["form"]:
            aliases[k] = "bacon_witness_" + k
            k = aliases[k]
        if k not in language.lexicon:
            language.lexicon[k] = e
            language.glosses[k] = e["label"]
        assert language.lexicon[k]["form"] == e["form"]
    for k, e in entries.items():
        for field in ("definition", "example"):
            x = e[field]
            if aliases.keys() & set(x["keys"]):
                x["witnessAnalysis"] = x["analysis"]
                x["analysis"] = " ".join(
                    aliases.get(a, a) + b + c for a, b, c in (t.partition(":") for t in x["analysis"].split())
                )
                x["keys"] = [aliases.get(a, a) for a in x["keys"]]
        language.lexicon[k] = e
        language.glosses[k] = e["label"]
    return read(package / "grammar.json")["rules"]


def entry_data(path):
    from tools.bacon_working import language
    from tools.dictionary_rows import collate
    from tools.translation_policy import validate_edition
    import tools.bacon_definitions as bd
    from Speech.engine.composition import reading

    for p in (SW, SC):
        p.mkdir(parents=True, exist_ok=True)
    draft = path != WORK
    pages = (
        {}
        if draft
        else {k: s["leftPage"] for s in read(WORK / "page-index.json")["spreads"] for k in s["unitIds"]}
    )
    u = read(path / "ledger.json.gz")["units"]
    d = read(path / "used-vocabulary.json.gz")
    df = read(CACHE / "definition-draft.json")
    extras = read(CACHE / "definition-aux.json")
    assert not read(CACHE / "definition-todo.json")
    lang = language()
    for k, e in {**extras, **d}.items():
        lang.lexicon[k] = e
        lang.glosses[k] = e["label"]

    def row(a, initial=False):
        obj = lang.compile(a, initial=initial)
        return dict(analysis=a, **obj, roman=lang.reading(obj["text"]))

    def witness(x):
        return dict(
            passage=x["id"],
            section=x["chapter"],
            reference=x["reference"],
            page=pages.get(x["id"]),
            analysis=x["analysis"],
            text=x["text"],
            roman=lang.reading(x["text"]),
            gloss=x["gloss"],
            english=x["source"],
            keys=x["keys"],
        )

    bykey = defaultdict(list)
    byid = {}
    for x in u:
        byid[x["id"][4:]] = x
        for k in set(x["keys"]):
            bykey[k].append(x)
    groups = []
    groupindex = defaultdict(list)
    links = defaultdict(set)
    for i, line in enumerate(table("word-choices.txt"), 1):
        if not line:
            continue
        title, members, note = line.split(" | ")
        keys = members.split()
        gid = "choice-" + str(i)
        assert all(k in bykey for k in keys), (title, keys)
        groups.append(dict(id=gid, label=title, keys=keys, meaning=note))
        for k in keys:
            groupindex[k].append(gid)
            links[k].update(j for j in keys if j != k)
    entries = {}
    sounds = {}
    senses = []
    lex = {}
    rows = []

    def add(chapter, key, src, obj):
        rows.append(
            dict(
                id=key,
                chapter=chapter,
                source=src,
                **{f: obj[f] for f in ("text", "gloss", "analysis", "keys")},
            )
        )

    def best(k):
        pref = {
            "bac_onym_london": "0007.001",
            "bac_onym_holborn": "0009.001",
            "bac_learning": "0003.001",
            "bac_proficience": "0003.001",
            "bac_advancement": "0003.001",
            "bac_intricate": "0430.003",
            "bac_onym_bacon": "0001.001",
            "bac_onym_francis": "0001.001",
        }

        def score(x):
            return (
                x["id"][4:] != pref.get(k),
                bool(re.search("〈|•|◊|…", x["source"])),
                not x["source"].endswith((".", "?", "!", ";")),
                abs(13 - len(x["keys"])),
                x["id"],
            )

        return witness(min(bykey[k], key=score))

    additions = sorted((k for k in d if k.startswith("bac_")), key=lambda k: (collate(d[k]["form"]), k))
    for k in additions:
        for j in set(df[k]["keys"] + list(d[k].get("derivationKeys", []))):
            if (
                j in d
                and j != k
                and not j.startswith("unta_")
                and j
                not in {
                    "and",
                    "as",
                    "or",
                    "for",
                    "in",
                    "be",
                    "to",
                    "name",
                    "of",
                    "person",
                    "thing",
                    "by",
                    "from",
                    "with",
                    "about",
                    "other",
                    "a",
                    "at",
                    "which",
                    "not",
                    "he",
                    "it",
                    "on",
                    "that",
                    "there",
                    "into",
                    "one",
                    "what",
                    "out",
                    "how",
                    "no",
                    "without",
                    "before",
                    "than",
                    "only",
                }
            ):
                links[k].add(j)
                links[j].add(k)
    # The graph also holds established words occurring in definitions or comparison groups.
    for k in additions + sorted(links.keys() - set(additions)):
        x = best(k)
        e = d[k]
        meaning = e["meaning"].strip()
        meta = dict(
            e,
            key=k,
            example=x,
            usage=groupindex[k],
            related=sorted(links[k]),
            passages=[s["id"] for s in bykey[k]],
        )
        if k not in df:
            lex[k] = meta
            continue
        obj = row(df[k]["analysis"])
        assert obj["text"] == df[k]["text"] and k not in obj["keys"]
        meta["definition"] = obj
        parts = [reading(z) for z in e["form"].split()]
        phon = " ".join(t[0] for t in parts)
        slots = sum([t[1] for t in parts], [])
        assert phon and lang.reading(e["form"]) == e["roman"], (k, e["roman"], lang.reading(e["form"]))
        sounds[k] = dict(ipa=phon, slots=slots, roman=e["roman"])
        meta["ipa"] = phon
        if k.startswith("bac_onym_"):
            typ = bd.CLASSES.get(e["label"], "person")
            if " in Bacon’s account." in meaning or e.get("origin") == "Established native form":
                typ = {"bac_god": "deity", "thing": "mythological figure"}.get(typ, typ)
                if e["label"] in ("Stoic", "Epicurean", "Pythagorean"):
                    typ = "philosophical school or adherent"
                meaning = e["label"] + " · " + typ
            meta["meaning"] = meaning
        entries[k] = meta
        senses.append(
            dict(
                id=k,
                form=e["form"],
                roman=e["roman"],
                label=e["label"],
                pos=e["pos"],
                meaning=meaning,
                definition=obj["text"],
                gloss=obj["gloss"],
                definitionAnalysis=obj["analysis"],
                example=x["text"],
                exampleEnglish=x["english"],
                exampleGloss=x["gloss"],
                exampleAnalysis=x["analysis"],
                examplePassage=x["passage"],
                source=TITLE,
                origin=e["origin"],
            )
        )
        add("Dictionary", "d." + k, e["label"] + " · " + e["pos"], row(k))
        add("Dictionary", "f." + k, meaning, obj)
        add("Dictionary", "x." + k, x["english"], x)
    combined = {**entries, **lex}
    for g in groups:
        add("Thesaurus", "g." + g["id"], g["label"] + " — " + g["meaning"], row(" , ".join(g["keys"])))
        for k in g["keys"]:
            x = combined[k]["example"]
            add("Thesaurus", g["id"] + "." + k, x["english"], x)
    idioms = []
    for i, s in enumerate(table("figures-of-speech.txt"), 1):
        if not s:
            continue
        ref, lab, phrase, sense, meaning = s.split(" | ")
        x = witness(byid[ref])
        code = "idiom-" + ref
        title = row(phrase)
        explain = row(sense)
        assert set(title["keys"]) & set(x["keys"])
        idioms.append(dict(id=code, label=lab, meaning=meaning, phrase=title, definition=explain, example=x))
        for part, ob, src in [("a", title, lab), ("b", explain, meaning), ("c", x, x["english"])]:
            add("Idioms", code + part, src, ob)
    rules = {}
    for key, ref, text in [
        (
            "native-names",
            "0007.001",
            "Give each place a native name. London joins river and crown in its native name. Place the locative particle after the whole name.",
        ),
        (
            "ownership",
            "0001.001",
            "Attach the genitive ending to the end of the personal name. The numeral precedes the plural noun.",
        ),
        ("recipient", "0005.001", "The dative can express the recipient of a dedication by itself."),
        (
            "compound",
            "0003.001",
            "Attach the genitive to the full compound for cultivated learning. Its two dependent nouns distinguish progress from promotion.",
        ),
        (
            "comparison",
            "0264.004",
            "Mark the standard of comparison with koiv even where early English prints “then”.",
        ),
        (
            "multiplicity",
            "0757.002",
            "The multiplicative counts repetitions of throwing. Keep it distinct from a cardinal quantity of objects.",
        ),
        (
            "purpose",
            "0608.008",
            "Express the supporting action as a verb when English uses “second” for assistance.",
        ),
        (
            "fraction",
            "0951.005",
            "Use a fraction when naming a share of time. An ordinal by itself names a place in a series.",
        ),
        (
            "reversal",
            "0107.004",
            "The reversed order of certainty and doubt carries the contrast. Preserve both repetitions.",
        ),
        (
            "imager",
            "0421.016",
            "The agent ending identifies the person imagining. Its genitive can mark that person’s body.",
        ),
        ("verb", "0608.007", "Use the causative to express bringing the affections to obey reason."),
        (
            "address",
            "0264.004",
            "The speaker includes himself in the exhortation, retaining the first person plural.",
        ),
    ]:
        x = witness(byid[ref])
        rules[key] = dict(rule=text, example=x)
        add("Grammar", "r." + key, text, x)
    validate_edition(rows, {**extras, **d})
    assert len(rows) == len({x["id"] for x in rows})
    assert all(k in combined[j]["related"] for k, e in combined.items() for j in e["related"])
    print(
        "Entries, cross-references, groups, idioms, language examples, native rows",
        len(entries),
        sum(len(e["related"]) for e in combined.values()) // 2,
        len(groups),
        len(idioms),
        len(rules),
        len(rows),
        flush=True,
    )
    out = SC if draft else SW
    save(out / "ledger.json.gz", dict(units=rows))
    save(
        out / "used-vocabulary.json.gz",
        {
            k: dict(lang.lexicon[k], label=lang.glosses[k])
            for k in sorted(set(k for x in rows for k in x["keys"]))
        },
    )
    reg = dict(
        title=TITLE, date=DATE, sourceSha256=HASH, ledgerSha256=sha(path / "ledger.json.gz"), entries=entries
    )
    save(out / "register.json.gz", dict(**reg, linked=lex, groups=groups, idioms=idioms, rules=rules))
    if draft:
        return
    PACKAGE.mkdir(parents=True, exist_ok=True)
    save(PACKAGE / "lexicon.json", reg)
    save(PACKAGE / "definition-vocabulary.json", extras)
    save(PACKAGE / "witness-vocabulary.json.gz", {k: e for k, e in d.items() if k not in entries})
    save(PACKAGE / "grammar.json", dict(register=TITLE, rules=rules))
    save(
        PACKAGE / "pronunciation.json",
        dict(source=TITLE, method="Vayrshemon chart readings, provisional", entries=sounds),
    )
    save(PACKAGE / "sense-distinctions.json", dict(groups=groups, linked=lex))
    save(PACKAGE / "idioms.json", dict(source=TITLE, entries=idioms))
    save(
        PACKAGE / "native-names.json",
        dict(source=TITLE, entries={k: e for k, e in entries.items() if e["pos"] == "proper"}),
    )
    save(
        PACKAGE / "manifest.json",
        dict(
            date=DATE,
            source=TITLE,
            ledgerSha256=reg["ledgerSha256"],
            entries=len(entries),
            groups=len(groups),
            idioms=len(idioms),
            files={p.name: sha(p) for p in PACKAGE.glob("*.json*") if p.name != "manifest.json"},
        ),
    )
    save(
        SW / "bacon-senses.json.gz",
        dict(entries=senses, ledgerSha256=reg["ledgerSha256"], lexiconSha256=sha(PACKAGE / "lexicon.json")),
    )
    verify = language()
    assert load_into(verify) == rules
    for k, e in entries.items():
        assert verify.lexicon[k]["form"] == e["form"]
        assert verify.compile(e["definition"]["analysis"], initial=False)["text"] == e["definition"]["text"]
    print("Register load and definitions verified")


if __name__ == "__main__":
    entry_data(CACHE / "proofing" if "--draft" in sys.argv else WORK)
