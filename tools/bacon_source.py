"""Index the supplied Bacon transcription. Changes apply only to the parser's copy."""

from hashlib import sha256
from functools import lru_cache
from pathlib import Path
import json, re, gzip
from tools.galileo_source import SPELLING, vocabulary, parser

ROOT = Path(__file__).resolve().parents[1]
TITLE = "The Advancement of Learning"
BOOK = ROOT / "Saves" / (TITLE + " - Four-Column Progressive Edition")
WORK = BOOK / "Working"
CACHE = ROOT / ".local/bacon"
SOURCE = ROOT / "Inputs/Sources" / ("Francis Bacon - " + TITLE + ".txt")
HASH = "755a5a421bd6f270165f8ecb34895d36a83c51e5939034a77c79d097c95b0985"
assert sha256(SOURCE.read_bytes()).hexdigest() == HASH
LINES = {i: t for i, t in enumerate(SOURCE.read_text("utf-8-sig").splitlines(), 1) if t.strip()}
CACHE.mkdir(exist_ok=True, parents=True)
WORK.mkdir(exist_ok=True, parents=True)
WORD = r"〈[^〉]*〉|[A-Za-zÀ-ÿ̄•…]+|&c\.?|&|\d+"


def pairs(text):
    return dict(a.split("=", 1) for a in text.split())


FIX = {
    **SPELLING,
    **pairs("""
tvvoo=two proficience=progress aduancement=advancement diuine=divine humane=human
vpon=upon vppon=upon vnder=under vnlesse=unless vnto=unto vntill=until
themselues=themselves themselus=themselves themselvs=themselves iudgement=judgment iudgment=judgment
aduise=advise maiesties=majesty's maiestie=majesty maiesty=majesty kings=kings
wee=we hee=he hir=her shee=she vs=us mee=me bee=be bene=been ben=been beene=been beeing=being
thee=thee doe=do doo=do didst=did sayth=says saith=says sayd=said doeth=does doth=does shal=shall wil=will
haue=have liue=live giue=give neuer=never euer=ever knowne=known beleeue=believe
therefore=therefore therfore=therefore therof=thereof knowledg=knowledge poesie=poesy poesy=poesy
diuinitie=divinity philosophie=philosophy phisicke=physic physicke=physic phisique=physic
diuines=theologians politique=political politiques=statesmen ciuill=civil ciuile=civil
wisedome=wisdom arte=art artes=arts diuers=diverse diuerse=diverse
commeth=comes becommeth=becomes maketh=makes vseth=uses yee=you seemeth=seems appeareth=appears
onely=only alwaies=always alwayes=always then=then noe=no nowe=now againe=again
partes=parts ii=ii liuing=living seene=seen greatnesse=greatness
euen=even heauen=heaven obseruation=observation generall=general
ouer=over ouercome=overcome euill=evil euery=every euerything=everything
vse=use vsefull=useful vniuersall=universal vniuersality=universality
shew=show sheweth=shows shewed=showed shewes=shows shewing=showing
wheras=whereas wherin=wherein wherof=whereof wherby=whereby alreadie=already
aswell=as_well inuentiō=invention inuention=invention enquirie=inquiry enquire=inquire
mans=man's mens=men's gods=gods christes=christ's christs=christ's others=others
dutie=duty loue=love minde=mind kinde=kind finde=find haue=have
eare=ear forme=form motion=motion termes=terms receiued=received
one=one that=that this=this I=I vp=up vpper=upper
vsually=usually yong=young countrey=country sort=sort
diuision=division meane=mean meanes=means fee=fee
goe=go passe=pass layd=laid endes=ends therin=therein naturall=natural
&=and &c.=etcetera &c=etcetera antiquitie=antiquity principall=principal
thinges=things eies=eyes meerely=merely bee=be sutable=suitable
shalbe=shall_be wilbe=will_be inough=enough is=is he=he heare=hear
moreouer=moreover yee=you vtter=utter vttered=uttered euen=even
"""),
}


def table(name):
    p = WORK / name
    return p.read_text("utf-8-sig").splitlines() if p.is_file() else []


FIX.update(pairs(" ".join(table("spellings.txt"))))


@lru_cache(None)
def valid(v):
    known = vocabulary()
    if v in known or v in {
        "the",
        "you",
        "of",
        "an",
        "a",
        "it",
        "him",
        "they",
        "we",
        "us",
        "no",
        "as",
        "so",
        "if",
        "who",
        "then",
        "or",
        "them",
        "will",
        "not",
        "our",
        "than",
        "which",
        "and",
        "where",
        "indeed",
        "there",
        "but",
        "to",
        "never",
        "what",
        "how",
        "that",
        "their",
        "yet",
        "these",
        "my",
        "such",
        "upon",
        "into",
        "its",
        "some",
        "without",
        "from",
        "his",
        "with",
        "this",
        "her",
        "in",
        "at",
        "does",
        "all",
        "me",
        "your",
        "unto",
        "i",
        "very",
        "about",
        "other",
        "too",
        "when",
        "for",
        "by",
        "more",
        "those",
        "should",
        "would",
        "have",
        "must",
        "might",
        "could",
        "thereof",
        "therein",
        "wherein",
        "thereby",
        "thus",
        "because",
        "neither",
        "either",
        "toward",
        "nor",
        "between",
        "against",
        "though",
        "through",
        "also",
        "etcetera",
        "many",
        "most",
        "while",
        "each",
        "both",
        "may",
        "shall",
        "whether",
        "cannot",
        "among",
        "under",
        "according",
        "every",
        "themselves",
        "ones",
        "those",
        "therefore",
        "thereunto",
        "only",
        "whereby",
        "since",
        "himself",
        "myself",
        "itself",
        "itself",
        "into",
        "often",
        "before",
        "within",
        "above",
        "after",
        "again",
        "others",
        "further",
        "been",
        "were",
        "is",
        "was",
        "had",
        "did",
        "are",
        "be",
        "has",
        "being",
        "am",
        "wrote",
        "brought",
        "known",
        "made",
        "took",
        "taken",
        "found",
        "spoke",
        "taught",
        "thought",
        "given",
        "sought",
        "done",
        "went",
        "better",
        "greatest",
        "greater",
        "least",
        "poesy",
        "likewise",
        "herein",
        "hence",
        "thee",
        "thou",
        "thy",
        "whose",
        "whom",
        "whereof",
        "therefore",
        "else",
        "whereas",
    }:
        return True
    if len(v) > 3 and v.endswith("s") and v[:-1] in known:
        return True
    if v.endswith("ies") and v[:-3] + "y" in known:
        return True
    if v.endswith(("ed", "es", "ing", "er", "est")):
        b = v[:-3] if v.endswith(("ing", "est")) else v[:-2]
        return any(x in known for x in (b, b + "e", b[:-1] if b[-1:] == b[-2:-1] else ""))
    return False


@lru_cache(None)
def normal(raw):
    w = raw.lower()
    if w in FIX:
        return FIX[w]
    w = re.sub(r"̄(?=[pbm])|(?<=u)̄|(?<=i)̄(?=p)|(?<=fro)̄|(?<=the)̄|(?<=who)̄", "m", w).replace("̄", "n")
    if w in FIX:
        return FIX[w]
    if valid(w):
        return w
    v = re.sub("^v", "u", w).replace("vv", "w")
    v = re.sub(r"(?<=[aeiou])u(?=[aeioy])", "v", v)
    v = re.sub(r"(?<=[bdlnrs])u(?=[aeioy])", "v", v)
    v = (
        re.sub(r"^i(?=[auoe])", "j", v)
        .replace("iect", "ject")
        .replace("iud", "jud")
        .replace("iust", "just")
        .replace("iur", "jur")
        .replace("ini", "ini")
    )
    for a, b in [
        ("persw", "persu"),
        ("imploy", "employ"),
        ("encrease", "increase"),
        ("ioyn", "join"),
        ("ioy", "joy"),
        ("oyce", "oice"),
        ("yeere", "year"),
        ("seuer", "sever"),
        ("nesse", "ness"),
        ("full", "ful"),
        ("allie", "ally"),
        ("icke", "ic"),
        ("icks", "ics"),
        ("ick", "ic"),
        ("ieue", "ieve"),
        ("eele", "eel"),
        ("auour", "avour"),
        ("beeing", "being"),
    ]:
        v = v.replace(a, b)
    for x in dict.fromkeys([v, w, v.replace("y", "i"), w.replace("y", "i"), v.replace("i", "y")]):
        if x in FIX:
            return FIX[x]
        if valid(x):
            return x
        if x.endswith("eth") and len(x) > 4:
            for b in (x[:-3], x[:-3] + "e", x[:-4], x[:-4] + "y"):
                if valid(b):
                    return b + ("es" if b.endswith(("s", "ch", "sh", "x", "o")) else "s")
        for end, to in [
            ("ie", "y"),
            ("ies", "ies"),
            ("all", "al"),
            ("ll", "l"),
            ("es", "s"),
            ("e", ""),
            ("lie", "ly"),
            ("tie", "ty"),
            ("nes", "ness"),
            ("lly", "ly"),
            ("ie", "ey"),
            ("yn", "in"),
            ("ye", "y"),
            ("our", "or"),
            ("ent", "ant"),
            ("ance", "ence"),
            ("ence", "ance"),
        ]:
            if x.endswith(end) and valid(x[: -len(end)] + to):
                return x[: -len(end)] + to
        if len(x) > 3 and x.endswith("e") and x[-2] == x[-3] and valid(x[:-2]):
            return x[:-2]
        if x.endswith("es") and x[-3] == x[-4:-3] and valid(x[:-3] + "s"):
            return x[:-3] + "s"
    return w


JOINS = dict(
    l.split("=")
    for l in """Y ea=yes
iust ly=justly
ob serued=observed
know, ing=knowing
eue ry=every
sup osed=supposed
ha sty=hasty
A  gent=agent
fruit ful=fruitful
elegāt ly=elegantly
vouch safes=grants
plat forme=plan
fore sight=foresight
hereto fore=previously
ship-wrack=shipwreck
25. hundred=2500
the. 7. from=the 7 from
our selues=ourselves
them selues=themselves
him selfe=himself
it selfe=itself
con ducted=conducted
ap •…lying=applying
Artax •…xes=Artaxerxes
ER •…ING=erring
HETE •…=anomalies
D•… VINE=divine
A•… FCTS=affections
THEOL'OGIE=theology
subti'e=subtle
inconue niences=inconveniences
Enem'es=enemies
cō sidereth=considers
com-paratiue=comparative
Mag nifying=magnifying
loo kers=spectators
opini on=opinion
mea suring=measuring
crea tures=creatures
reinteg ations=restorations
particu lar=particular
cō trary=contrary
pri uate=private
cer tain=certain
vt most=utmost
long animity=patience
Empe riques=empirics
ora tors=orators
refrai ned=restrained
ver tue=virtue
A thenians=Athenians
Beau ty=beauty
so dainly=suddenly
sub verted=subverted
Cō versation=conversation
obser, uation=observation
cō cerned=concerned
ex cepte=except
ag•…e, able=agreeable
argu mente=argument
circumstā ces=circumstances
circū rence=circumference
syl logisme=syllogism
in wardnesse=intimacy
prin cipally=principally
cō mon=common
Cice ro=Cicero
trium virs=triumvirs
par ticular=particular
instruc tiōs=instructions
consū mation=consummation
th'=the""".splitlines()
)
FIX.update(
    pairs(
        """anic=any vvelast=we_last doc=do caulm=calm sideration=consideration droumy=muddy thother=the_other cha=damagedtext frō=from vp=up prooues=proves did=did whilst=while thogh=though cānot=cannot
whatsoeuer=whatever beheld=beheld said=said sayeth=says sette=set said=said vnderstood=understood euery=every
amongst=among it self=itself 〈◊〉=damagedtext 〈◊◊〉=damagedtext 〈◊◊◊〉=damagedtext ice=ice
slept=slept told=told knew=knew caught=caught ran=ran got=got spoke=spoke written=written met=met put=put led=led sent=sent gave=gave
came=came made=made borne=born began=began beganne=began grew=grew fell=fell able=able doe=do shalt=shall learnt=learned taught=taught held=held
poesie=poesy office=office cause=cause causes=causes hath=has god=God gods=Gods salomon=Solomon iesus=Jesus iob=Job iohn=John
""".replace(" it self=itself", "")
    )
)
JOINED = re.compile("|".join(map(re.escape, JOINS)) + r"|" + WORD)


def quotes():
    data = {}
    for l in table("quotations.tsv"):
        n, a, t, v = l.split("\t")
        n = int(n)
        a = int(a)
        assert LINES[n][a : a + len(t)] == t, (n, t)
        data.setdefault(n, []).append((a, a + len(t), v))
    return data


def prepare(s, start, end):
    out = []
    off = []

    def put(t, a, b):
        out.append(t)
        off.extend([(a, b)] * len(t))

    i = start
    for m in JOINED.finditer(s, start, end):
        a, b = m.span()
        w = m[0]
        for j in range(i, a):
            put(s[j] if s[j] not in "¶’'" else " ", j, j + 1)
        v = JOINS.get(w) or normal(w)
        if w == "〈1 page duplicate〉":
            v = "duplicatepage"
        if w in ("S", "M", "L", "K", "Ma", "Aug") and s[b : b + 1] in (".", ":"):
            v = {"S": "saint", "L": "Lucius", "M": "Marcus", "K": "king", "Ma": "majesty", "Aug": "Augustus"}[
                w
            ]
        if w == "Car":
            v = "Carr"
        if w == "ro" and s[b : b + 10].startswith(" retourne"):
            v = "to"
        if w == "fould" and s[b : b + 7].startswith(" euery"):
            v = "sold"
        if w.startswith("〈 in non"):
            v = "unwrittenscript"
        if w.isupper() and len(w) > 3 and v == w.lower() and not valid(v):
            v = normal(w.lower().replace("v", "u"))
        if w.istitle() and v.islower() and not valid(v) and not w.lower() in FIX:
            v = v.capitalize()
        if "•" in v or "…" in v:
            v = "damagedtext"
        if v == "cannot":
            v = "can not"
        if v == "etcetera":
            v = "and other things"
        v = v.replace("_", " ")
        if w.endswith("eth") and v.endswith("s") and valid(v[:-1] + "e") and not valid(v[:-1]):
            v = v[:-1] + "es"
        put(v, a, b)
        i = b
    for j in range(i, end):
        put(s[j], j, j + 1)
    return "".join(out), off


def readings():
    from tools.translation_policy import display

    cited = quotes()
    for n, t in LINES.items():
        if not display(t):
            continue
        pos = 0
        for a, b, v in cited.get(n, []) + [(len(t), len(t), None)]:
            assert a >= pos, (n, a, pos)
            if t[pos:a].strip():
                norm, off = prepare(t, pos, a)
                yield n, pos, a, norm, off, False
            if v:
                yield n, a, b, v, [(a, b)] * len(v), True
            pos = b


def scan(arg):
    n, a, b, norm, off, q = arg
    res = parser.parse({"p": n, "parse": norm})
    for words in res:
        for token in words:
            token[6], token[7] = off[token[6]][0], off[token[7] - 1][1]
    return [n, a, b, q, res]


def syntax():
    from concurrent.futures import ProcessPoolExecutor

    assert sha256(parser.MODEL.read_bytes()).hexdigest() == parser.MODEL_SHA
    # Keep the parse as part of the edition, so future builds do not depend on the local parser installation.
    with (
        ProcessPoolExecutor(8, initializer=parser.setup_parser) as pool,
        gzip.open(CACHE / "parse.tmp", "wt", encoding="utf8") as f,
    ):
        for j, item in enumerate(pool.map(scan, readings(), chunksize=5)):
            f.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
            if not j % 300:
                print("Parsed", j, flush=True)
    (CACHE / "parse.tmp").replace(WORK / "syntax.jsonl.gz")


if __name__ == "__main__":
    syntax()
