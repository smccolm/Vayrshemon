"""Revise the archived Bacon readings. Keep every before/after identity traceable."""

from collections import defaultdict, Counter
from hashlib import sha256
import sys, re, json, gzip
from tools.bacon_source import CACHE, ROOT, BOOK, WORK, TITLE, HASH, LINES, table
from tools.bacon_literary import old, read, OLD
from tools.bacon_names import names
from tools.bacon_working import language
from tools.galileo_working import save
from tools.translation_policy import display, validate_edition
from tools.unta_language import quantity, semantic_key
from tools.leviathan_working import number_gloss
from tools.library_capitalization import correct

REVIEW = WORK / "Editorial review"
PACKAGE = ROOT / "data/language/bacon-prose"
OLD_HASH = "239c8092a701653e8e6d877ceb102129f60a11e32977ee2e0ddcb7cc0634ee53"
NATIVE = BOOK / (BOOK.name + ".vay")
# Move boundaries only within a source paragraph, never between paragraphs.
CUTS = {
    "0067.003": "of learning;",
    "0171.006": "yeres of better times;",
    "0213.012": "Thousand foote,",
    "0496.001": "the sparke,",
    "0757.002": "vp,",
    "0895.003": "of his last yeers:",
    "0951.002": "vainething",
    "0951.003": "of our time",
    "0951.004": "substāce,",
    "0951.005": "which is more strict of our time:",
}


def align(units):
    byline = defaultdict(list)
    for u in units:
        byline[u["sourceLine"]].append(u)
    for n, group in byline.items():
        t = LINES[n]
        if not display(t):
            continue
        a = 0
        for j, u in enumerate(group):
            ident = u["id"][4:]
            b = u["sourceOffsets"][1]
            if ident in CUTS:
                marker = CUTS[ident]
                b = t.index(marker, a) + len(marker)
            assert a < b, (ident, a, b)
            yield dict(u, source=display(t[a:b]), sourceOffsets=[a, b])
            a = b
            while a < len(t) and t[a].isspace():
                a += 1
        assert a == len(t), (n, a)


def manual():
    rows = {}
    for line in table("literary-readings.txt"):
        if not line or line.startswith("#"):
            continue
        q, why, what = line.split(" | ")
        assert q not in rows, q
        rows[q] = why, what
    assert set(CUTS) <= rows.keys()
    return rows


def resolve_numbers(lang, nums, analysis):
    def resolve(m):
        marker, n, suffix, den = m.groups()
        n = int(n)
        den = int(den or 1)
        kind = {"f": "fold", "t": "times", "o": "ordinal", "": "fraction" if den > 1 else "cardinal"}[suffix]
        mode = "digits" if marker == "#" else "words"
        k = semantic_key(n, kind, den, notation=mode)
        if k not in nums:
            form = quantity(n, kind, den, notation=mode)["form"]
            label = (
                str(n) + "/" + str(den)
                if den > 1
                else number_gloss(n, kind == "ordinal", mode)
                + {"fold": "fold", "times": " times"}.get(kind, "")
            )
            nums[k] = [n, kind, den, mode, form]
            lang.lexicon[k] = dict(
                form=form, roman=lang.reading(form), pos="numeral", label=label, meaning=label
            )
            lang.glosses[k] = label
        return k

    return re.sub(r"([@#])(\d+)([fot]?)(?:/(\d+))?", resolve, analysis)


def quantities(q, a):
    for i, w in enumerate(("first", "second", "third", "fourth", "fifth"), 1):
        a = re.sub(r"\b" + w + r":adv(?::pr)?\b", "@" + str(i) + "o:adv", a)
    if q == "0677.001":
        a = a.replace("bac_sense_fourthly_raadeehhb", "@4o:adv")
    if q == "0903.001":
        a = a.replace("gal_sense_fifthly_aaaddjigg", "@5o:adv")
    if q in ("0123.001", "0361.003", "0373.013", "0421.002", "0596.005", "0698.001", "0698.007", "0712.004"):
        a = re.sub(r"\bdouble\b", "@2f", a)
        a = re.sub(r"\btriple\b", "@3f", a)
    if q in ("0361.006", "0700.009"):
        a = a.replace("gal_duplicatedpage", "#1 gal_duplicatedpage")
    if q == "0367.004":
        a = a.replace("unta_cardinal_b_over_b", "#1")
    if q in ("0063.002", "0091.007", "0392.005", "0516.003", "0540.021", "0718.003", "0882.003", "0964.008"):
        a = a.replace("unta_cardinal_b_over_b", "one")
    if q == "0284.009":
        a = a.replace("every by unta_cardinal_b_over_b", "everyone by")
    if q in ("0169.004", "0415.030", "0415.033", "0943.006"):
        a = a.replace("every unta_cardinal_b_over_b", "each person")
    # A condition once fulfilled is a temporal boundary. At once often means simultaneously.
    if q in ("0338.005", "0749.008", "0771.004"):
        a = a.replace("unta_times_b_over_b at", "same:m time in")
    if q == "0749.009":
        a = a.replace("unta_times_b_over_b at", "immediately")
    if q in ("0233.006", "0233.007", "0290.011", "0415.009", "0415.010"):
        a = a.replace("unta_times_b_over_b", "already")
    if q == "0550.005":
        a = a.replace("upon once hear:cv", "@1t hear:cv")
    if q == "1018.006":
        a = a.replace(" once ", " already ")
    return a


def correct_reading(q, a):
    a = a.replace("bac_sense_marvell_nbbbgadgb", "wonder")
    a = re.sub(r"\bstreak(?=:pa|:pr)", "strike", a)
    a = a.replace(",,", ",").replace(" :)", " : )")
    for s in ("contrary:m wise:m", "contrary:m wise "):
        if s in a and q in ("0091.005", "0095.004"):
            a = a.replace(s, "contrary:adv ")
    if q in ("0288.006", "0322.007", "0729.003"):
        a = a.replace("like wise ", "also ")
    if q == "0476.001":
        a = a.replace("least wise", "least")
    a = re.sub(r"\bcommon:m wealth(?=:| |$)", "political_state", a)
    if q == "0618.004":
        a = a.replace("plan:psv:pr", "plant:psv:pr")
    if q == "0383.009":
        a = a.replace("gal_sense_prejudice_vacfbdhec without", "harm without")
    # Captions of the marginalia and gap markers are separate, unbracketed words.
    a = a.replace("[ note :", "note :")
    a = a.replace("[", " ").replace("]", " ")
    return " ".join(a.split())


def edition_language(used):
    lang = language()
    for k, e in used.items():
        e = dict(e)
        e["label"] = e["label"].strip("[]")
        if k == "lose" and "¶" in e.get("origin", ""):
            e["origin"] = "Continuation of an incomplete archival form. The ending is provisional."
        if e["label"].lower() in (
            "jesuit",
            "anabaptist",
            "stygian",
            "manichean",
            "cynic",
            "christian",
            "christianity",
            "egyptian",
            "israelite",
            "pannonian",
            "theban",
            "creator",
            "antichrist",
        ):
            e["label"] = e["label"][:1].upper() + e["label"][1:]
        lang.lexicon[k] = e
        lang.glosses[k] = e["label"]
    mapping, onames = names(lang, used)
    return lang, mapping, onames


def revise(draft=False):
    source, original = old()
    nums = read(OLD / "unta-readings.json")
    lang, mapping, onames = edition_language(original)
    from tools.bacon_diction import Diction, definitions

    definitions(lang)
    diction = Diction(lang)
    replacements = manual()
    proper = {k for k, e in lang.lexicon.items() if e["pos"] == "proper"}
    original_by = {x["id"]: x for x in source}
    stats = Counter()
    rows = []
    logs = {}
    prev = ""
    quotes = Counter()
    for u in align(source):
        uid = u["id"]
        q = uid[4:]
        a = u["analysis"]
        why = []
        if u["sourceOffsets"] != original_by[uid]["sourceOffsets"]:
            why.append("Adjusted the clause boundary within the paragraph.")
        if (
            u["source"] != original_by[uid]["source"]
            and u["sourceOffsets"] == original_by[uid]["sourceOffsets"]
        ):
            why.append("Removed production marks from the display copy.")
        if q in replacements:
            rule, a = replacements[q]
            why.append(rule)
        else:
            a = diction.recast(q, a, why)
        b = quantities(q, a)
        if b != a:
            why.append(
                "Checked whether the expression counts, orders, repeats, divides or refers to a person or time."
            )
        a = resolve_numbers(lang, nums, b)
        a = correct_reading(q, a)
        rewritten = []
        for part in a.split():
            root, sep, endings = part.partition(":")
            if root in mapping:
                quotes[root] += 1
                root = mapping[root]
            rewritten.append(root + sep + endings)
        a = " ".join(rewritten)
        initial = not u["continuesParagraph"] or prev.endswith((".", "?", ":", "!"))
        try:
            compiled = lang.compile(a, initial=initial)
        except Exception as e:
            raise ValueError((uid, a, str(e))) from e
        row = dict(u, analysis=a, **compiled)
        if set(row["keys"]) & onames.keys():
            why.append("Checked the proper names against the native name register.")
        row["text"], row["gloss"] = correct("bacon", row, prev, proper, stats)
        if (compiled["text"], compiled["gloss"]) != (row["text"], row["gloss"]):
            why.append("Applied sentence or proper-name capitalization.")
        prev = row["text"]
        logs[uid] = why
        rows.append(row)
    used = {
        k: dict(lang.lexicon[k], label=lang.glosses.get(k, k.replace("_", "-")))
        for k in sorted({k for u in rows for k in u["keys"]})
    }
    observed = validate_edition(rows, used)
    nums = {k: v for k, v in nums.items() if k in used}
    full = " ".join(display(t) for t in LINES.values()).split()
    assert full == " ".join(u["source"] for u in rows).split()
    assert len(rows) == len(source) - 1
    print(
        len(full), len(rows), len(used), len(nums), len(observed), sum(observed.values()), stats, flush=True
    )
    print(
        "changes",
        Counter(
            {
                f: sum(x[f] != original_by[x["id"]][f] for x in rows)
                for f in ("analysis", "text", "gloss", "source")
            }
        ),
    )
    dst = CACHE / "proofing" if draft else WORK
    dst.mkdir(exist_ok=True, parents=True)
    save(dst / "used-vocabulary.json.gz", used)
    save(dst / "unta-readings.json", nums)
    save(
        dst / "dictionary-additions.json",
        {"entries": {k: e for k, e in used.items() if k.startswith("bac_")}},
    )
    save(
        dst / "ledger.json.gz",
        dict(book=TITLE, author="Francis Bacon", sourceSha256=HASH, sourceWords=len(full), units=rows),
    )
    save(dst / "editorial-decisions.json.gz", logs)
    save(dst / "capitalization.json", dict(stats))
    return rows, used


if __name__ == "__main__":
    revise("--draft" in sys.argv)
