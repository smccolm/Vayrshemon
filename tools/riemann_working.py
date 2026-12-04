"""Compile the source-anchored mathematical reading and reusable language supplement."""

from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import gzip
import json
import re
from tools.riemann_language import Register, RES, rows as records
from tools.riemann_source import WORK, TITLE, SOURCE_SHA, inventory
from tools.unta_language import quantity, semantic_key
from tools.riemann_editorial import apply_reading, normalize_analysis, one_readings, passage_readings, prime_to_readings, redirects
from tools.riemann_predicates import argument_reading, evidence, source_role

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
CARD = {s: i for i, s in enumerate(ONES)} | {s: n for s, n in zip(TENS, range(20, 100, 10))}
ORD = {
    s: i
    for i, s in enumerate(
        "x first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth".split()
    )
    if i
}
ORD.update({s[:-1] + "ieth": CARD[s] for s in TENS})
ORD.update(hundredth=100, thousandth=1000, millionth=1000000)
FRACT = {
    "half": 2,
    "halves": 2,
    "quarter": 4,
    "quarters": 4,
    "thirds": 3,
    "fourths": 4,
    "fifths": 5,
    "sixths": 6,
    "eighths": 8,
    "tenths": 10,
    "hundredths": 100,
    "thousandths": 1000,
}
FRACT.update({w + "s": v for w, v in ORD.items() if v >= 3})
POSSESS = {
    "its": "it:g",
    "their": "it:pl:g",
    "our": "wepl:g",
    "his": "he:g",
    "her": "she:g",
    "your": "you:g",
    "my": "i:g",
}
MODALS = {"must": "must", "may": "may", "might": "may", "can": "can", "could": "can", "should": "should"}
COPULAS = {"is","am","are","was","were","be","being","been","'s","’s"}
IMPERATIVE = set(
    "let take choose consider form fix put write set multiply divide count apply assume suppose define denote sum add subtract compare observe note use restrict choose replace embed select draw impose introduce remove insert regard recall give choose identify expand project integrate test pair normalize normalise evaluate follow start construct extend lift choose attach assign diagonalize order choose bring pick express pass determine calculate choose prove repeat first work".split()
)
ZERO_MODIFIES = set(
    "matrix map function polynomial ideal space section object vector element ring term class coefficient weight row frequency sum root index evaluation point dimensional value lattice subspace face entry tail average pairing lift line residue character tuple module functional constant determinant homomorphism radical scalar fourier gram operator weighted case representative position power column integral requirement order pushforward multiplier residual part mean fiber fibre dual congruence list positive first derivative parameter remainder".split()
)
# These finite predicates introduce mathematical conclusions. The parser
# often tags their written -s as a plural noun or attaches it to the subject.
ASSERTIONS = {
    "forces": "entail",
    "proves": "prove",
    "shows": "show",
    "holds": "hold true",
    "equals": "equal",
    "acts": "act on",
    "gives": "give",
    "yields": "yield",
    "requires": "require",
}


def write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


def cardinal(s):
    chunks = s.replace("-", " ").split()
    scales = {"thousand": 10**3, "million": 10**6, "billion": 10**9, "trillion": 10**12}
    if not chunks or any(w not in CARD and w not in scales and w != "hundred" for w in chunks):
        return None
    total = cur = 0
    last = None
    for w in chunks:
        if w == "hundred":
            if not 0 < cur < 100 or last not in CARD:
                return None
            cur *= 100
        elif w in scales:
            total += (cur or 1) * scales[w]
            cur = 0
        elif last in CARD and (CARD[last] < 20 or CARD[w] >= 10):
            return None
        else:
            cur += CARD[w]
        last = w
    return total + cur


def joined_cardinal(words, start):
    """Read the internal 'and' of a spelled number, leaving coordinated quantities apart."""
    scales={"hundred":100,"thousand":1000,"million":10**6,"billion":10**9,"trillion":10**12}
    if words[start] not in CARD and words[start]!="a":
        return None
    end=start
    while end<len(words) and (words[end] in CARD or words[end] in scales or words[end]=="and" or end==start and words[end]=="a"):
        end+=1
    parts=list(words[start:end])
    while parts and parts[-1]=="and":
        parts.pop()
        end-=1
    if "and" not in parts:return None
    cut=parts.index("and")
    if not cut or cut+1==len(parts) or parts[cut-1] not in scales or parts[cut+1] not in CARD:return None
    if parts[0]=="a":
        if len(parts)<2 or parts[1] not in scales:return None
        parts[0]="one"
    tail=parts[cut+1:]
    if "and" in tail or (parts[cut-1] in tail):return None
    if parts[cut-1]!="hundred" and any(scales.get(w,0)>=scales[parts[cut-1]] for w in tail):return None
    value=cardinal(" ".join(parts[:cut]+tail))
    return (end,value) if value is not None else None


def whole_words(sent):
    groups = []
    for i, w in enumerate(sent):
        if (
            groups
            and sent[i - 1][7] == w[6]
            and sent[i - 1][0][-1].isalpha()
            and w[0][0].isalpha()
            and (sent[i - 1][0] + w[0]).lower() != "cannot"
        ):
            groups[-1].append(i)
        else:
            groups.append([i])
    if len(groups) == len(sent):
        return sent
    remap = {old + 1: new + 1 for new, g in enumerate(groups) for old in g}
    out = []
    for g in groups:
        root = next(i for i in g if sent[i][4] - 1 not in g)
        v = sent[root].copy()
        v[4] = remap.get(v[4], 0)
        if len(g) > 1:
            v[0] = "".join(sent[i][0] for i in g)
            v[1] = v[0].lower()
            v[6] = sent[g[0]][6]
            v[7] = sent[g[-1]][7]
            if v[0].lower() in ("tests", "points", "facts", "orbits", "bounds"):
                v[3] = "NNS"
        out.append(v)
    return out


def denominator(words):
    parts = " ".join(words).replace("-", " ").split()
    if not parts:
        return None
    last = parts[-1]
    scales = {"hundredth": 100, "thousandth": 1000, "millionth": 10**6}
    if last.rstrip("s") in scales:
        k = cardinal(" ".join(parts[:-1])) if len(parts) > 1 else 1
        return k * scales[last.rstrip("s")] if k else None
    if len(parts) == 1:
        return FRACT.get(last) or ORD.get(last)
    if last.rstrip("s") in ORD:
        tail = ORD[last.rstrip("s")]
        prefix = cardinal(" ".join(parts[:-1]))
        if prefix and prefix >= 20 and prefix % 10 == 0 and tail < 10:
            return prefix + tail
    return None


class Translator:
    def __init__(self, reg):
        self.reg = reg
        self.lang = reg.lang
        self.nums = {}
        self.uses = defaultdict(list)
        self.stats = Counter()
        self.phrases = {
            tuple(t.lower().split()): reg.key(t)
            for t in sorted(reg.table.keys() | reg.deriv.keys())
            if " " in t
            and t
            not in (
                "integral number",
                "zero of function",
                "subgroup scheme",
                "that object",
                "rank one",
                "degree zero",
                "hold true",
                "act on",
            )
        }
        self.phrases.update({("each", "other"): "each_other", ("one", "another"): "each_other"})
        for label in ("even if", "even when", "even though", "natural logarithm", "half plane", "half open",
                      "integral domain","integral extension","integral closure","integral scheme","partition of unity"):
            self.phrases[tuple(label.split())] = reg.key(label)

    @lru_cache(None)
    def number(self, n, k="cardinal", den=1, mode="words"):
        if n >= 12**8:
            assert k == "cardinal" and den == 1 and mode == "words"
            base = 12**4

            def large(v):
                if v < 12**8:
                    return quantity(v)["form"]
                a, b = divmod(v, base)
                form = (
                    large(a)
                    + " "
                    + self.lang.lexicon[self.reg.key("times")]["form"]
                    + " "
                    + quantity(base)["form"]
                )
                return form + (
                    " " + self.lang.lexicon[self.reg.key("plus")]["form"] + " " + quantity(b)["form"]
                    if b
                    else ""
                )

            form = large(n)
            q = {"form": form, "spokenForm": form}
        else:
            q = quantity(n, k, den, notation=mode)
        key = semantic_key(n, k, den, notation=mode)
        label = (str(n) if den == 1 else str(n) + "/" + str(den)) + (
            {"ordinal": " (ordinal)", "times": " times", "fold": "-fold"}.get(k, "")
        )
        self.lang.lexicon[key] = dict(
            form=q["form"], roman=self.lang.reading(q["spokenForm"]), pos="numeral", meaning=label
        )
        self.lang.glosses[key] = label
        self.nums[key] = [n, k, den, mode, q["form"]]
        return key

    def sentence(self, s, heading=False, *, prime_to=None, one_senses=None, alignment=None, independent=None):
        reg = self.reg
        if independent is None:
            independent = evidence()[self.paragraph]
        low = [v[0].lower() for v in s]
        lem = [reg.lemma(v[0], v[1], v[2]) for v in s]
        n = len(s)
        out = [""] * n
        mask = set()
        clump = {}
        features = defaultdict(list)
        move = {}
        chs = defaultdict(list)
        for i, v in enumerate(s):
            chs[v[4] - 1].append(i)

        def span(a, b, key):
            out[a] = key
            mask.update(range(a, b))
            clump[a] = b - 1

        for i, (w, le, pos, tag, h, rel, a, b) in enumerate(s):
            if i in mask:
                continue
            lo = low[i]
            left = low[i - 1] if i else ""
            right = low[i + 1] if i + 1 < n else ""
            if lo in CARD or lo=="a":
                joined=joined_cardinal(low,i)
                if joined:
                    stop,value=joined
                    span(i,stop,self.number(value))
                    continue
            if one_senses and a in one_senses:
                assert lo == "one"
                span(i, i+1, "one" if one_senses[a] == "human" else reg.key("one of the stated kind"))
                continue
            if lo == "squared" and left not in ("be", "was"):
                span(i, i+1, reg.key("square")+":psv:m")
                continue
            if lo == "signed":
                span(i, i+1, reg.key("signed")+":m")
                continue
            if prime_to and lo == "relatively" and i + 1 < n and prime_to.get(s[i + 1][6]) == "coprime":
                mask.add(i)
                continue
            if prime_to and a in prime_to and prime_to[a] != "ordinary":
                assert lo == "prime" and right == "to"
                expression = (reg.key("coprime") + " to" if prime_to[a] == "coprime"
                              else reg.key("prime") + " " + reg.key("raised to"))
                span(i, i+2, expression)
                continue
            if lo=="means":
                definitional=(independent.get((a,b))=="VERB" or low[:2]==["spherical","means"]
                              or low[:5]==["twisting","by","an","integer","means"])
                span(i,i+1,"signify:gn" if definitional else reg.key("mean")+":pl")
                continue
            if lo=="even" and (right in ("after","before","without","despite","outside","across",
                "using","including","temporarily","where","because") or (
                independent.get((a,b))=="ADV" and right in (
                    "for","the","at","on","with","its","as","a","this","over","smaller","faster","larger","in"
                ) and left not in ("is","are","be","remains","function","functions","and")
            )):
                span(i,i+1,reg.key("whereas even"))
                continue
            if lo in ("amounts", "consists", "rules") and (lo,right) in (
                ("amounts","to"), ("consists","of"), ("rules","out")
            ) and independent.get((a,b))=="VERB":
                label = {"amounts":"is equivalent to", "consists":"consist of", "rules":"exclude mathematically"}[lo]
                span(i,i+2,reg.key(label)+":gn")
                continue
            if lo=="one" and right in (
                "constructs","introduces","recovers","selects","chooses","writes","defines",
                "proves","deduces","checks","compares","observes","selects","starts",
                "imposes","removes","proceeds","replaces","derives","adjoins","completes"
            ) and independent.get(tuple(s[i+1][6:8]))=="VERB":
                span(i,i+1,"one")
                continue
            if lo in ("root", "roots") and low[i+1:i+3] == ["of", "unity"]:
                span(i, i+3, reg.key("root of unity") + (":pl" if lo == "roots" else ""))
                continue
            # Terms in an inflected phrase inherit the last noun's number.
            for length in (4, 3, 2):
                if i + length > n:
                    continue
                p = tuple(low[i : i + length])
                q = p[:-1] + (lem[i + length - 1],)
                key = self.phrases.get(p) or self.phrases.get(q)
                if p==("each","other") and i+2<n and independent.get(tuple(s[i+2][6:8])) in ("NOUN","ADJ"):
                    key=None
                if key:
                    if s[i + length - 1][3] == "NNS" and p not in [("intervals", "of", "scales")]:
                        key += ":pl"
                    span(i, i + length, key)
                    break
            if i in mask:
                continue
            if lo in ("one", "ones") and left not in (
                "at","minus","plus","above","below","near","through","exceeds","equals","modulo","modulus",
                "rank","weight","length","size","degree","codimension","valuation","dimension","index","order"
            ) and (
                right
                in (
                    "may",
                    "can",
                    "must",
                    "might",
                    "could",
                    "should",
                    "needs",
                    "has",
                    "obtains",
                    "chooses",
                    "sees",
                    "finds",
                    "uses",
                    "gets",
                    "takes",
                    "computes",
                    "applies",
                    "would",
                    "cannot",
                )
                or lo == "ones"
            ):
                span(i, i + 1, "one" if lo == "one" else "that:pl")
                continue
            if lo in ("zero", "zeros") and (
                lo == "zeros"
                or left
                in (
                    "a",
                    "this",
                    "that",
                    "the",
                    "exceptional",
                    "trivial",
                    "strip",
                    "real",
                    "proposed",
                    "ordinary",
                    "primitive",
                    "reflected",
                    "purported",
                    "nearby",
                    "nonreal",
                    "simple",
                    "possible",
                    "every",
                    "each",
                    "any",
                    "such",
                )
                and right not in ZERO_MODIFIES
                or right == "free"
            ):
                span(i, i + 1, reg.key("zero of function") + (":pl" if lo == "zeros" else ""))
                continue
            if lo in FRACT and lo not in ("thirds", "fourths", "fifths", "sixths", "eighths", "tenths"):
                span(i, i + 1, self.number(1, "fraction", FRACT[lo]))
                continue
            if lo in ("once", "twice", "thrice"):
                if lo=="once" and (independent.get((a,b))=="SCONJ" or right in ("the","that") and left!="at"):
                    span(i,i+1,reg.key("once a condition holds"))
                    continue
                span(i, i + 1, self.number({"once": 1, "twice": 2, "thrice": 3}[lo], "times"))
                continue
            if lo in CARD or "-" in lo and lo.split("-")[0] in CARD:
                # In "the two half-modulus characters" two counts characters
                # and half modifies modulus. The fractional noun is "halves".
                if CARD.get(lo, 0) > 1 and right == "half" and i + 2 < n:
                    span(i, i+1, self.number(CARD[lo]))
                    continue
                longest = None
                for end in range(i + 1, min(n, i + 9) + 1):
                    last = low[end - 1]
                    parts = low[i:end]
                    if not (
                        last in FRACT
                        or last.rstrip("s") in ORD
                        or last.rstrip("s").endswith(("hundredth", "thousandth", "millionth"))
                    ):
                        continue
                    for split in range(1, len(parts)):
                        a = cardinal(" ".join(parts[:split]))
                        b = denominator(parts[split:])
                        if (
                            a is not None
                            and b
                            and b >= 2
                            and (a == 1 or last in FRACT or last.endswith("s"))
                        ):
                            longest = (end, a, "fraction", b)
                    if longest is None and (b := denominator(parts)):
                        longest = (end, b, "ordinal", 1)
                if longest:
                    end, a, k, b = longest
                    span(i, end, self.number(a, k, b))
                    continue
            if lo in ORD or ("-" in lo and lo.split("-")[-1] in ORD):
                value = ORD.get(lo) or (CARD[lo.split("-")[0]] + ORD[lo.split("-")[-1]])
                span(i, i + 1, self.number(value, "ordinal"))
                continue
            val = cardinal(lo)
            if val is not None:
                j = i + 1
                while j < n and (v := cardinal(" ".join(low[i : j + 1]))) is not None:
                    val = v
                    j += 1
                if j < n and (low[j] in FRACT or (val == 1 and low[j] in ORD and ORD[low[j]] >= 3)):
                    den = FRACT.get(low[j], ORD.get(low[j]))
                    span(i, j + 1, self.number(val, "fraction", den))
                else:
                    span(i, j, self.number(val))
                continue
            if w in reg.names or (
                w.istitle()
                and w.replace("–", "-").split("-")[0] in reg.names
                and "-" in w.replace("–", "-")
            ):
                if w in reg.names:
                    key = reg.names[w]
                    if w.lower() in ("grassmannians", "jacobians", "lagrangians", "hessians", "gaussians"):
                        key += ":pl"
                else:
                    key = " ".join(
                        reg.names.get(part) or reg.key(part.lower())
                        for part in w.replace("–", "-").split("-")
                        if part
                    )
                span(i, i + 1, key)
                continue
            if lem[i] == "character" and self.chapter == 113:
                span(i, i + 1, reg.key("trace character") + (":pl" if lo == "characters" else ""))
                continue
            if lo == "primitive" and self.chapter == 101 and left in ("a", "the", "that", "this"):
                span(i, i + 1, reg.key("antiderivative"))
                continue
            if lo == "integral":
                # An article immediately before a bare integral often introduces an integral to evaluate.
                nominal = (
                    (pos == "NOUN" and rel not in ("compound", "amod"))
                    or right
                    in (
                        "of",
                        "over",
                        "against",
                        "converges",
                        "equals",
                        "vanishes",
                        "is",
                        "has",
                        "by",
                        "at",
                        "on",
                        "for",
                        "with",
                        ",",
                        ".",
                    )
                    and left not in ("is", "are", "be", "remain", "remains", "become", "becomes")
                )
                if right in (
                    "value",
                    "values",
                    "lattice",
                    "lattices",
                    "coefficient",
                    "coefficients",
                    "model",
                    "structure",
                    "matrix",
                    "basis",
                    "closure",
                    "map",
                    "image",
                    "element",
                    "elements",
                    "ring",
                    "form",
                    "points",
                    "coordinates",
                    "unit",
                    "entries",
                    "period",
                    "weight",
                    "comparison",
                    "representative",
                    "representatives",
                ):
                    nominal = False
                if left in ("the", "an", "this", "that", "each", "every", "its") and right in (
                    "to",
                    "as",
                    "and",
                    "is",
                    "of",
                    "for",
                    "with",
                    "from",
                    "over",
                    "has",
                    "at",
                    "in",
                    "equals",
                    "on",
                    "against",
                    "by",
                    "vanishes",
                    ".",
                    ",",
                    "which",
                ):
                    nominal = True
                out[i] = reg.key("integral" if nominal else "integral number") + ("" if nominal else ":m")
                mask.add(i)
                continue
            if lo in ("the", "a", "an"):
                mask.add(i)
                continue
            if lo in ("’s", "'s", "’", "'") and i or lo == "s" and tag == "POS" and i:
                features[i - 1].append("poss")
                mask.add(i)
                continue
            if lo in POSSESS:
                span(i, i + 1, POSSESS[lo])
                continue
            if pos == "PUNCT" or not any(c.isalpha() or c.isdigit() for c in lo):
                if lo in (".", ",", "?"):
                    out[i] = lo
                mask.add(i)
                continue

        def ending(i):
            w, le, pos, tag, h, rel, a, b = s[i]
            lo = low[i]
            children = chs[i]
            if lo in (
                "left",
                "right",
                "log",
                "norm",
                "ideal",
                "finite",
                "nonzero",
                "integral",
                "matrix",
                "place",
                "prime",
                "primefield",
                "theta",
                "unit",
                "ring",
                "character",
                "index",
                "field",
                "modulus",
                "adjoint",
                "complex",
                "real",
                "scalar",
                "polynomial",
                "rational",
                "orthogonal",
                "kernel",
                "divisor",
                "valuation",
                "quotient",
                "lattice",
                "coordinate",
                "algebra",
                "continuous",
                "determinant",
                "divisible",
                "invertible",
                "coefficient",
                "linear",
                "nonnegative",
                "integer",
                "abelian",
                "residue",
                "dimension",
                "cohomology",
                "module",
                "bundle",
                "positive",
                "negative",
                "critical",
                "upper",
                "lower",
            ) and not (lo == "place" and i == 0):
                return []
            if pos not in ("VERB", "AUX") and not (lo in IMPERATIVE and rel == "root" and not heading):
                return []
            if rel in ("aux","aux:pass") or rel=="cop" and lo in COPULAS:
                return []
            if (
                tag == "VBN"
                and rel in ("amod", "acl")
                and not any(s[j][5].startswith("aux") for j in children)
            ):
                return ["psv", "m"] if rel == "amod" else ["psv", "cv"]
            if rel == "amod":
                return ["m"]
            if heading and tag not in ("VBZ", "VBP", "VBD"):
                return ["ev"] if tag.startswith("V") else []
            aux = [low[j] for j in children if s[j][5].startswith("aux")]
            f = ["psv"] if any(s[j][5] == "aux:pass" for j in children) else []
            if (
                tag == "VBN"
                and not f
                and any(a in ("is", "are", "was", "were", "be", "been", "being") for a in aux)
            ):
                f.append("psv")
            f += [MODALS[a] for a in aux if a in MODALS][:1]
            if "would" in aux:
                f += ["cond"]
            if "to" in [low[j] for j in children if s[j][5] == "mark"]:
                return f + ["inf"]
            if any(x in ("had", "has", "have") for x in aux):
                return f + ["pp" if "had" in aux else "perf"]
            if "will" in aux or "shall" in aux:
                return f + ["fu"]
            if (
                rel in ("root", "conj", "parataxis")
                and (tag == "VB" or lo in IMPERATIVE and i < 7)
                and not aux
                and not any(
                    s[j][5].startswith("nsubj") and not any(s[g][5] == "case" for g in chs[j])
                    for j in children
                )
            ):
                return f + ["imp"]
            if tag == "VBG" and not aux:
                return f + (["ev"] if rel in ("nsubj", "obj", "obl", "nmod", "compound") else ["cv"])
            if tag == "VBN" and not aux and rel not in ("root", "conj"):
                return ["psv", "cv"]
            return f + ["pa" if tag == "VBD" or "was" in aux or "were" in aux else "gn"]

        for i, (w, le, pos, tag, h, rel, a, b) in enumerate(s):
            if i in mask:
                continue
            lo = low[i]
            key = None
            f = []
            if (
                rel in ("aux", "aux:pass")
                and h
                and (
                    lo in MODALS
                    or lo
                    in (
                        "be",
                        "is",
                        "are",
                        "was",
                        "were",
                        "been",
                        "being",
                        "have",
                        "has",
                        "had",
                        "shall",
                        "will",
                        "would",
                        "do",
                        "does",
                        "did",
                    )
                )
                and s[h - 1][2] in ("VERB", "AUX")
            ):
                continue
            if lo == "to" and rel == "mark" and h and s[h - 1][2] == "VERB":
                continue
            if lo == "to" and i + 1 < n and low[i + 1] == "be":
                continue
            if lo == "there" and rel == "expl":
                continue
            role=source_role(s,i,independent,heading,lem[i])
            sense=argument_reading(s,i) if lo in ("argument","arguments") else None
            if sense:
                key=reg.key(sense)
                f=["pl"] if lo=="arguments" else []
            elif role:
                sense,f=role
                key=reg.key(sense,"VERB" if f and f!=["pl"] else "NOUN")
            elif lo in ASSERTIONS and independent.get((a,b))!="NOUN":
                key = reg.key(ASSERTIONS[lo], "VERB")
                f = ["gn"]
            elif (
                lo in IMPERATIVE
                and not heading
                and (
                    i == 0
                    or low[:2] in (["for", "each"], ["for", "every"])
                    and i < 10
                    and i + 1 < n
                    and low[i + 1] in ("the", "a", "an", "its", "their")
                )
                and (
                    i + 1 < n
                    and low[i + 1] not in ("of", "is", "are", "and", "does", "gives", "at", "was", "has")
                )
            ):
                key = reg.key(lem[i], "VERB")
                f = ["imp"]
            elif (
                i
                and low[0] in IMPERATIVE
                and low[i - 1] in ("and", "then")
                and lo
                in IMPERATIVE
                | {
                    "move",
                    "keep",
                    "hold",
                    "vary",
                    "solve",
                    "divide",
                    "subtract",
                    "test",
                    "repeat",
                    "discard",
                    "omit",
                    "compare",
                }
                and pos not in ("DET", "ADP")
            ):
                key = reg.key(lem[i], "VERB")
                f = ["imp"]
            elif lo == "since":
                key = "because"
            elif lem[i] == "act" and pos == "VERB":
                key = reg.key("act on", "VERB")
                f = ending(i)
            elif lo == "that" and independent.get((a,b)) == "DET":
                key = reg.key("that object")
            elif lo == "that" and h and s[h-1][5] == "acl:relcl" and rel in ("nsubj","nsubj:pass","obj","obl") and independent.get(tuple(s[h-1][6:8])) not in ("NOUN","ADJ"):
                key = "which"
                f = ["a"] if rel == "obj" else []
            elif lo == "that" and pos in ("DET", "PRON") and rel not in ("mark", "ref"):
                key = reg.key("that object")
            elif rel == "cop" and lo in COPULAS:
                key = "be"
                f = ["inf" if i and low[i - 1] == "to" else "pa" if lo in ("was", "were") else "gn"]
            elif lo in ("they", "them"):
                key = "it"
                f = ["pl"] + (["a"] if rel == "obj" else [])
            elif lo in ("themselves", "itself"):
                key = "it"
                f = (["pl"] if lo == "themselves" else []) + ["refl"]
            elif lo == "we":
                key = "wepl"
            elif lo in ("not", "n't"):
                key = "not"
            elif lo in ("lie", "lies", "lying"):
                key = reg.key("be situated")
                f = ending(i) or (["gn"] if lo != "lying" else ["cv"])
            elif lo == "times":
                key = reg.key("times")
            elif lo in ("plus", "minus"):
                key = reg.key(lo)
            else:
                key = reg.key(lem[i], pos)
                f = ending(i)
                if (
                    lo
                    in (
                        "bounded",
                        "required",
                        "selected",
                        "marked",
                        "prescribed",
                        "indicated",
                        "chosen",
                        "specified",
                        "fixed",
                        "given",
                        "normalized",
                        "weighted",
                        "shifted",
                    )
                    and not any(s[j][5].startswith("aux") for j in chs[i])
                    and (
                        rel in ("amod", "acl", "compound")
                        or (
                            i
                            and low[i - 1] not in ("is", "are", "was", "were", "be", "been", "have", "has")
                            and i + 1 < n
                            and low[i + 1] in ("using", "by", "from", "at")
                        )
                    )
                ):
                    f = ["psv", "m"]
                if not f and tag in ("NNS", "NNPS") and lo != lem[i] and pos != "PROPN":
                    f = ["pl"]
                if not f and pos == "ADJ" and rel in ("amod", "compound"):
                    f = ["m"]
                if tag in ("JJR","RBR") and lo in ("smaller","larger","weaker","shorter","farther",
                    "narrower","stronger","longer","faster","closer","wider","higher","deeper","finer") and lem[i]!=lo:
                    key = "more " + key
                if tag in ("JJS","RBS") and lo in ("smallest","largest","highest","lowest","shortest",
                    "longest","weakest","deepest","finest","greatest","nearest","earliest","fewest") and lem[i]!=lo:
                    key = "most " + key
                if (
                    not f
                    and pos == "ADV"
                    and lo.endswith("ly")
                    and reg.lang.lexicon[key.split()[-1]]["pos"] not in ("adverb", "adv")
                ):
                    f = ["adv"]
            out[i] = key + "".join(":" + x for x in f)
        for i, ff in features.items():
            if out[i] and not any(c in out[i] for c in ".,?"):
                out[i] += "".join(":" + x for x in ff)

        # Within a clause, the object and complements precede its predicate. Initial
        # conditionals and later independent clauses retain their source scope.
        @lru_cache(None)
        def descend(i):
            return {i}.union(*(descend(j) for j in chs[i]))

        for i, v in enumerate(s):
            if not out[i] or v[5] in ("aux", "aux:pass") or i in mask:
                continue
            if v[5] == "cop" and low[i] in COPULAS:
                parent = v[4] - 1
                dest = parent
                for j in chs[parent]:
                    if j > i and s[j][5] in (
                        "nmod",
                        "obl",
                        "compound",
                        "amod",
                        "advmod",
                        "case",
                        "det",
                        "flat",
                        "fixed",
                    ):
                        dest = max(dest, max(descend(j)))
            elif out[i].endswith(":imp") and i == 0 and v[4] != 0:
                dest = next(
                    (
                        j - 1
                        for j in range(1, n)
                        if low[j] in (",", ".", "?", "and", "if", "when", "so", "that", "which")
                    ),
                    n - 1,
                )
            elif any(":" + f in out[i] for f in ("imp", "gn", "inf", "psv", "pa", "cv", "perf", "fu")):
                dest = i
                for j in chs[i]:
                    if j > i and s[j][5] in (
                        "obj",
                        "iobj",
                        "obl",
                        "nmod",
                        "advmod",
                        "compound:prt",
                        "nsubj",
                        "nsubj:pass",
                    ):
                        dest = max(dest, max(descend(j)))
            else:
                continue
            stop = next(
                (
                    j
                    for j in range(i + 1, dest + 1)
                    if low[j]
                    in (
                        ",",
                        ".",
                        "?",
                        "if",
                        "unless",
                        "because",
                        "whereas",
                        "although",
                        "which",
                        "whose",
                        "when",
                        "while",
                        "but",
                        "therefore",
                    )
                    or s[j][5] in ("ccomp", "advcl")
                    or low[j] == "and"
                    and any(
                        s[k][5] == "conj" and s[k][2] in ("VERB", "AUX")
                        for k in range(j + 1, min(dest + 1, n))
                    )
                ),
                dest + 1,
            )
            dest = min(dest, stop - 1)
            if dest > i:
                # Do not strand a preposition before a fronted relative or
                # interrupt a nominal coordination such as "between A and B".
                if s[dest][2] in ("ADP", "DET", "SCONJ") or low[dest] in ("of", "at", "to", "by"):
                    continue
                if dest + 1 < n and low[dest + 1] in ("and", "or"):
                    conjunction = s[dest + 1][4] - 1
                    if conjunction < 0 or s[conjunction][2] not in ("VERB", "AUX"):
                        continue
                crossed = range(i + 1, dest + 1)
                if any(
                    s[j][5] in ("acl", "acl:relcl", "ccomp", "xcomp", "advcl", "parataxis", "csubj")
                    or any(f in out[j] for f in (":gn", ":imp", ":cv", ":inf", ":pa", ":perf"))
                    or low[j]
                    in (
                        "because",
                        "that",
                        "and",
                        "or",
                        "if",
                        "then",
                        "as",
                        "until",
                        "when",
                        "which",
                        "whose",
                        "using",
                        "where",
                        "after",
                        "before",
                        "since",
                        "while",
                    )
                    for j in crossed
                ):
                    continue
                # A whole comparative or operator expression is one complement.
                # Keep the predicate medial if its proposed landing is inside it.
                if dest + 1 < n and low[dest + 1] not in (
                    ".",
                    ",",
                    "?",
                    "and",
                    "but",
                    "when",
                    "if",
                    "because",
                    "while",
                    "which",
                    "whose",
                    "where",
                    "that",
                    "since",
                    "so",
                ):
                    continue
                if s[i][3] == "VBG" and s[i][5] not in ("root", "conj"):
                    continue
                move[i] = dest
        # Head case makes an explicit patient readable when a proof predicate
        # introduces a long rightward argument. Preserve the internal order of
        # every formula and all the modifiers of the object.
        for i, v in enumerate(s):
            h = v[4] - 1
            if (
                v[5] != "obj"
                or h < 0
                or h in move
                or i <= h
                or not out[i]
                or v[2] not in ("NOUN", "PROPN", "PRON")
            ):
                continue
            if (
                v[0].lower() in ("half", "one", "zero")
                or out[i].startswith("unta_")
                or any(x in out[i] for x in (":a", ":g", ":m", ":gn", ":inf", ":imp", ":cv", ":pa", " "))
            ):
                continue
            if v[2] == "NOUN" and s[h][2] not in ("VERB", "AUX") and ":imp" not in out[h]:
                continue
            out[i] += ":a"
        ids = sorted(range(n), key=lambda i: (move.get(i, i), int(i in move), -i if i in move else i))
        if alignment is not None:
            alignment.extend(out)
        return " ".join(out[i] for i in ids if out[i]).strip()

    def compile(self):
        source = inventory()
        with gzip.open(WORK / "source-syntax.jsonl.gz", "rt", encoding="utf8") as f:
            parsed = [json.loads(line) for line in f]
        assert len(source) == len(parsed)
        self.reg.surface.update(v[0].lower() for row in parsed for s in row for v in s)
        self.reg.lemmas.update(w for w, n in self.reg.surface.items() if n > 3)
        curated = {k: v for k, v in records("readings.tsv")}
        reviewed = passage_readings()
        headtext = (RES / "headings.txt").read_text("utf8").splitlines()
        assert len(headtext) == 299 and all(headtext)

        def authored_title(n):
            parts = []
            for token in headtext[n - 1].split():
                if token.startswith("@"):
                    parts.append(self.number(int(token[1:])))
                    continue
                if token == ",":
                    parts.append(token)
                    continue
                stem, *features = token.split(":")
                owner, _, stem = stem.rpartition("/")
                label = stem.replace("_", " ")
                key = self.reg.names.get(label) or (
                    self.number(ORD[label], "ordinal") if label in ORD else self.reg.key(label)
                )
                parts.append((owner + "/" if owner else "") + ":".join([key, *features]))
            return " ".join(parts)

        units = []
        titles = {}
        number_records = []
        for row, sentences in zip(source, parsed):
            p = row["p"]
            self.paragraph = p
            kind = row["kind"]
            n = row.get("number")
            quote = row["parse"]
            after = 0
            self.chapter = row["chapter"]
            joined = []
            for sent in sentences:
                if joined and joined[-1][-1][0] not in (".", "?", "!"):
                    shift = len(joined[-1])
                    for word in sent:
                        if word[4]:
                            word[4] += shift
                    joined[-1].extend(sent)
                else:
                    joined.append(sent)
            sentences = [whole_words(s) for s in joined]
            if kind in ("Contentsentry", "Heading1"):
                if n not in titles:
                    titles[n] = [authored_title(n)]
                analyses = titles[n]
            else:
                analyses = []
                for j, s in enumerate(sentences, 1):
                    uid = f"rh.{p:04}.{j:02}"
                    start = s[0][6]
                    source = quote[start:s[-1][7]]
                    analyses.append(self.sentence(s, kind != "prose",
                        prime_to=prime_to_readings(uid, source, start),
                        one_senses=one_readings(uid, source, start)))
            if kind in ("Contentsentry", "Heading1"):
                assert len(analyses) == 1
                digits = kind == "Contentsentry"
                a = (
                    ("" if digits else self.reg.key("chapter") + " ")
                    + self.number(n, mode="digits" if digits else "words")
                    + " . "
                    + analyses[0]
                )
                if digits:
                    a += " , " + self.number(row["sourceFolio"], mode="digits")
                rec = [(row["source"], a, 0, len(row["source"]))]
            else:
                rec = []
                for j, (s, a) in enumerate(zip(sentences, analyses)):
                    start, end = s[0][6], s[-1][7]
                    assert not quote[after:start].strip()
                    after = end
                    fix = curated.get(f"{p}.{j + 1}")
                    if fix:
                        a = fix
                    rec.append((quote[start:end], a, start, end))
                assert not quote[after:].strip()
            for j, (src, a, start, end) in enumerate(rec, 1):
                uid = f"rh.{p:04}.{j:02}"
                if uid in reviewed:
                    a = apply_reading(reviewed[uid], src, a)
                a = re.sub(
                    r"@([0-9]+)(?:/([0-9]+))?",
                    lambda m: self.number(int(m[1]), "fraction" if m[2] else "cardinal", int(m[2] or 1)),
                    a,
                )
                a = re.sub(r"\[([^]]+)\]", lambda m: self.reg.names.get(m[1]) or self.reg.key(m[1]), a)
                for number in re.finditer(r"\bunta_(cardinal|ordinal|fraction|times|fold)_([a-j]+)_over_([a-j]+)(_digits)?\b", a):
                    if number[0] not in self.nums:
                        digits = str.maketrans("abcdefghij", "0123456789")
                        key = self.number(int(number[2].translate(digits)), number[1],
                                          int(number[3].translate(digits)), "digits" if number[4] else "words")
                        assert key == number[0], (uid, key, number[0])
                if f"{p}.{j}" in curated:
                    a = re.sub(
                        r"(?<![:a-z_])([a-z_]+)",
                        lambda m: m[0]
                        if m[0].startswith("math_") or m[0] in self.lang.lexicon or m[0] in self.lang.possessors
                        else self.reg.key(m[0]),
                        a,
                    )
                a = normalize_analysis(uid, a, src, row.get("number",row["chapter"]))
                for key in re.findall(r"\bmath_[a-z_]+", a):
                    if key.startswith("math_math_"):
                        raise ValueError((uid, "Repeated mathematical key prefix", key))
                    if key not in self.lang.lexicon:
                        label = key.removeprefix("math_").replace("_", " ")
                        if self.reg.key(label) != key:
                            raise ValueError((uid, "Unrecognized editorial reading", key))
                try:
                    result = self.lang.compile(a)
                except Exception as ex:
                    raise ValueError((uid, src, a)) from ex
                if not result["text"].strip():
                    raise ValueError((uid, src))
                keys = result["keys"]
                for k in set(keys):
                    if k in self.reg.entries and len(self.uses[k]) < 4:
                        self.uses[k].append(uid)
                    if k in self.nums:
                        number_records.append((uid, k))
                units.append(
                    dict(
                        id=uid,
                        chapter="Contents"
                        if kind in ("Contentsentry", "Contentstitle")
                        else ("Chapter " + str(row["chapter"]) if row["chapter"] else "Title"),
                        reference=f"{row['chapter']}.{p}.{j}",
                        sourceParagraph=p,
                        sourceOffsets=[start, end],
                        kind=kind,
                        source=src,
                        analysis=a,
                        **({"individualReading": {
                            "analysisSha256":sha256(reviewed[uid]["analysis"].encode()).hexdigest(),
                            "decision":reviewed[uid]["decision"]
                        }} if uid in reviewed else {}),
                        **result,
                    )
                )
        for e in self.uses:
            self.reg.entries[e]["sourceUnits"] = self.uses[e]
        # Retain entries used as derivation roots even if they do not stand alone here.
        needed = set(self.uses)
        for _ in range(12):
            more = {
                r for k in needed for r in self.reg.entries[k]["derivationKeys"] if r in self.reg.entries
            }
            if more <= needed:
                break
            needed.update(more)
        additions = {k: self.reg.entries[k] for k in sorted(needed)}
        # A more exact compound may displace a first-edition word in every
        # current passage. Keep its documented sense available to later books.
        from tools.riemann_review_workbench import FIRST
        first = json.loads((FIRST.parents[1]/"mathematical-prose/lexicon.json").read_bytes())["entries"]
        for key, before in first.items():
            if before["status"]!="working-sense" or key in additions or key in redirects():
                continue
            entry={k:v for k,v in before.items() if k not in ("sourceUnits","example")}
            entry.update(sourceUnits=[],firstEditionWitnesses=before.get("sourceUnits",[]))
            additions[key]=entry
            self.lang.lexicon[key]=entry
            self.lang.glosses[key]=entry["label"]
        # Some English spellings share a slot after accent or morphology
        # normalization. Apply the reviewed definition to the published identity.
        # Preserve the first-pass parser tags used by the source-bound edits.
        # Publish the reviewed grammatical class with the resulting native entry.
        for key, entry in additions.items():
            if key in self.reg.word_classes:
                entry["pos"] = self.reg.word_classes[key]
            label = entry["label"]
            if label in self.reg.sense_review:
                entry.update(meaning=self.reg.sense_review[label], status="reviewed")
        by_id = {u["id"]: u for u in units}
        for key, e in additions.items():
            refs = e.get("sourceUnits", [])
            if refs:
                u = by_id[refs[0]]
                e["example"] = {k: u[k] for k in ("id", "source", "text", "gloss")}
        used = {k for u in units for k in u["keys"]} | set(additions) | {"this", "book", self.reg.key("source")}
        with gzip.open(WORK / "compiled-language.json.gz", "wt", encoding="utf8") as f:
            json.dump(
                {
                    k: dict(
                        self.lang.lexicon[k],
                        label=self.lang.glosses.get(k, self.lang.lexicon[k].get("label", k)),
                    )
                    for k in sorted(used)
                },
                f,
                ensure_ascii=False,
                separators=(",", ":"),
            )
        ledger = dict(
            book=TITLE,
            editionLabel="Four-column progressive edition",
            languageVersion="0.14 · mathematical prose",
            sourceLabel="Supplied English",
            sourceSha256=SOURCE_SHA,
            units=units,
        )
        ledger_stage = WORK / "ledger.json.gz.part"
        with gzip.open(ledger_stage, "wt", encoding="utf8", compresslevel=4) as out:
            json.dump(ledger, out, ensure_ascii=False, separators=(",", ":"))
        ledger_stage.replace(WORK / "ledger.json.gz")
        write(WORK / "dictionary-additions.json", dict(register="Mathematical prose", entries=additions))
        write(RES / "lexicon.json", dict(edition=TITLE, sourceSha256=SOURCE_SHA, entries=additions))
        with gzip.open(WORK / "unta-readings.json.gz", "wt", encoding="utf8") as f:
            json.dump(dict(forms=self.nums, occurrences=number_records), f, ensure_ascii=False)
        print(
            len(units),
            "units,",
            len(additions),
            "entries,",
            len(number_records),
            "number occurrences",
            flush=True,
        )
        return ledger


if __name__ == "__main__":
    Translator(Register()).compile()
