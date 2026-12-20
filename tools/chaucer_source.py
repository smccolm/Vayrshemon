"""Source ownership and alignment of Middle English morphological evidence."""

from pathlib import Path
import zipfile, gzip, json, re, hashlib, sys, pickle, unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[1]
TITLE = "The Canterbury Tales"
BOOK = ROOT / "Saves" / (TITLE + " - Four-Column Progressive Edition")
WORK = BOOK / "Working"
CACHE = ROOT / ".local/chaucer"
SOURCE = (
    ROOT
    / "Inputs/Sources/Foundations of Literature and Culture/01 - Early English and medieval Britain/Geoffrey Chaucer - The Canterbury Tales.txt"
)
HASH = "1618e21c0c526d21dacd75077c0de5201795a66bb14b9359ffe97f842462490a"
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == HASH
LINES = [""] + SOURCE.read_text("utf8").splitlines()
OFF = [0]
for line in LINES[1:]:
    OFF.append(OFF[-1] + len(line) + 1)
WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*|\d+º?")
START = [
    74,
    942,
    3209,
    3294,
    3969,
    4040,
    4451,
    4498,
    4563,
    4710,
    5897,
    11147,
    12015,
    12430,
    12471,
    12844,
    12895,
    13488,
    13551,
    14889,
    14926,
    16107,
    16132,
    16145,
    16858,
    16883,
    10151,
    10446,
    10493,
    10634,
    5932,
    6399,
    6447,
    6683,
    6713,
    7011,
    8413,
    8522,
    9437,
    9498,
    10132,
    17786,
    17935,
    18435,
    18608,
    19380,
    19493,
    19758,
    19841,
]
HEAD = [1, 74, 4563, 10151, 11147, 13488, 16132, 17786, 19380, 19758, 22358]


def group(i):
    return sum(i >= a for a in HEAD) - 1


def kind(i):
    if i < 74:
        return "contents"
    if (
        7015 <= i < 8411
        or 19849 <= i < 22355
        and i
        not in {
            20354,
            20540,
            20542,
            20543,
            20555,
            20745,
            20769,
            20841,
            20883,
            21197,
            21258,
            21386,
            21419,
            21585,
            21622,
            21658,
            21676,
            21877,
            21994,
            22175,
            22176,
            22326,
        }
    ):
        return "prose"
    if LINES[i].startswith("  ") and i not in {944, 945, 6403, 10497, 17890, 17891}:
        return "verse"
    return "heading"


def save(f, data):
    f.parent.mkdir(exist_ok=True, parents=True)
    with gzip.open(f, "wt", encoding="utf8") if f.suffix == ".gz" else f.open("w", encoding="utf8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=None if f.suffix == ".gz" else 1)


def read(f):
    with gzip.open(f, "rt", encoding="utf8") if f.suffix == ".gz" else f.open(encoding="utf8") as stream:
        return json.load(stream)


def fold(x):
    return (
        "".join(c for c in unicodedata.normalize("NFD", x.lower()) if c.isalpha() or c.isdigit())
        .replace("þ", "th")
        .replace("ȝ", "y")
    )


def matchform(x):
    return re.sub(r"(.)\1+", r"\1", fold(x).translate(str.maketrans("yju", "iiv"))).removesuffix("e") or fold(
        x
    )


def language():
    from tools.editorial_language import load_current
    from tools.bacon_working import language as inherited
    from tools.bacon_register import load_into
    from tools.automation_register import load_into as mech

    parent, _ = load_current()
    lang = inherited()
    load_into(lang)
    mech(lang)
    assert all(lang.suffix[k][0] == v[0] for k, v in parent.suffix.items())
    return lang


def branch():
    from vayrshemon.forge import ForgeProject
    import sqlite3

    pin = read(ROOT / "data/language/current.json")
    target = ROOT / "Saves/Archive/Language Development - Chaucer/Chaucer.vayforge"
    target.parent.mkdir(exist_ok=True, parents=True)
    if not target.exists():
        with (
            sqlite3.connect((ROOT / pin["forgeProject"]).resolve().as_uri() + "?mode=ro", uri=True) as src,
            sqlite3.connect(target) as dst,
        ):
            src.backup(dst)
    project = ForgeProject(target)
    status = project.status()
    name = "chaucer-2026-12-17"
    if not any(b["name"] == name for b in status["branches"]):
        status = project.branch(name, status["generation"], version=pin["forgeHead"])
    assert status["branch"] == name
    save(
        WORK / "forge-reference.json",
        dict(
            project=str(target.relative_to(ROOT)),
            parent=pin["forgeHead"],
            branch=name,
            head=status["head"],
            additions="Working/dictionary-additions.json",
        ),
    )


def align():
    sys.path.insert(0, str(CACHE))
    from rapidfuzz.distance import Levenshtein as Lev

    z = zipfile.ZipFile(CACHE / "data.zip")
    g = ET.fromstring(z.read("benson-glosses.xml"))
    pos = {p.get("id"): p.get("tag") for p in g[0]}
    lm = {p.get("id"): (p.findtext("word"), p.findtext("definition")) for p in g[1]}
    gloss = {p.get("id"): (pos[p.get("pos")], *lm[p.get("lemma")]) for p in g[2]}
    data = re.split(r"<head>[^<]+</head>", z.read("works/cha/can.xml").decode())[1:]
    assert len(data) == len(START)

    def stream(words):
        seq = []
        indexes = []
        for j, w in enumerate(words):
            v = matchform(w)
            seq.append(v + " ")
            indexes.extend([j] * len(v) + [-1])
        return "".join(seq), indexes

    result = {}
    counts = Counter()
    allforms = defaultdict(Counter)
    for n, (start, part) in enumerate(zip(START, data)):
        end = min(i for i in START + [22358] if i > start)
        left = [
            (i, j, m[0])
            for i in range(start, end)
            if kind(i) in ("prose", "verse")
            for j, m in enumerate(WORD.finditer(LINES[i]))
        ]
        right = []
        for w in re.finditer(
            r'<w id="([^"]+)"\s+lemma="([^"]*)"\s+pos="([^"]*)"\s+bensonGloss="([^"]*)"[^>]*>([^<]*)</w>',
            part,
        ):
            id_, lemma, tag, k, word = w.groups()
            lemma = re.sub(r" ?\([^)]*\)", "", lemma).lower().strip()
            x = (word, lemma, tag, *gloss.get(k, ("", "", "")))
            allforms[fold(word)][x] += 1
            right.append((id_, x))
        assert len(right) == part.count("<w "), (n, len(right), part.count("<w "))
        a, ai = stream(w[2] for w in left)
        b, bi = stream(w[1][0] for w in right)
        hits = defaultdict(Counter)
        for op, i, ii, j, jj in Lev.opcodes(a, b):
            if op == "equal":
                for h, k in zip(ai[i:ii], bi[j:jj]):
                    if h >= 0 and k >= 0:
                        hits[h][k] += 1
        for h, (i, j, s) in enumerate(left):
            if h not in hits:
                continue
            links = sorted(
                k
                for k, v in hits[h].items()
                if v >= min(len(matchform(right[k][1][0])), 2) or v >= len(matchform(s))
            )
            if not links:
                continue
            aa = matchform(s)
            bb = matchform("".join(right[k][1][0] for k in links))
            score = Lev.normalized_similarity(aa, bb)
            if score < 0.45:
                continue
            counts["exact" if aa == bb else "variant"] += 1
            result[i, j] = [right[k] for k in links]
        counts["total"] += len(left)
    print(counts, flush=True)
    pickle.dump((result, allforms), open(CACHE / "align.pkl", "wb"))


if __name__ == "__main__":
    if "forge" in sys.argv:
        branch()
    elif "language" in sys.argv:
        pickle.dump(language(), open(CACHE / "lang.pkl", "wb"))
    else:
        align()
