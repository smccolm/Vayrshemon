from pathlib import Path
from tools import chaucer_source as src
import shutil
import hashlib

ROOT = src.ROOT
BASE = ROOT / "Saves"
ARCHIVE = BASE / "Archive/Previous editions/Before Chaucer reading review"
STAGE = src.CACHE / "reading-review"
PROG = src.BOOK.name
REF = src.TITLE + " - Reference Supplement"
PRINT = src.TITLE + " - Letter Print Edition"
PACKAGE = Path("data/language/chaucer-tales")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def snapshot():
    from tools.automation_indexes import PAGES

    assert (
        sha(src.BOOK / (PROG + ".vay")) == "31197d65b96662fb954829af717c0ee38d3ebf755014a6c56f203ddcfd9f1942"
    )
    assert (
        sha(BASE / PRINT / "The Canterbury Tales.vay")
        == "b6dc8424ed2cfb30cc2977dd2316337b8152bfcbda12c309027a225b3fc941b6"
    )
    assert (
        sha(BASE / REF / (REF + ".vay")) == "c2c57e9d0a59f9d1c08e447689283743106e9ec4b07d6e63166ffe3364c50df5"
    )
    paths = []
    for folder in [BASE / PROG, BASE / REF, BASE / PRINT, ROOT / PACKAGE]:
        paths.extend(p for p in folder.rglob("*") if p.is_file())
    paths.extend(PAGES.values())
    paths.extend(p for p in BASE.glob("Vayrshemon */Working/chaucer*") if p.is_file())
    paths.extend(p for p in BASE.glob("*/Working/chaucer-supplement.json") if p.is_file())
    paths.extend(p for p in BASE.glob("*/The Canterbury Tales.html") if p.is_file())
    assert not ARCHIVE.exists()
    digests = {}
    for p in sorted(set(paths)):
        rel = p.relative_to(ROOT)
        out = ARCHIVE / rel
        out.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(p, out)
        digests[rel.as_posix()] = sha(p)
        assert sha(out) == sha(p)
    src.save(ARCHIVE / "verified-files.json", digests)
    print("Archived", len(digests))


def stage():
    src.BOOK = STAGE / "Saves" / PROG
    src.WORK = src.BOOK / "Working"
    src.WORK.mkdir(parents=True, exist_ok=True)
    from tools import chaucer_register as cr

    cr.SUP = STAGE / "Saves" / REF
    cr.SW = cr.SUP / "Working"
    cr.PACKAGE = STAGE / PACKAGE
    cr.SW.mkdir(parents=True, exist_ok=True)
    return cr


def selections():
    out = {}
    notes = {}
    for line in Path(__file__).with_name("chaucer_readings.txt").read_text("utf8").splitlines():
        number, reading, note = line.split("|")
        pid = "CT" + number.zfill(5) if "." not in number else "CT" + number
        assert pid not in out
        out[pid] = reading
        if note:
            notes[pid] = note
    return out, notes


def revise():
    from tools.chaucer_lexicon import Lex
    from tools.translation_policy import validate_edition
    import gzip
    import json
    import re
    from collections import Counter

    original = ARCHIVE / "Saves" / PROG / "Working"
    baseline = src.read(original / "ledger.json.gz")
    rows = baseline["units"]
    prior = {u["id"]: u.copy() for u in rows}
    edits, notes = selections()
    with gzip.open(original / "Editorial review/line-comparisons.jsonl.gz", "rt", encoding="utf8") as f:
        flags = {r["line"]: r for r in map(json.loads, f) if "rare" in r["features"]}
    affected = {k for r in flags.values() for k in r["units"]}
    assert len(flags) == 108 and affected <= edits.keys() <= prior.keys()
    reg = Lex()
    d = src.read(original / "used-vocabulary.json.gz")
    reg.d.update(d)
    reg.lang.glosses.update({k: v["label"] for k, v in d.items()})
    reg.occupied.update(e["form"].casefold() for e in d.values())
    new = src.read(original / "dictionary-additions.json")["entries"]
    names = src.read(original / "name-register.json")
    nums = reg.nums = src.read(original / "number-register.json")
    definitions = {
        "ct_manhandle": (
            "manhandle",
            "verb",
            "To seize and work someone over bodily, as one wrestler does to another.",
            "hand seize",
        ),
        "ct_catour": (
            "victualler",
            "noun",
            "A person who buys provisions for the company and holds its common purse.",
            "food buy",
        ),
        "ct_prior": (
            "monastic prior",
            "noun",
            "A man who governs a priory or serves under an abbot.",
            "monk_cloister head",
        ),
        "ct_gaol_delivery": (
            "gaol delivery",
            "noun",
            "A sitting at which a court tries the prisoners awaiting judgment.",
            "prison judgment",
        ),
        "ct_judge": ("judge", "noun", "The royal justice presiding at the hearing.", "judgment man"),
        "ct_staff_blow": ("blow", "noun", "A forceful stroke struck with a staff.", "staff strike"),
        "ct_wicket": ("wicket", "noun", "A small pedestrian door in or beside the main gate.", "little gate"),
    }
    for k, (gloss, pos, meaning, roots) in definitions.items():
        roots = roots.split()
        form = "".join(reg.d[r]["form"] for r in roots)
        if form.casefold() in reg.occupied:
            print(
                "Root already occupied",
                k,
                [n for n, v in reg.d.items() if v["form"].casefold() == form.casefold()],
            )
            form = reg.root("Chaucer " + gloss)
            roots = []
        reg.add(k, form, gloss, pos, meaning, roots)
    for k, label, spelling in [
        ("hobbes_acts", "Acts", "Actuum"),
        ("locke_exodus", "Exodus", "Exodi"),
        ("ct_name_philippians", "Philippians", "Philipenses"),
    ]:
        if k not in reg.d:
            reg.add(
                k,
                reg.lang.maxima(reg.root("Chaucer Philippians")),
                "Philippians",
                "proper",
                "The people addressed by Paul in the letter cited in the Parson’s Tale.",
                referent=label,
                derivation="A new name in native phonology for the people of Philippi",
            )
        names[label.lower()] = dict(key=k, entry=reg.d[k], aliases=[label, spelling])
    new.update(reg.extra)
    for k, pos, meaning in [
        ("ct_meetinghall_noun", "noun", "The shire court’s assembly hall."),
        ("ct_pantry_noun", "noun", "The steward’s room for storing and serving provisions."),
        ("ct_mournfully_noun", "adverb", "In a sorrowful tone when pleading for help."),
        ("ct_barefoot_noun", "modifier", "With shoes and stockings removed."),
        ("ct_furthermore_adverb", "adverb", "Introduces an additional argument."),
        ("ct_indict_noun", "verb", "To charge a person formally with an offence."),
        ("ct_warden_noun", "noun", "An official who oversees the contest and presents the prizes."),
    ]:
        for v in [reg.d[k], new[k]]:
            v.update(pos=pos, meaning=meaning)
    reg.lang.glosses["ct_meetinghall_noun"] = "court hall"
    changes = {}
    counts = Counter()

    def numeral(m):
        n = m[0][1:]
        if n == "half":
            return reg.number(1, "fraction", 2)
        return reg.number(int(n.rstrip("o")), "ordinal" if n.endswith("o") else "cardinal")

    for u in rows:
        key = u["id"]
        if key in edits:
            a = re.sub(r"@(?:half|\d+o?)", numeral, edits[key])
            try:
                x = reg.lang.compile(a, initial=u["initial"])
            except Exception as e:
                raise ValueError((key, a)) from e
            u.update(analysis=a, transliteration=reg.lang.reading(x["text"]), **x)
            changes[key] = dict(before=prior[key], after=u, changed=u["text"] != prior[key]["text"])
        elif "ct_meetinghall_noun" in u["keys"]:
            x = reg.lang.compile(u["analysis"], initial=u["initial"])
            assert x["text"] == u["text"] and x["keys"] == u["keys"]
            u.update(gloss=x["gloss"])
        counts.update(u["keys"])
    print(
        "Reviewed",
        len(flags),
        "lines",
        len(affected),
        "passages and",
        len(edits) - len(affected),
        "linked verses",
    )
    print("Same wording:", [k for k, v in changes.items() if not v["changed"]])
    lex = reg.used(counts)
    assert all(lex[k]["form"] == v["form"] for k, v in d.items() if k in lex)
    for nm, x in list(names.items()):
        if x["key"] not in lex:
            del names[nm]
        else:
            x["entry"] = lex[x["key"]]
    used = {v["key"] for v in names.values()}
    assert all(k in used for k, v in lex.items() if v["pos"] == "proper")
    validate_edition(rows, lex)
    tokens = src.read(original / "token-review.json.gz")
    # Mark only the tokens actually covered by each new clause as phrase readings.
    parsed = src.pickle.load(open(src.CACHE / "parsed.pkl", "rb"))
    coverage = {}
    for pid in edits:
        u = prior[pid]
        for i in range(u["sourceLine"], u["lastLine"] + 1):
            coverage.setdefault(i, []).append(pid)
    for i, ts in tokens:
        if i not in coverage:
            continue
        starts = [src.OFF[i - 1] + m.start() for m in src.WORD.finditer(src.LINES[i])]
        for t, tag in zip(ts, parsed[i], strict=True):
            off = starts[tag["j"]]
            if any(prior[k]["offsets"][0] <= off < prior[k]["offsets"][1] for k in coverage[i]):
                t[5] = None
                t[6] = None
    review = {}
    for i, r in flags.items():
        assert r["original"] == src.LINES[i]
        note = " ".join(notes[k] for k in r["units"] if k in notes)
        assert note and all(k in changes for k in r["units"])
        review[i] = dict(
            source=src.LINES[i],
            previous=r["comment"],
            passages=r["units"],
            decision=note,
            changed=any(changes[k]["changed"] for k in r["units"]),
        )
    w = src.WORK
    src.save(w / "ledger.json.gz", baseline)
    src.save(w / "used-vocabulary.json.gz", lex)
    src.save(w / "dictionary-additions.json", dict(entries={k: lex[k] for k in new if k in lex}))
    src.save(w / "name-register.json", names)
    src.save(w / "number-register.json", {k: v for k, v in nums.items() if k in counts})
    src.save(w / "token-review.json.gz", tokens)
    src.save(
        w / "reading-review.json",
        dict(
            source=src.HASH,
            previous=sha(original / "ledger.json.gz"),
            flags=review,
            passageChanges=changes,
            context={k: notes[k] for k in edits.keys() - affected},
            coverage=coverage,
        ),
    )
    print("New entries", len(set(new) & lex.keys()), "quantities", sum(counts[k] for k in nums))


def main():
    import sys
    import runpy

    cmd = sys.argv.pop(1)
    reg = stage()
    if cmd == "revise":
        revise()
    elif cmd in ("layout", "reference", "proof"):
        from importlib import import_module

        import_module("tools.chaucer_" + cmd).run()
    elif cmd == "register":
        reg.build()
    elif cmd == "indexes":
        from tools import chaucer_indexes as ci

        ci.PREVIOUS = STAGE / "prior-indexes"
        ci.PAGES = {k: STAGE / p.relative_to(ROOT) for k, p in ci.PAGES.items()}
        for p in ci.PAGES.values():
            p.parent.mkdir(exist_ok=True, parents=True)
            shutil.copy2(ARCHIVE / p.relative_to(STAGE), p)
        for p in src.read(ARCHIVE / "Saves" / REF / "Working/publication.json")["companions"]:
            (ci.SAVES / p).parent.mkdir(parents=True, exist_ok=True)
        ci.build()
    elif cmd == "print":
        from tools import chaucer_print as pr

        pr.STAGE = STAGE / "letter"
        _app = pr.QApplication([])
        pr.build()
    elif cmd == "print_proof":
        from tools import chaucer_print as pr

        pr.STAGE = STAGE / "letter"
        runpy.run_module("tools.chaucer_print_proof", run_name="__main__")
    else:
        runpy.run_module("tools.chaucer_" + cmd, run_name="__main__")


if __name__ == "__main__":
    main()
