"""Source-linked mathematical terminology and lexical selection for the monograph."""

from collections import defaultdict, Counter
from functools import lru_cache
from hashlib import sha256
import json
import re
import unicodedata
from tools.riemann_source import ROOT, WORK
from tools.dampier_working import source_language

RES = ROOT / "data/language/mathematical-prose"


def asciiword(w):
    return "".join(c for c in unicodedata.normalize("NFKD", w.casefold()) if c.isascii() and c.isalpha())


def rows(file):
    for ln in (RES / file).read_text("utf8").splitlines():
        if ln and not ln.startswith("#"):
            yield [x.strip() for x in ln.split("|")]


# Surface spellings take precedence over unreliable general-purpose lemmas for technical plurals.
IRREG = dict(
    matrices="matrix",
    indices="index",
    vertices="vertex",
    loci="locus",
    tori="torus",
    tensors="tensor",
    bases="basis",
    fibres="fibre",
    fiber="fibre",
    fibers="fibre",
    formulae="formula",
    radii="radius",
    criteria="criterion",
    minima="minimum",
    maxima="maximum",
    strata="stratum",
    data="data",
    algebras="algebra",
    homologies="homology",
    isogenies="isogeny",
    series="series",
    vanishes="vanish",
    identities="identity",
    untill="until",
    primes="prime",
    squared="square",
    squaring="square",
    halves="half",
    halved="halve",
    halves_as_verb="halve",
    larger="large",
    smaller="small",
    least="least",
    greatest="great",
    less="less",
    mappe="map",
    chose="choose",
    chosen="choose",
    given="give",
    made="make",
    shown="show",
    raised="raise",
    normalise="normalize",
    normalised="normalize",
    normalisation="normalization",
    neighbourhood="neighborhood",
    factorisation="factorization",
    factorise="factorize",
    centre="center",
    centred="center",
    centreline="centerline",
    specialisation="specialization",
    specialise="specialize",
    stabiliser="stabilizer",
    characterise="characterize",
    zeroes="zero",
    zeros="zero",
    whose="whose",
    its="its",
    their="their",
    ones="one",
    than="than",
    does="do",
    satisfies="satisfy",
    lies="lie",
    lying="lie",
    cotangent="cotangent",
    fixed="fix",
    acting="act",
    twice="twice",
    farther="far",
    further="further",
    obtained="obtain",
    otherwise="otherwise",
    leaves="leave",
    gave="give",
    implies="imply",
    equipped="equip",
    sheaves="sheaf",
    boundaries="boundary",
    nonvanishing="nonvanishing",
    fifths="fifth",
    thirds="third",
    fourths="fourth",
    eighths="eighth",
    quarters="quarter",
    comparability="comparability",
    operators="operator",
    supplies="supply",
    largely="largely",
    hypotheses="hypothesis",
    spectra="spectrum",
    suprema="supremum",
    infima="infimum",
    extrema="extremum",
    shortest="short",
    shorter="short",
    largest="large",
    longest="long",
    lowest="low",
    highest="high",
    weakest="weak",
    strongest="strong",
    weaker="weak",
    sharper="sharp",
    nearer="near",
    closest="close",
    simplest="simple",
    annuli="annulus",
    simplices="simplex",
    stood="stand",
    metric="metric",
    de="de",
    came="come",
    saw="see",
    took="take",
    went="go",
    wrote="write",
    said="say",
)
ALIASES = {
    "act": "action",
    "resulting": "result",
    "disjoint": "separate",
    "preceding": "prior",
    "precede": "before",
    "original": "first",
    "subsequent": "next",
    "total": "whole",
    "remaining": "remain",
    "retain": "keep",
    "obtain": "receive",
    "compute": "reckon",
    "calculate": "reckon",
    "calculation": "arithmetic",
    "calculus": "derivative",
    "fix": "fix in place",
    "specifically": "especially",
    "sourcewise": "source",
    "onto": "onto target",
    "consistent": "agree",
    "replace": "substitute",
    "exactly": "exact",
    "precisely": "exact",
    "perhaps": "maybe",
    "hence": "therefore",
    "consequently": "therefore",
    "neither": "neither",
    "respectively": "in order",
    "conversely": "converse order",
    "other": "other",
    "latter": "last named",
    "former": "first named",
    "must": "must",
    "may": "may",
    "that": "that",
    "theory": "theory",
    "moduli": "moduli",
    "adèle": "adele",
    "fourier": "fourier",
    "adeles": "adele",
    "idèle": "idele",
    "idèles": "idele",
    "normalise": "normalize",
    "formulae": "formula",
    "notation": "written sign",
    "besides": "also",
    "remainder": "remain",
    "likely": "possible",
    "all": "all",
    "smaller": "small",
    "consist": "consist of",
    "exclude": "leave outside",
    "include": "take inside",
    "determine": "fix value",
    "contribute": "add",
    "determinantal": "determinant",
    "input": "argument",
    "output": "value",
    "cancellation": "cancel",
    "occur": "occur",
    "vanishing": "vanish",
    "supply": "give",
    "respect": "preserve",
    "vice": "reverse",
    "undergo": "receive",
    "quantity": "amount",
    "suffice": "be enough",
    "necessarily": "of necessity",
    "otherwise": "other way",
}
# Accidental title-case starts are excluded by using an explicit eponym list.
WORDS = ROOT / ".local/semantic-expansion"


def wordnet():
    glossary = set()
    for name in ("noun", "verb", "adj", "adv"):
        path = WORDS / ("data." + name)
        for line in path.read_text("ascii").splitlines():
            if not line[:1].isdigit():
                continue
            f = line.partition(" | ")[0].split()
            n = int(f[3], 16)
            terms = [f[j].partition("(")[0].lower() for j in range(4, 4 + 2 * n, 2)]
            glossary.update(t for t in terms if "_" not in t)
    return glossary


class Register:
    def __init__(self):
        self.lang, *_ = source_language()
        self.entries = {}
        self.byword = {}
        self.names = {}
        self.references = defaultdict(list)
        self.published = {}
        for path in sorted((ROOT / "Saves").glob("*/Working/dictionary-additions.json")):
            if path.parent == WORK:
                continue
            d = json.loads(path.read_bytes()).get("entries", {})
            if isinstance(d, dict):
                for k, e in d.items():
                    if not isinstance(e, dict) or not e.get("form"):
                        continue
                    if k not in self.lang.lexicon:
                        self.lang.lexicon[k] = e
                    if "label" in e:
                        self.lang.glosses.setdefault(k, e["label"])
        for k, e in self.lang.lexicon.items():
            if e.get("pos") == "proper" or k.startswith(("unta_", "reciprocal_")):
                continue
            for name in (k, self.lang.glosses.get(k, ""), re.sub(r"^(kjv_|drama_native_)", "", k)):
                if name and re.fullmatch("[a-z]+", name):
                    self.published.setdefault(name, k)
        self.occupied = {e["form"].casefold() for e in self.lang.lexicon.values()}
        self.wn = wordnet()
        self.word_classes = {key: category for key, category, _ in rows("grammatical-classes.tsv")}
        self.table = {r[0]: r[1:] for r in rows("terms.tsv")}
        self.deriv = {r[0]: r[1:] for r in rows("derivations.tsv")}
        self.definitions = {k.lower(): v for k, v in rows("senses.tsv")}
        for names, form in rows("names.tsv"):
            vals = names.split()
            base = vals[0]
            key = self.add(
                {"Jacobian": "Jacobi", "Artinian": "Artin", "Noetherian": "Noether"}.get(base, base),
                self.slots(form),
                "proper",
                ("The name Jacobi in Jacobi symbols, characters and sums." if base == "Jacobian"
                 else "Artin in the conductor, the Artin–Rees lemma or the Artin–Hasse exponential." if base == "Artinian"
                 else "Noether as a personal name in mathematical eponyms." if base == "Noetherian"
                 else "Eponym or personal name " + base + " in the supplied mathematical text."),
                "Adapted name",
                [],
                stem="name_" + asciiword(base),
            )
            for v in vals:
                self.names[v] = key
        self.surface = Counter()
        self.lemmas = set()
        self.words = (
            self.table.keys()
            | self.deriv.keys()
            | self.definitions.keys()
            | self.published.keys()
            | self.wn
        )
        self.lemmas.update(self.words)
        self.entries_by_form = {}
        from tools.riemann_editorial import initialize, reviewed_definitions
        self.sense_review = reviewed_definitions()
        initialize(self, rows)

    def slots(self, roman):
        decoder = {r.lower(): s for s, r in self.lang.roman.items() if s in self.lang.pairs}
        pats = sorted(decoder, key=len, reverse=True)
        out = ""
        while roman:
            if roman[0] in " -’":
                out += roman[0]
                roman = roman[1:]
                continue
            q = next((p for p in pats if roman.startswith(p)), None)
            if q is None:
                raise ValueError(roman)
            out += decoder[q]
            roman = roman[len(q) :]
        return out

    def add(self, word, form, pos, meaning, origin, roots, stem=None):
        key = "math_" + (stem or "_".join(asciiword(w) for w in word.split()))
        if key in self.entries:
            return key
        # This same arithmetic adjective qualifies scalars, lattices,
        # endomorphisms and integral structures on cohomology.
        label = "arithmetically integral" if key == "math_integral_number" else word
        entry = dict(
            form=form,
            roman=self.lang.reading(form),
            pos=pos,
            label=label,
            meaning=meaning,
            origin=origin,
            derivationKeys=roots,
            semanticId="lex." + key,
            register="mathematical prose",
            status="authored",
            historicalForms=[],
        )
        self.occupied.add(form.casefold())
        self.entries[key] = self.lang.lexicon[key] = entry
        self.lang.glosses[key] = label
        return key

    def root(self, word):
        # Assign one reproducible, unoccupied two-syllable stem to each remaining lexical identity.
        for i in range(10000):
            b = sha256((word + str(i)).encode()).digest()
            onset = (
                "k",
                "v",
                "m",
                "n",
                "t",
                "r",
                "z",
                "s",
                "d",
                "l",
                "th",
                "sh",
                "g",
                "j",
                "f",
                "p",
                "br",
                "kl",
                "dr",
            )
            vowels = ("a", "e", "i", "o", "u", "ē", "ā", "ō", "ä", "ī")
            end = ("n", "l", "r", "s", "m", "k", "v", "t", "d")
            r = (
                onset[b[0] % len(onset)]
                + vowels[b[1] % 10]
                + onset[b[2] % len(onset)]
                + vowels[b[3] % 10]
                + end[b[4] % len(end)]
            )
            form = self.slots(r)
            if form.casefold() not in self.occupied:
                return form
        raise ValueError(word)

    @lru_cache(None)
    def lemma(self, w, tagged, pos):
        w = w.lower()
        tagged = tagged.lower()
        if w in IRREG:
            return IRREG[w]
        if w in self.table or w in self.deriv:
            return w
        if w in ("a", "an", "the", "'s", "’s", "as", "is", "was", "are", "were", "been", "being"):
            return tagged if w not in ("a", "an", "the") else w
        known = self.lemmas
        candidates = []
        if w.endswith("ies"):
            candidates.append(w[:-3] + "y")
        if w.endswith("ves"):
            candidates.extend((w[:-3] + "f", w[:-3] + "fe"))
        if w.endswith("ing") or w.endswith("ed"):
            r = w[:-3] if w.endswith("ing") else w[:-2]
            candidates.extend(
                [
                    r + "e",
                    r,
                    r[:-1] if len(r) > 1 and r[-1] == r[-2] else "",
                    r[:-1] + "y" if r.endswith("i") else "",
                ]
            )
        if w.endswith("es"):
            candidates.append(w[:-2])
        if w.endswith("s"):
            candidates.append(w[:-1])
        if w == "left":
            return "left"
        if w in (
            "taken",
            "seen",
            "known",
            "shown",
            "written",
            "built",
            "found",
            "held",
            "kept",
            "sent",
            "led",
            "brought",
            "drawn",
            "went",
            "began",
            "became",
            "lost",
            "thought",
            "bought",
            "sought",
        ):
            return {
                "taken": "take",
                "seen": "see",
                "known": "know",
                "shown": "show",
                "written": "write",
                "built": "build",
                "found": "find",
                "held": "hold",
                "kept": "keep",
                "sent": "send",
                "led": "lead",
                "brought": "bring",
                "drawn": "draw",
                "went": "go",
                "began": "begin",
                "became": "become",
                "lost": "lose",
                "thought": "think",
                "bought": "buy",
                "sought": "seek",
            }[w]
        if w in (
            "this",
            "his",
            "its",
            "as",
            "us",
            "thus",
            "has",
            "is",
            "was",
            "less",
            "across",
            "unless",
            "basis",
            "analysis",
            "hypothesis",
            "cosmos",
            "calculus",
            "radius",
            "genus",
            "status",
            "minus",
            "modulus",
            "locus",
            "atlas",
            "continuous",
            "various",
            "previous",
        ):
            return tagged if w in ("is", "has", "was") else w
        if w.endswith(("ing", "ed", "s")) and w not in self.table and w not in self.deriv:
            if tagged in candidates and tagged in self.words:
                return tagged
            for c in candidates:
                if c in self.words and len(c) >= 2:
                    return c
        if tagged in known and (
            tagged == w or tagged in candidates or len(tagged) > 2 and not w.startswith(tagged)
        ):
            return tagged
        if w in known:
            return w
        for c in candidates:
            if c in known:
                return c
        return tagged if tagged in self.surface and len(tagged) > 2 else w

    def parts(self, w):
        prefixes = {
            "non": "not",
            "anti": "against",
            "un": "not",
            "sub": "part",
            "pre": "before",
            "post": "after",
            "co": "with",
            "bi": "two",
            "semi": "half",
            "quasi": "like",
            "hyper": "above",
            "multi": "many",
            "re": "again",
            "equi": "equal",
            "counter": "against",
        }
        for pre, first in prefixes.items():
            base = w[len(pre) :]
            if (
                w.startswith(pre)
                and len(base) >= 4
                and (
                    base in self.table or base in self.deriv or base in self.surface and base in self.words
                )
            ):
                return [first, base]
        for suffix, marker in [
            ("ization", "act"),
            ("ability", "possible"),
            ("ibility", "possible"),
            ("ivity", "quality"),
            ("ality", "quality"),
            ("ness", "quality"),
            ("ment", "act"),
            ("ation", "act"),
            ("tion", "act"),
            ("ity", "quality"),
            ("ably", "manner"),
            ("ally", "manner"),
            ("ly", "manner"),
            ("able", "possible"),
            ("ible", "possible"),
            ("ic", "modifier"),
            ("al", "modifier"),
        ]:
            if not w.endswith(suffix):
                continue
            b = w[: -len(suffix)]
            for candidate in [
                b,
                b + "e",
                b + "al" if suffix == "ally" else "",
                b + "ate",
                b + "t",
                b + "ic",
                b[:-1] + "y" if b.endswith("i") else "",
            ]:
                if len(candidate) >= 3 and (
                    candidate in self.table
                    or candidate in self.deriv
                    or candidate in self.surface
                    and candidate in self.words
                ):
                    return [candidate, marker]
        return []

    @lru_cache(None)
    def key(self, w, pos="NOUN"):
        if w in self.byword:
            return self.byword[w]
        if w in self.table:
            form, definition = self.table[w]
            slots = self.slots(form)
            if w[0].isupper():
                slots = self.lang.maxima(slots)
            key = self.add(w, slots, "root", definition, "Authored mathematical term", [])
        elif w in self.deriv:
            parts, definition = self.deriv[w]
            if w in ("theta", "ell", "pi", "zeta", "gamma"):
                key = self.add(w, self.slots(parts), "noun", definition, "Adapted name of written sign", [])
            else:
                roots = [self.key(x) for x in parts.split() if x != w]
                form = "".join(self.lang.lexicon[r]["form"] for r in roots)
                if len(form) > 19:
                    form = " ".join(self.lang.lexicon[r]["form"] for r in roots)
                if not form or form.casefold() in self.occupied:
                    form = self.root(w)
                key = self.add(
                    w,
                    form,
                    "root",
                    definition,
                    "Mathematical derivation or distinct stem in a related sense",
                    roots,
                )
        elif w in ALIASES and ALIASES[w] != w and ALIASES[w] in self.words:
            return self.key(ALIASES[w], pos)
        elif w in self.lang.lexicon and self.lang.lexicon[w].get("pos") != "proper":
            return w
        elif w in self.published:
            return self.published[w]
        else:
            parts = self.parts(w)
            defn = "“" + w + "” in the mathematical prose of the cited passage."
            if parts and parts[0] in (
                "not",
                "part",
                "before",
                "after",
                "with",
                "many",
                "two",
                "half",
                "again",
                "equal",
                "against",
            ):
                relation = {
                    "not": "negation of",
                    "part": "subobject or subordinate part of",
                    "before": "prior application of",
                    "after": "subsequent application of",
                    "with": "associated or dual construction of",
                    "many": "multiple instances of",
                    "two": "twofold instance of",
                    "half": "partial or qualified instance of",
                    "again": "repeated application of",
                    "equal": "equal behavior with respect to",
                    "against": "opposition to",
                }
                defn = w.capitalize() + "; " + relation[parts[0]] + " " + parts[1] + "."
            elif parts and parts[-1] in ("quality", "manner", "modifier", "possible", "act"):
                rel = {
                    "quality": "the property or state associated with",
                    "manner": "in the manner specified by",
                    "modifier": "pertaining to",
                    "possible": "admitting the operation or property",
                    "act": "the action or result associated with",
                }
                defn = w.capitalize() + "; " + rel[parts[-1]] + " " + parts[0] + "."
            roots = [self.key(p) for p in parts if p != w]
            form = "".join(self.lang.lexicon[r]["form"] for r in roots)
            if len(form) > 18:
                form = " ".join(self.lang.lexicon[r]["form"] for r in roots)
            if not form or form.casefold() in self.occupied:
                form = self.root(w)
            origin = (
                "Authored technical-prose stem" if not roots else "Productive technical-prose derivative"
            )
            key = self.add(
                w,
                form,
                {"VERB": "verb", "ADJ": "modifier", "ADV": "adverb"}.get(pos, "noun"),
                defn,
                origin,
                roots,
            )
            if w in self.definitions:
                self.entries[key]["meaning"] = self.definitions[w]
            else:
                self.entries[key]["status"] = "working-sense"
        label = self.entries[key]["label"] if key in self.entries else w
        if label in self.sense_review and key in self.entries:
            self.entries[key].update(meaning=self.sense_review[label], status="reviewed")
            corrected_labels = {"downstair":"downstairs", "upstair":"upstairs",
                                "outgo":"outgoing", "overly":"overlying", "unbound":"unbounded",
                                "uncomplete":"uncompleted", "unsmooth":"unsmoothed"}
            if w in corrected_labels:
                self.entries[key]["label"] = self.lang.glosses[key] = corrected_labels[w]
        self.byword[w] = key
        return key
