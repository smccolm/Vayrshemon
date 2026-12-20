"""Build the reusable Canterbury register and its four-column source concordance."""

from tools.chaucer_source import ROOT, WORK, BOOK, CACHE, TITLE, HASH, read, save
from tools.chaucer_examples import CHOICES, FIGURES, RULES
from tools.translation_policy import check_name, validate_edition
from tools.editorial_language import TOKEN
from tools.dictionary_rows import collate
from tools.unta_language import quantity, semantic_key
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import re
import pickle

DATE = "2026-12-17"
NAME = TITLE + " - Reference Supplement"
SUP = ROOT / "Saves" / NAME
SW = SUP / "Working"
SC = CACHE / "reference"
PACKAGE = ROOT / "data/language/chaucer-tales"
SOURCE = BOOK / (BOOK.name + ".vay")


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def load_into(lang, package=None):
    package = PACKAGE if package is None else Path(package)
    manifest = read(package / "manifest.json")
    for file, digest in manifest["files"].items():
        if sha(package / file) != digest:
            raise ValueError(f"Changed register file {file}")
    chart = read(ROOT / "Saves/Archive/Shakespeare Project 0.13/Language/orthography.json")["romanBySlot"]
    for c in ("Õ", "Ô"):
        lang.roman.setdefault(c, chart[c])
    inherited = read(package / "witness-vocabulary.json.gz")
    new = read(package / "lexicon.json")["entries"]
    for key, e in new.items():
        if key in lang.lexicon and lang.lexicon[key]["form"] != e["form"]:
            raise ValueError(("Conflicting form in Canterbury register", key))
    aliases = {}
    for key, e in inherited.items():
        if key in lang.lexicon and lang.lexicon[key]["form"] != e["form"]:
            aliases[key] = "chaucer_witness_" + key
            key = aliases[key]
            if key in lang.lexicon and lang.lexicon[key]["form"] != e["form"]:
                raise ValueError(("Conflicting manuscript alias", key))
        if key not in lang.lexicon:
            lang.lexicon[key] = e
            lang.glosses[key] = e["label"]

    def adjust(x):
        if not aliases.keys() & set(x["keys"]):
            return
        x["witnessAnalysis"] = x["analysis"]
        x["analysis"] = re.sub(r"[A-Za-z_][A-Za-z_-]*", lambda m: aliases.get(m[0], m[0]), x["analysis"])
        x["keys"] = [aliases.get(k, k) for k in x["keys"]]

    for key, e in new.items():
        adjust(e["example"])
        for field in ("derivationKeys", "related"):
            e[field] = [aliases.get(k, k) for k in e.get(field, [])]
        lang.lexicon[key] = e
        lang.glosses[key] = e["label"]
    rules = read(package / "grammar.json")["rules"]
    for item in rules.values():
        adjust(item["example"])
    return rules


# Keep the local form in the witness. Redirect name lookup to the principal
# entry instead of proposing the tagging artifact "V" as a personal name.
VARIANT = "ct_name_v"
CANON = "ct_name_nebuchadnezzar"
PREFER = {
    "ct_name_chaucer": 1,
    "ct_name_canterbury": 93,
    "ct_pilgrim_shower": 78,
    "ct_spring_rain": 80,
    "ct_inn": 100,
    "ct_clerk_scholar": 3386,
    "cunning": 3386,
    "ct_cunt": 3387,
    "ct_name_gamelyn": 22864,
    "ct_shrine": 91,
    "ct_reeve": 14,
    "ct_miller_grain": 12,
    "tale": 3,
    "wood": 83,
    "learn": 387,
    "teach": 387,
    "iron": 579,
    "gold": 579,
    "ct_tale_start": 74,
}
POS = {
    "ct_bathe_noun": "verb",
    "ct_concerning_noun": "adposition",
    "ct_toward_noun": "adposition",
    "ct_sheer_noun": "modifier",
    "ct_indict_noun": "verb",
    "ct_unsown_noun": "modifier",
    "ct_dignified_noun": "modifier",
    "ct_curly_noun": "modifier",
    "ct_wonderfully_noun": "adverb",
    "ct_cloisterless_noun": "modifier",
}
MEANINGS = {
    "ct_bathe_noun": "To soak or wash, as rain soaks the veins of a plant.",
    "ct_name_v": "A second manuscript form for Nebuchadnezzar at TXT 9194. Use the main name entry for future readings.",
    "ct_shipman_noun": "A sailor, here one of the pilgrims who tells a tale.",
    "ct_mail_shirt_noun": "A flexible coat of metal links worn for protection.",
    "ct_tournament_field_noun": "Enclosed ground where knights meet in combat.",
    "ct_unsown_noun": "Left without seed, of the neglected fields in Gamelyn.",
    "ct_holy_water_noun": "Blessed water used for sprinkling. Gamelyn uses the gesture in parody.",
    "ct_sapling_noun": "A young tree or its slender stem, used as a staff here.",
    "ct_cloisterless_noun": "Away from the enclosure of a monastery.",
    "ct_licensed_beggar_noun": "A friar allowed to beg in a particular district.",
    "ct_wastel_bread_noun": "Fine bread made from sifted wheat flour.",
    "ct_a_noun": "The letter A, crowned on the brooch of the Prioress.",
    "ct_baldric_noun": "A belt worn across the body.",
    "ct_pillow_case_noun": "A covering for a pillow, offered as a relic by the Pardoner.",
    "ct_cop_noun": "The top or tip of a projecting part, here the nose.",
    "ct_franklin": "A free landholder of means, outside the titled nobility.",
}


def build():
    from Speech.engine.composition import reading

    SC.mkdir(parents=True, exist_ok=True)
    SW.mkdir(parents=True, exist_ok=True)
    package = PACKAGE
    package.mkdir(parents=True, exist_ok=True)
    proof = read(WORK / "proof.json")
    assert proof["sha256"] == sha(SOURCE) and proof["sourceSha256"] == HASH
    d = read(WORK / "used-vocabulary.json.gz")
    additions = read(WORK / "dictionary-additions.json")["entries"]
    names = read(WORK / "name-register.json")
    numbers = read(WORK / "number-register.json")
    units = read(WORK / "ledger.json.gz")["units"]
    assert len(units) == proof["units"]
    validate_edition(units, d)
    pages = {k: s["leftPage"] for s in read(WORK / "page-index.json")["spreads"] for k in s["unitIds"]}
    lang = pickle.load(open(CACHE / "lang.pkl", "rb"))
    lang.lexicon.update(d)
    lang.glosses.update({k: t["label"] for k, t in d.items()})

    def native(a):
        obj = lang.compile(a, initial=False)
        return dict(analysis=a, roman=lang.reading(obj["text"]), **obj)

    def witness(x):
        return dict(
            passage=x["id"],
            section=x["chapter"],
            reference=x["reference"],
            line=x["sourceLine"],
            page=pages[x["id"]],
            analysis=x["analysis"],
            initial=x["initial"],
            text=x["text"],
            roman=x["transliteration"],
            gloss=x["gloss"],
            english=x["source"],
            keys=x["keys"],
        )

    bykey = defaultdict(list)
    freq = Counter()
    forms = defaultdict(Counter)
    spellings = defaultdict(Counter)
    byid = {x["id"]: x for x in units}
    for x in units:
        freq.update(x["keys"])
        for k in set(x["keys"]):
            bykey[k].append(x)
        for tok in TOKEN.findall(x["analysis"]):
            k = tok.partition(":")[0]
            if k in d:
                forms[k][tok.rstrip(":")] += 1
    assert set(freq) == set(d)
    for ln, ts in read(WORK / "token-review.json.gz"):
        for w, lemma, tag, inf, how, sense, target, ref in ts:
            if target:
                for k in {tok.partition(":")[0] for tok in target.split()} & additions.keys():
                    spellings[k][w] += 1

    if (WORK / "reading-review.json").exists():
        for k, spelling in {
            "ct_catour": "catour",
            "ct_gaol_delivery": "deliveraunce",
            "ct_staff_blow": "strokes",
            "ct_name_philippians": "Philipenses",
            "ct_wicket": "wicket",
            "ct_meetinghall_noun": "moot-halle",
            "ct_mournfully_noun": "dolfully",
            "ct_barefoot_noun": "Barfoot",
            "ct_pantry_noun": "pantrye",
            "ct_prior": "priours priour",
            "ct_manhandle": "handelen handeled handled",
            "ct_judge": "Iustice Iustice",
            "ct_furthermore_adverb": "Furthermore",
            "ct_indict_noun": "endite",
            "ct_warden_noun": "wardeynes",
            "ct_inquire_verb": "enquered",
        }.items():
            for word in spelling.split():
                assert any(word in u["source"] for u in bykey[k]), (k, word)
                spellings[k][word] += 1

    def example(k):
        def score(x):
            return (
                x["sourceLine"] != PREFER.get(k),
                x["kind"] not in ("verse", "prose"),
                x["source"][-1] not in ".?!;",
                abs(9 - len(x["keys"])),
                x["sourceLine"],
            )

        return witness(min(bykey[k], key=score))

    groups = []
    related = defaultdict(set)
    usage = defaultdict(list)

    def edges(a, b):
        if a != b and b in d:
            related[a].add(b)
            related[b].add(a)

    for n, line in enumerate(CHOICES.splitlines(), 1):
        label, ks, meaning = line.split("|")
        keys = ks.split()
        assert set(keys) <= d.keys()
        gid = "choice-" + str(n)
        groups.append(dict(id=gid, keys=keys, meaning=meaning, label=label))
        for k in keys:
            usage[k].append(gid)
            for j in keys:
                edges(k, j)
    for k, e in additions.items():
        for j in e["derivationKeys"]:
            edges(k, j)
    edges(CANON, VARIANT)
    for name, entry in names.items():
        check_name(entry["entry"], entry["aliases"])
        if entry["key"] == VARIANT:
            entry.update(referent="Nebuchadnezzar", preferred=CANON, scope="TXT 9194")
    aliases = {e["key"]: e["aliases"] for e in names.values()}
    rows = []
    entries = {}
    linked = {}
    pron = {}
    senses = []
    inflected = {}

    def add(chapter, key, src, obj):
        rows.append(
            dict(
                id=key,
                chapter=chapter,
                source=src,
                reference=str(len(rows) + 1),
                **{f: obj[f] for f in ("analysis", "gloss", "keys", "text")},
            )
        )

    order = sorted(d, key=lambda k: (collate(d[k]["form"]), k))
    for k in order:
        e = d[k]
        x = example(k)
        prop = e["pos"] == "proper"
        label = e["label"] if k != VARIANT else "Nebuchadnezzar · variant"
        meta = {
            f: e[f]
            for f in ("form", "roman", "meaning", "origin", "derivationKeys", "derivation", "referent", "pos")
            if f in e
        }
        if k == VARIANT:
            meta.update(referent="Nebuchadnezzar", preferred=CANON)
        meta.update(
            key=k,
            label=label,
            example=x,
            usage=usage[k],
            related=sorted(related[k]),
            passages=[u["id"] for u in bykey[k]],
            occurrences=freq[k],
            aliases=aliases.get(k, []),
        )
        if k not in additions:
            linked[k] = meta
            continue
        assert meta["form"] == additions[k]["form"]
        pos = POS.get(k, e["pos"])
        endings = Counter()
        for tok, count in forms[k].items():
            for suffix in tok.split(":")[1:]:
                endings[suffix] += count
        if (
            pos == "noun"
            and endings.keys() & {"pa", "pr", "pp", "fu", "imp", "cv", "inf", "perf", "prog"}
            and not endings.keys() & {"pl", "g", "d", "a"}
        ):
            pos = "verb"
        meaning = MEANINGS.get(k, meta["meaning"])
        if meaning == label + " (" + e["pos"] + ")":
            variants = ", ".join(w for w, m in spellings[k].most_common(4))
            meaning = (
                label[0].upper() + label[1:] + "." + (" Middle English " + variants + "." if variants else "")
            )
        if prop and k != VARIANT:
            variants = ", ".join(w for w in meta["aliases"] if w.casefold() != label.casefold())
            meaning = (
                label
                + ". "
                + e["derivation"]
                + "."
                + (" Source forms include " + variants + "." if variants else "")
            )
        meta.update(
            pos=pos,
            meaning=meaning,
            status="manuscript variant" if k == VARIANT else "provisional",
            spellings=dict(spellings[k]),
        )
        sounds = [reading(q) for q in meta["form"].split()]
        ipa = " ".join(s[0] for s in sounds)
        assert ipa and meta["roman"] == lang.reading(e["form"]), k
        meta["ipa"] = ipa
        pron[k] = dict(roman=meta["roman"], ipa=ipa, slots=sum((s[1] for s in sounds), []))
        inflected[k] = [dict(uses=m, **native(tok)) for tok, m in forms[k].most_common()]
        entries[k] = meta
        senses.append(
            dict(
                id=k,
                form=e["form"],
                roman=e["roman"],
                pos=pos,
                label=label,
                meaning=meaning,
                example=x["text"],
                exampleEnglish=x["english"],
                exampleGloss=x["gloss"],
                exampleAnalysis=x["analysis"],
                examplePassage=x["passage"],
                source=TITLE,
                origin=e["origin"],
                status=meta["status"],
            )
        )
        add("Dictionary", "d." + k, label + " · " + pos, native(k))
        add("Dictionary", "x." + k, x["english"], x)
    combined = {**entries, **linked}
    assert set(combined) == set(d)
    assert all(k in combined[j]["related"] for k, m in combined.items() for j in m["related"])
    for g in groups:
        add("Thesaurus", "g." + g["id"], g["label"] + ". " + g["meaning"], native(" , ".join(g["keys"])))
        for k in g["keys"]:
            q = combined[k]["example"]
            add("Thesaurus", g["id"] + "." + k, q["english"], q)
    idioms = []
    for ln, label, phrase, meaning in FIGURES:
        x = witness(byid["CT%05d" % ln])
        assert phrase in x["analysis"]
        entry = dict(id="idiom-" + str(ln), label=label, meaning=meaning, phrase=native(phrase), example=x)
        idioms.append(entry)
        add("Idioms", entry["id"] + "a", label + ". " + meaning, entry["phrase"])
        add("Idioms", entry["id"] + "b", x["english"], x)
    rules = {}
    for key, ln, text in RULES:
        x = witness(byid["CT%05d" % ln])
        rules[key] = dict(rule=text, example=x)
        add("Grammar", "r." + key, text, x)
    numrefs = {}
    for k, (n, role, den, mode, form) in numbers.items():
        assert (
            k == semantic_key(n, role, den, notation=mode)
            and quantity(n, role, den, notation=mode)["form"] == form == d[k]["form"]
        )
        numrefs[k] = dict(
            value=n,
            denominator=den,
            function=role,
            notation=mode,
            form=form,
            occurrences=freq[k],
            passages=combined[k]["passages"],
        )
        x = combined[k]["example"]
        add("Unta", "n." + k, equivalent(k, d, role), native(k))
        add("Unta", "u." + k, x["english"], x)
    assert sum(v["occurrences"] for v in numrefs.values()) == sum(proof["quantityUses"].values())
    assert len(rows) == len(set(v["id"] for v in rows))
    validate_edition(rows, d)
    save(SW / "ledger.json.gz", dict(units=rows))
    save(SW / "used-vocabulary.json.gz", d)
    reg = dict(
        title=TITLE, date=DATE, sourceSha256=HASH, ledgerSha256=sha(WORK / "ledger.json.gz"), entries=entries
    )
    save(SW / "register.json.gz", dict(**reg, linked=linked, groups=groups, idioms=idioms, rules=rules))
    save(package / "lexicon.json", reg)
    save(package / "witness-vocabulary.json.gz", {k: v for k, v in d.items() if k not in entries})
    save(package / "native-names.json", dict(source=TITLE, entries=names, preferred={VARIANT: CANON}))
    save(package / "grammar.json", dict(register=TITLE, rules=rules))
    save(package / "idioms.json", dict(source=TITLE, entries=idioms))
    save(
        package / "pronunciation.json",
        dict(method="Provisional readings from the Vayrshemon chart", entries=pron),
    )
    save(package / "forms.json.gz", inflected)
    save(package / "unta.json", numrefs)
    save(
        package / "sense-distinctions.json",
        dict(groups=groups, linked={k: linked[k] for k in linked if usage[k] or related[k]}),
    )
    save(
        SW / "chaucer-senses.json.gz",
        dict(entries=senses, ledgerSha256=reg["ledgerSha256"], lexiconSha256=sha(package / "lexicon.json")),
    )
    manifest = dict(
        date=DATE,
        source=TITLE,
        status="Provisional register. Preserve manuscript variants in quotations.",
        nativeSha256=proof["sha256"],
        ledgerSha256=reg["ledgerSha256"],
        entries=len(entries),
        newNames=sum(t["pos"] == "proper" for t in entries.values()),
        names=len(names),
        idioms=len(idioms),
        groups=len(groups),
        rules=len(rules),
        untaUses=sum(freq[k] for k in numbers),
        forms=sum(map(len, inflected.values())),
        rows=len(rows),
        files={p.name: sha(p) for p in package.glob("*.json*") if p.name != "manifest.json"},
    )
    save(package / "manifest.json", manifest)
    print({k: v for k, v in manifest.items() if k != "files"}, flush=True)
    fresh = pickle.load(open(CACHE / "lang.pkl", "rb"))
    assert load_into(fresh) == rules
    assert load_into(fresh) == rules
    for k, v in combined.items():
        x = v["example"]
        assert fresh.compile(x["analysis"], initial=x["initial"])["text"] == x["text"], k
    print("Verified reloaded register and all examples", flush=True)


def equivalent(k, d, role):
    return d[k]["label"] + " · " + role


if __name__ == "__main__":
    build()
