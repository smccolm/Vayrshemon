"""Four-column Canterbury Tales: clause analysis and source ownership."""

from tools.chaucer_lexicon import *
from tools.translation_policy import validate_edition, display
from itertools import groupby
from tools.chaucer_revision import VERSIONS, contextual, derive, prose_chunks

CARD = {
    x: n
    for n, x in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
    )
}
CARD.update(
    tway=2,
    thirty=30,
    forty=40,
    fifty=50,
    sixty=60,
    seventy=70,
    eighty=80,
    ninety=90,
    hundred=100,
    thousand=1000,
    million=1000000,
    dozen=12,
)
ORD = {
    x: i
    for i, x in enumerate(
        "zero first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split()
    )
    if i
}
ORD.update(
    dict(
        fourthe=4,
        ferthe=4,
        fifthe=5,
        sixthe=6,
        seventhe=7,
        eightethe=8,
        eighthe=8,
        ninthe=9,
        tenthe=10,
        twelfthe=12,
        eightetethe=18,
        thridde=3,
        thirde=3,
        secounde=2,
        twentithe=20,
        secunde=2,
    )
)
HEAD = mapping("""
concerning=de against=contra of=deof and=et king=rege count=comite illustrious=illustri,illustrium
great=illustrium famous=illustrium man=virorum fall=casibus remedy=remedium,relevacio
pride=superbia,superbie envy=inuidia,inuidie anger=ira,ire sloth=accidia,accidie greed=auaricia,avaricie
gluttony=gula,gule lust=luxuria,luxurie confession=confessione satisfaction=satisfaccione
sin=peccatum,peccatis penance=penitentie,penitencie same=eiusdem their=eorum mortal=mortalibus
consequence=dependenciis circumstance=circumstanciis kind=speciebus seven=septem
introduction=introduction epilogue=epilogue prologue=prohemium invocation=inuocacio envoy=lenvoy
tragedy=tragedia to=ad dominus=dominus compiler=compiler compile=compiled have=have
mercy=mercy soul=soule whose=whos life=lyf nun=nonne company=companye contents=contents take=taketh
book=book parson=persones tales=tales name=nominis
""")
HNAME = mapping("""
peter=petro spain=ispannie cyprus=cipro barnabo=barnabo lombardy=lumbardia ugolino=hugelino pisa=pize
nebuchadnezzar=nabugodonosor balthasar=balthasar zenobia=cenobia julius=iulio caesar=cesare antiochus=anthiocho
alexander=alexandro croesus=cresus samson=sampson holofernes=oloferno geoffrey=geoffrey,geffrey
lucifer=lucifer adam=adam thopas=thopas oxford=oxonford,oxenford nero=nero gamelyn=gamelyn
hercules=hercules bath=bath,bathe january=ianuarie cecilia=cecile mary=mariam
canterbury=canterbury,caunterbury chaucer=chaucer,chaucers prudence=prudence melibee=melibee,melibeus
jesus=iesu christ=crist chanticleer=chauntecleer pertelote=pertelote
""")
SPECIALS = {
    "prologue": "tale-start",
    "epilogue": "tale-end",
    "contents": "tale-contents",
    "squire": "squire-man",
    "clerk": "clerk-scholar",
    "summoner": "court-summoner",
    "miller": "miller-grain",
    "hostelry": "inn",
    "palmer": "palm-pilgrim",
    "canon": "religious-canon",
}
LAT = mapping("""
love=amor conquer=vincit all=omnia what=quid question=questio law=iuris angel=angelus to=ad virgin=virginem
principle=principio father=pater,patre our=noster my=ma,meum,mon lady=dame who=qui,la lord=dominus,domine
gentle=alma redeemer=redemptoris mother=mater son=filius beginning=oriens cause=causa efficient=efficiens
remote=longinqua near=propinqua god=deus here=hic i=je,iay,jay you=vous say=dy without=sanz doubt=doute
root=radix evil=malorum be=est greed=cupiditas with=cum hymn=te man=hominis woman=mulier confusion=confusio
heart=cor break-out=eructavit sex=coitu of=de sun=sol moon=luna unknown=ignotum by=per more-unknown=ignotius,ignocius
all=tout lose=perdu time=temps and=et labour=labour king=rex jew=iudeorum,judeorum angry=irascimini
forbid=nolite sin=peccare swear=iurare not=non name=nomen other=aliud under=sub heaven=celo
chapter=capitulo book=libro city=civitate act=actuum sixth=sexto fifth=quinto fourth=quarto second=secundo third=tertio ninth=nono
sorrow=tristicia strength=fortitudo fruit=fructus hundredfold=centesimus truly=veritate judgement=iudido justice=iustida
""")
WIDE = mapping("""
in=inne yet=yet through=thurgh little=lite,lyte woman=womman both=bothe back=agayn
lie=ligge taste=smack would=wolde spit=spette folk=folke they=they land=lond
together=togider,togidere,ytogidere at=atte upon=upon on=on for=for as=as all=al,alle by=by
if=if or=or therefore=therfore why=why day=day body=body nothing=nothing never=nevere,never
not=nat,noght,naught,not other=other go=goon attention=heed unto=unto from=fro
""")
MANUAL = {
    1: "^geoffrey ^chaucer:g complete:m work:pl",
    3: "^canterbury:g tale:pl",
    5: "tale-contents",
    7: "^canterbury:g tale:pl",
    76: "here ^canterbury:g tale:pl:g book begin:pr.",
    78: "when april_source he:g sweet:m pilgrim-shower:pl with",
    79: "march_calendar:g drought:a root to pierce:perf,",
    80: "and every vein:a such:m spring-rain in bathe:perf,",
    81: "which:g power from flower bear:psv:pr;",
    82: "when ^zephyr also he:g sweet:m breath with",
    83: "every wood and heath in breathe:perf",
    84: "tender:m shoot-sprout:pl:a, and young:m sun",
    85: "^aries in he:g course:g half:a run:perf,",
    86: "and small:m bird:pl melody:a make:pr,",
    87: "which whole:m night open:m eye with sleep:pr,",
    88: "so nature they:a they:g spirit-heart:pl in spur:pr:",
    89: "then people pilgrimage:pl on go:inf desire:pr",
    90: "and palm-pilgrim:pl foreign:m shore:pl:a seek:inf",
    91: "far:m shrine:pl to, many:m land:pl in know:psv:m;",
    92: "and especially every shire:g end from",
    93: "^england of, they ^canterbury to go:pr,",
    94: "holy:m blessed:m martyr:a seek:inf,",
    95: "who they:a help:perf, when they ill be:pa.",
    96: "happen:pa that, that season in @1 day,",
    97: "^southwark in ^tabard at as i lie:pa",
    98: "i:g pilgrimage on go:inf ready",
    99: "^canterbury to very devout:m heart with,",
    100: "night at that inn into come:pp",
    101: "fully @29 @1 company in,",
    102: "diverse:m people of, chance by meet:pa",
    103: "fellowship in, and they all pilgrim:pl be:pa,",
    104: "who ^canterbury toward ride:pa:cond;",
    105: "chamber:pl and stable:pl wide be:pa,",
    106: "and wepl very well comfort:psv:pa.",
    107: "and briefly, when sun rest:inf be:pa,",
    108: "i they of each with so speak:pp,",
    109: "that i immediately they:g fellowship of be:pa,",
    110: "and early rise:inf promise:a make:pa,",
    120: "knight there be:pa, and that worthy:m man,",
    121: "who time from which he first begin:pa",
    122: "out ride:inf, he chivalry:a love:pa,",
    123: "loyalty:a and honour:a, generosity:a and courtesy:a,",
    239: "and after love all:a overcome:pr.",
    285: "friar there be:pa, wanton:m and merry:m,",
    944: "and now father:pl:g home:pl to, ^scythia:g people:g harsh:m",
    945: "battle:pl after, laurel-bearing:m, and more.",
    3386: "as clerk-scholar:pl very subtle and very clever be:pr;",
    3387: "and secretly he she:a cunt by seize:pa,",
    3845: "but he:g mouth with he she:g naked:m arse:a kiss:pa",
    3917: "this ^nicholas immediately fart:a fly:caus:pa,",
    3961: "thus carpenter:g wife fuck:psv:pa,",
    4301: "if i can:pr, that wench:a i fuck:fu.",
    4389: "miller-grain:g daughter:a upright fuck:pa,",
    4440: "he:g wife fuck:psv:perf, and he:g daughter also; ",
    4559: "shop, and she:g livelihood for fuck:pa.",
    6403: "lord, wepl:g lord.",
    10497: "greed evil:pl:g root be:pr: ^timothy to, @6o.",
    17890: "^cecilia:g name:g interpretation, which brother ^james",
    17891: "^genoa of golden:m legend in set:pr.",
    19845: "^jeremiah #6o. path:pl on stand:imp and see:imp and ancient:m way:pl about ask:imp, which",
    19846: "good:m way be:pr; and it in walk:imp, and refreshment:a find:fu soul:pl",
    19847: "you:g for, and more.",
    22326: "here this book:g maker he:g leave:a take:pr.",
    22355: "here ^canterbury:g tale:pl:g book end:psv:pr, ^geoffrey by compile:psv:m",
    22356: "^chaucer, whose soul on ^jesus ^christ mercy:a have:pr:opt. amen.",
    22362: "listen:imp, and attend-hearing:imp and rightly heed:imp,",
    22363: "and you brave:m knight about tale:a hear:fu;",
    22364: "sir ^john ^bounds of he:g true:m name be:pa,",
    23262: "and so wepl all must, no man flee:pr:may:",
    23263: "god wepl:a joy to bring:pr:opt which forever be:fu:excl.",
}
MANUAL.update(VERSIONS)


def checkscript(reg, seq):
    def stem(m):
        x = m[0]
        if x.startswith("^"):
            return reg.name(x[1:], x[1:])
        if x.startswith("~"):
            return derive(reg, x[1:], "n1")
        if x in ("@half", "@quarter"):
            return reg.number(1, "fraction", 2 if x == "@half" else 4)
        if x.startswith(("@", "#")):
            return reg.number(
                int(x[1:].rstrip("otf")),
                {"o": "ordinal", "t": "times", "f": "fold"}.get(x[-1], "cardinal"),
                1,
                "digits" if x[0] == "#" else "words",
            )
        return reg.choose(x)

    return re.sub(r"(?<![:a-z_])(?:[~^][a-z]+|@(?:half|quarter)|[@#]\d+[otf]?|[a-z_][a-z_-]*)", stem, seq)


def pick(t, headline=False):
    w = fold(t["w"])
    x = t["x"].strip(".")
    b = t["b"]
    p = t["t"]
    i = t["i"]
    if headline:
        if x == "possessive" or x.startswith("group-"):
            return x
        if w in HNAME:
            return "^" + HNAME[w]
        if w in HEAD:
            return HEAD[w]
        if w in ("explicit", "incipit", "sequitur", "pars", "prima", "secunda", "tercia", "quarta", "quinta"):
            return x
        if w in ("the", "a", "an"):
            return ""
        if w == "s":
            return "possessive"
        if w == "of":
            return "of"
        if w == "de":
            return "concerning"
        if w == "in":
            return "in"
        if w == "and":
            return "and"
        if w == "cok" and i > 9000:
            return "cock"
        if w == "nonne":
            return "nun"
        if w == "wyf":
            return "wife"
        if w == "lord":
            return "lord"
        return SPECIALS.get(x, x)
    if i >= 22362:
        if w in ("gamelyn", "gamelynes", "gamelyns"):
            return "^gamelyn"
        if w in ("adam", "adames"):
            return "^stewardadam"
        if w in ("ote", "otes"):
            return "^ote"
        if w in ("iohan", "johan"):
            return "^john"
        if w in FIX:
            return FIX[w]
        if w in ("schal", "schul", "schalt", "schulle", "schuln", "schollen"):
            return "shall"
        if w == "solere":
            return "upper-room"
        if w == "conteck":
            return "strife"
        if w in (
            "schereve",
            "schirref",
            "scherreve",
            "schereves",
            "shirreve",
            "schirrefes",
            "scherref",
            "scherreves",
        ):
            return "sheriff"
        if w == "bale":
            return "harm"
        if w == "maries":
            return "^marie"
        if w == "her":
            return "their"
    if w == "º":
        return ""
    if w in ("xx", "xxiii"):
        return w
    if (
        b.startswith("lat")
        or p.startswith("fw")
        or w in ("iurare", "iurabis", "veritate", "iudido", "iustida")
    ):
        if w in ("thimotheum", "thimotheo"):
            return "^timothy"
        if w in LAT:
            return LAT[w]
    if x == "this|be":
        return "this-be"
    if x == "possessive":
        return x
    if w in ("iesus", "iesu", "jesu", "ihesu", "jesus"):
        return "^jesus"
    if w in ("crist", "cristes", "christ"):
        return "^christ"
    if w in ("london", "londoun"):
        return "^london"
    if w in ("caunterbury", "canterbury"):
        return "^canterbury"
    if w in ("chaucer", "chaucers"):
        return "^chaucer"
    if w in ("elye", "elias") and p.startswith("np"):
        return "^elijah"
    if w in ("melibee", "melibeus", "melibe"):
        return "^melibee"
    if w in ("prudence", "prudences") and t["w"][0].isupper() and 7014 < i < 8411:
        return "^prudence"
    if w in ("god", "goddes", "goddis", "godes", "gods", "goddesse") and x != "goddess":
        return "god"
    if (
        x in CALENDAR
        and (b == "n" or p.startswith("np"))
        and not (x in ("january", "may") and 14928 <= i <= 16105 and p.startswith("np"))
    ):
        return "calendar-" + x
    if x in ("january", "may") and p.startswith("np"):
        return "^" + x
    if x == "john" and 3294 <= i < 3969:
        return "^johncarpenter"
    if x == "jove":
        return "^jupiter"
    if x == "zephyr":
        return "^zephyr"
    if p.startswith("np") or "propn" in b:
        if x in (
            "jew",
            "fleming",
            "christendom",
            "christianity",
            "briton",
            "king",
            "queen",
            "amazon",
            "scot",
            "muse",
            "lent",
            "christmas",
            "jewry",
        ):
            return x
        return "^" + x
    if b in ("def_art", "indef_art") or w in ("the", "a", "an") and x in ("a", "the", "an") and p == "dt":
        return ""
    if x == "the" and b == "adv":
        return ""
    if b == "part" and x in ("to", "that"):
        return ""
    if x == "for" and b == "for":
        return ""
    if x == "ne":
        return "nor" if p == "ccx" else "not"
    if x == "nought" and b.startswith("adv"):
        return "not"
    if x == "that" and b == "pron" and p.startswith(("q-", "r-")):
        return "which"
    if x == "we":
        return "wepl"
    if x == "her" and "obj" in b:
        return "she"
    if x == "o" and p == "crd":
        return "one"
    if x == "one" and b == "pron":
        return "one-person"
    if x == "one" and w == "oon" and "another" in LINES[i].lower():
        return "one-person"
    if x == "wise" and p.startswith("n"):
        return "wise-manner"
    if x == "kind" and w in ("kynde", "kinde") and p.startswith("n"):
        return "nature"
    if x == "wit" and p.startswith("v"):
        return "know"
    if x == "like" and p.startswith("v"):
        return "please"
    if x == "lust" and p.startswith("v"):
        return "wish"
    if x == "long" and p.startswith("v"):
        return "yearn"
    if x == "live" and p.startswith("n"):
        return "life"
    if x == "lie" and ("untrue" in t["d"] or "false" in t["d"] or "deceive" in t["d"]):
        return "lie_false"
    if x == "can" and p == "vvb":
        return "know"
    if x == "full" and p.startswith("av"):
        return "very"
    if x == "right" and p.startswith("av"):
        return "very"
    if x == "gentle" and ("noble" in t["d"] or "birth" in t["d"]):
        return "noble"
    if x == "sooth":
        return "truth" if p.startswith("n") else "truly" if p.startswith("av") else "true"
    if x == "despite" and p.startswith("n"):
        return "contempt"
    if x == "quaint" and i == 3387:
        return "cunt"
    if x == "quaint":
        return "clever" if i in (3386, 3716) else "strange"
    if x in ("swive", "swiven"):
        return "fuck"
    if x == "marry":
        return "wed" if p.startswith("v") else "oath-by-mary"
    if x == "sin" and b == "conj":
        return "since"
    if x == "tale" and p.startswith("v"):
        return "tell"
    if x == "village" and "villain" in t["d"]:
        return "villain"
    if x == "love" and p.startswith("n"):
        return "love"
    if x == "gin" and not p.startswith("v"):
        return "device"
    if x == "hap" and not p.startswith("v"):
        return "chance"
    if x == "doom":
        return "judgment"
    if x == "thrift":
        return "prosperity"
    if x == "nice" and p.startswith("j"):
        return "foolish"
    if x == "aught":
        return "anything"
    if x == "thee":
        return "prosper" if p.startswith("v") else "thou"
    if x == "worship" and "honor" in t["d"]:
        return "honour"
    if x == "meaning":
        return x
    if x == "leave" and w in ("leve", "leue") and p.startswith("v") and "believe" in t["d"]:
        return "believe"
    if x in ("al", "all") and b == "conj":
        return "although"
    if x == "soot" and not p.startswith("n"):
        return "sweet"
    if x == "lest" and p.startswith("n"):
        return "desire"
    if x == "meat":
        return "food"
    if x == "leech" and p.startswith("n"):
        return "physician"
    if x == "clerk" and "scholar" not in t["d"] and "parish" in LINES[i].lower():
        return "parish-clerk"
    if x == "hallow" and p.startswith("n"):
        return "saint"
    if x == "quoth":
        return "say"
    if x in ("both", "no", "none", "one", "never"):
        return x
    return SPECIALS.get(x, SENSE.get(x, x))


def pclass(t):
    p = t["t"]
    b = t["b"]
    if p.startswith("v") or b.startswith("v%"):
        return "verb"
    if p.startswith("j") or b.startswith("adj"):
        return "modifier"
    if p.startswith(("av", "a-")) or b.startswith("adv"):
        return "adverb"
    if b == "prep":
        return "adposition"
    if b.startswith("pron"):
        return "pronoun"
    if b == "conj":
        return "conjunction"
    return "noun"


def quantities(ts, reg):
    marked = {}
    for a, t in enumerate(ts):
        if a in marked:
            continue
        x = t["sense"]
        w = fold(t["w"])

        def put(k):
            marked[a] = k

        if x == "once-count":
            put(reg.number(1, "times"))
        elif not x and w == "fourthe":
            continue
        elif w in ("xx", "xxiii") and t["i"] > 19843:
            put(reg.number(20 if w == "xx" else 23, "ordinal"))
        elif w.isdigit():
            put(reg.number(int(w), mode="digits"))
        elif w in ("twies", "twyes", "tweye-sithes", "thryes", "thries") or x in ("twice", "thrice"):
            put(reg.number(2 if w.startswith("tw") else 3, "times"))
        elif x == "half" or w in ("half", "halfe", "halvendel"):
            put(reg.number(1, "fraction", 2))
        elif w in ORD or x in ORD or t["t"] == "ord" and x in CARD:
            put(reg.number(ORD.get(w) or ORD.get(x) or CARD[x], "ordinal"))
        elif w == "centesimus":
            put(reg.number(100, "fold"))
        elif x in CARD:
            n = CARD[x]
            j = a + 1
            if (
                n < 10
                and j + 1 < len(ts)
                and ts[j]["sense"] == "and"
                and 20 <= CARD.get(ts[j + 1]["sense"], -1) < 100
            ):
                n += CARD[ts[j + 1]["sense"]]
                j += 2
            while (
                j < len(ts)
                and not re.search("[,.!?;:]", ts[j - 1]["post"])
                and ts[j]["sense"] in ("hundred", "thousand", "score")
            ):
                n *= dict(hundred=100, thousand=1000, score=20)[ts[j]["sense"]]
                j += 1
            typ = "cardinal"
            if j < len(ts) and not re.search("[,.!?;:]", ts[j - 1]["post"]):
                if (
                    fold(ts[j]["w"]) in ("tymes", "tyme", "sythe", "sithes", "sythes", "sithen")
                    and ts[j]["sense"] not in ("since", "then")
                    and n >= 2
                ):
                    typ = "times"
                    j += 1
                elif fold(ts[j]["w"]) == "fold":
                    typ = "fold"
                    j += 1
            put(reg.number(n, typ))
            for m in range(a + 1, j):
                marked[m] = ""
    return marked


def prepare(ts):
    for j, t in enumerate(ts):
        i = t["i"]
        w = fold(t["w"])
        head = kind(i) in ("heading", "contents")
        x = contextual(t, pick(t, head), ts, j)
        t["sense"] = x
        if head:
            if w in ("ended", "compiled"):
                t["b"] = "v%ppl"
                t["t"] = "vvn"
            elif w.endswith("eth") or w in ("folwen", "explicit", "incipit", "sequitur", "bihold", "biholde"):
                t["b"] = "v%imp" if w.startswith("bihold") else "v%pr_3"
                t["t"] = "vvz"
            elif w in (
                "tales",
                "wordes",
                "words",
                "works",
                "virorum",
                "casibus",
                "peccatis",
                "dependenciis",
                "circumstanciis",
                "speciebus",
            ):
                t["b"] = "n%pl"
                t["t"] = "n2"
            elif (
                w
                in (
                    "knightes",
                    "milleres",
                    "reves",
                    "cokes",
                    "shipmannes",
                    "prioresses",
                    "monkes",
                    "preestes",
                    "prestes",
                    "phisiciens",
                    "pardoners",
                    "wyves",
                    "freres",
                    "somnours",
                    "somonours",
                    "clerkes",
                    "marchantes",
                    "squieres",
                    "frankeleyns",
                    "chanouns",
                    "chanons",
                    "yemannes",
                    "maunciples",
                    "persones",
                    "chaucers",
                    "mannes",
                    "clerkes",
                )
                or j + 1 < len(ts)
                and ts[j + 1]["x"] == "possessive"
            ):
                t["b"] = "n%gen"
                t["t"] = "ng1"
            elif w in ("of", "to", "in", "de", "for", "ad", "contra", "by", "bitween", "betwene"):
                t["b"] = "prep"
                t["t"] = "p-acp"
        if i >= 22362:
            if w in ("gamelynes", "gamelyns", "schirrefes", "adames", "maries"):
                t["b"] = "n%gen"
                t["t"] = "ng1"
            if w in ("herkeneth", "litheth", "lesteneth", "lytheth"):
                t["b"] = "v%imp"
                t["t"] = "vv2-imp"
            if w in (
                "fand",
                "bispak",
                "askeden",
                "halp",
                "sat",
                "saten",
                "honged",
                "overtok",
                "overtook",
                "saugh",
                "foryaf",
                "smot",
                "foryat",
                "pleyden",
                "drewen",
                "metten",
                "talkeden",
                "seyde",
            ):
                t["b"] = "v%pt_3"
                t["t"] = "vvd"
            if w in ("heere", "hangen", "handlen", "handelen", "proven", "preven", "worche") and (
                w != "heere" or j and ts[j - 1]["sense"] == "shall"
            ):
                t["b"] = "v%inf"
                t["t"] = "vvi"
            if w in (
                "abbotes",
                "servants",
                "feteres",
                "priours",
                "sisours",
                "wardeynes",
                "coursers",
                "reedes",
                "knightes",
                "messes",
                "outlawes",
            ):
                t["b"] = "n%pl"
                t["t"] = "n2"
        if x == "possessive":
            t["sense"] = ""
        if x == "^christ" or x == "^jesus":
            t["t"] = "np1"
        if (
            x == "his"
            and head
            and j > 0
            and ts[j - 1]["sense"] in ("cook", "miller-grain", "reeve", "law", "shipman", "wife", "knight")
        ):
            ts[j - 1]["b"] = "n%gen"
            ts[j - 1]["t"] = "ng1"
            t["sense"] = ""
        if (
            x == "that"
            and j
            and ts[j - 1]["sense"]
            in ("which", "who", "when", "though", "while", "since", "although", "before", "after", "until")
        ):
            t["sense"] = ""
        if i >= 22362 and t["how"] != "aligned":
            if w in ("heere", "hearen") and j and ts[j - 1]["sense"] == "shall":
                t["t"] = "vvi"
                t["b"] = "v%inf"
            elif w in (
                "ybroken",
                "ymad",
                "yproved",
                "ylore",
                "ywrought",
                "ycrouned",
                "yschet",
                "ypilt",
                "yprisoned",
                "ywroken",
                "ysteke",
                "ynome",
                "ybought",
                "yyeve",
            ):
                t["t"] = "vvn"
                t["b"] = "v%ppl"
            elif (
                w
                in (
                    "cared",
                    "handled",
                    "dwellede",
                    "bilived",
                    "liveden",
                    "livede",
                    "lokede",
                    "hyeden",
                    "doutiden",
                    "drewen",
                    "fellen",
                    "flowe",
                    "sprang",
                    "wedded",
                    "pleyden",
                    "answere(d)",
                    "answerede",
                    "overthrew",
                    "abood",
                    "hated",
                    "fetered",
                    "fand",
                    "hyde",
                    "wente",
                )
                or w.endswith("ed")
                and t["rel"] in ("root", "conj", "advcl", "parataxis")
            ):
                t["t"] = "vvd"
                t["b"] = "v%pt_3"
            elif w in ("schal", "wil", "schul", "wilt", "schulle", "schalt", "shalt", "schuln", "wiln"):
                t["t"] = "vmb"
                t["b"] = "v%pr_3"
            elif w in ("schulde", "scholde", "schulden", "cowde", "cowthe", "couthe"):
                t["t"] = "vmd"
                t["b"] = "v%pt_3"
            elif (
                w
                in (
                    "stond",
                    "holde",
                    "greet",
                    "goth",
                    "listneth",
                    "herkeneth",
                    "have",
                    "lay",
                    "save",
                    "greteth",
                    "tel",
                    "take",
                    "look",
                    "telle",
                    "go",
                )
                and t["rel"] == "root"
                and j == 0
                and t["w"][0].isupper()
            ):
                t["t"] = "vv2-imp"
                t["b"] = "v%imp"
        if (
            x == "not"
            and w == "ne"
            and any(fold(y["w"]) in ("nat", "noght", "nought", "not") for y in ts[j + 1 : j + 5])
            and not any(re.search("[,;:.?!]", y["post"]) for y in ts[j : j + 3])
        ):
            t["sense"] = ""


def render(ts, reg):
    prepare(ts)
    num = quantities(ts, reg)
    words = []
    meta = []
    skip = set()
    extras = {}
    features = defaultdict(list)
    for j, t in enumerate(ts):
        x = t["sense"]
        tag = t["t"]
        b = t["b"]
        src = fold(t["w"])
        cat = pclass(t)
        if j in num:
            key = num[j]
            cat = "number"
        elif not x:
            key = ""
        elif x.startswith("^"):
            key = reg.name(x[1:], t["w"])
            cat = "name"
        elif x.startswith("~"):
            key = derive(reg, x[1:], tag)
        elif x.startswith("calendar-"):
            key = CALENDAR[x[9:]]
            cat = "calendar"
        elif x.startswith("group-"):
            key = reg.number(ord(x[-1]) - 96, "ordinal")
            cat = "number"
        elif x == "this-be":
            key = "this be:pr"
        elif x == "and-more":
            key = "and more"
        elif x in ("in-that", "of-that", "with-that"):
            key = "that " + x.split("-")[0]
        elif x == "one-person":
            key = "one"
        elif x in ("my", "his", "her", "their", "thy", "our", "your", "its"):
            key = (
                dict(my="i", his="he", her="she", their="they", thy="thou", our="wepl", your="you", its="it")[
                    x
                ]
                + ":g"
            )
            cat = "poss"
        else:
            key = reg.choose(x, cat)
        words.append(key)
        meta.append(cat)
        if tag.startswith("v") and "neg" in b:
            features[j].append("neg")
        if tag.startswith("v") and "pron" in b:
            extras[j] = "thou"
    # Associate auxiliaries with a local infinitive or participle, including inverted questions.
    aux = defaultdict(list)
    for j, t in enumerate(ts):
        x = t["sense"]
        b = t["b"]
        p = t["t"]
        if meta[j] != "verb" or x not in (
            "will",
            "shall",
            "should",
            "can",
            "may",
            "must",
            "ought",
            "have",
            "be",
            "do",
        ):
            continue
        for q in range(j + 1, min(j + 7, len(ts))):
            if re.search(r"[.,;:!?]", ts[q - 1]["post"]) or ts[q]["sense"] in (
                "and",
                "or",
                "but",
                "that",
                "which",
                "if",
                "when",
                "as",
                "because",
            ):
                break
            if meta[q] != "verb":
                continue
            k = ts[q]["b"]
            if (
                x == "have"
                and "ppl" in k
                or x == "be"
                and ("ppl" in k or "prp" in k)
                or x not in ("have", "be")
                and ("inf" in k or ts[q]["t"] == "vvi")
            ):
                aux[q].extend(aux.pop(j, []) + [j])
                skip.add(j)
            break
    # A participle may precede its auxiliary in the verse and the two prose tales.
    for j, t in enumerate(ts):
        if j in skip or aux[j] or meta[j] != "verb" or "ppl" not in t["b"]:
            continue
        for z in range(j + 1, min(j + 4, len(ts))):
            if re.search("[,;:.!?]", ts[z - 1]["post"]) or ts[z]["sense"] in (
                "and",
                "or",
                "which",
                "who",
                "that",
                "but",
                "as",
            ):
                break
            if meta[z] != "verb":
                continue
            if (
                z not in skip
                and not aux[z]
                and ts[z]["sense"] in ("be", "have")
                and ("pr_" in ts[z]["b"] or "pt_" in ts[z]["b"])
            ):
                aux[j].append(z)
                skip.add(z)
            break
    for j, t in enumerate(ts):
        if not words[j] or j in skip:
            continue
        key = words[j]
        x = t["sense"]
        p = t["t"]
        b = t["b"]
        cat = meta[j]
        fs = features[j]
        if cat == "verb":
            a = aux[j]
            bundle = [ts[z]["sense"] for z in a]
            for z in a:
                if z in extras:
                    extras[j] = extras.pop(z)
                if "neg" in features[z]:
                    fs.append("neg")
            anchor = ts[a[0]] if a else t
            past = "pt_" in anchor["b"] or anchor["t"] in ("vvd", "vhd", "vmd", "vbds", "vbdr", "vdd")
            prior = "ppl" in b
            motion = x in (
                "go",
                "come",
                "fall",
                "rise",
                "depart",
                "arrive",
                "return",
                "pass",
                "run",
                "flee",
                "die",
                "begin",
                "leave",
                "enter",
                "become",
                "escape",
                "grow",
            )
            if prior and (
                "be" in bundle and not motion or not a and ("abs" in b or t["rel"] in ("acl", "amod"))
            ):
                fs.append("psv")
            modal = next(
                (z for z in bundle if z in ("will", "shall", "should", "may", "can", "must", "ought")), None
            )
            if modal in ("should", "may", "can", "must", "ought") or modal == "shall" and past:
                fs.append({"ought": "should", "shall": "should"}.get(modal, modal))
            if "imp" in anchor["b"]:
                fs.append("imp")
            elif "inf" in anchor["b"]:
                if "have" in bundle:
                    fs.append("perf")
                fs.append("inf")
            elif not a and "prp" in b:
                fs.append("cv")
            elif prior and not a:
                if x in ("come", "go", "depart", "fall", "arrive"):
                    fs.append("perf")
                elif "psv" in fs:
                    fs.append("m")
                else:
                    fs.append("perf")
            elif "have" in bundle or prior and motion:
                fs.append("pp" if past else "fp" if modal in ("shall", "will") else "perf")
            elif "prp" in b and "be" in bundle:
                fs.append("pprog" if past else "prog")
            elif modal in ("will", "shall") and not past:
                fs.append("fu")
            elif modal == "will" and past:
                fs.extend(["pr", "cond"])
            else:
                fs.append("pa" if past else "pr")
        elif cat in ("name", "noun", "calendar"):
            if b in ("n%pl", "ger%pl", "n%pl_gen") or p in ("n2", "ng2", "np2"):
                fs.append("pl")
            if "gen" in b:
                fs.append("g")
            elif (
                t["rel"] in ("obj", "iobj")
                and p.startswith(("n", "np"))
                and t["head"] != -1
                and kind(t["i"]) in ("prose", "verse")
            ):
                fs.append("d" if t["rel"] == "iobj" else "a")
            if b.startswith("ger"):
                fs.insert(0, "ev")
        elif cat == "pronoun" or p.startswith("pn"):
            if "gen" in b:
                fs.append("g")
            elif "obj" in b:
                fs.append("d" if t["rel"] == "iobj" else "a")
        elif cat == "modifier":
            if "ppl" in b:
                fs.append("psv")
            if (
                t["rel"] == "amod"
                or j + 1 < len(ts)
                and meta[j + 1] in ("noun", "name", "modifier")
                and not t["post"].strip()
            ):
                fs.append("m")
        elif (
            cat == "adverb"
            and b.startswith("adv")
            and x
            not in ("more", "most", "very", "all", "well", "also", "much", "never", "only", "early", "namely")
        ):
            if (
                reg.d.get(key, {}).get("pos") in ("modifier", "adj", "adjective")
                or fold(t["w"]).endswith("ly")
                and not x.endswith("ly")
            ):
                fs.append("adv")
        if key and not key.endswith(":g") and key != "this be:pr":
            words[j] = key + "".join(":" + f for f in dict.fromkeys(fs))
        if x not in (
            "more",
            "less",
            "better",
            "best",
            "worse",
            "worst",
            "most",
            "least",
            "rather",
            "first",
            "last",
            "near",
            "further",
            "farther",
        ) and cat in ("modifier", "adverb"):
            if "comp" in b:
                words[j] = "more " + words[j]
            if "%sup" in b:
                words[j] = "most " + words[j]
    for j in skip:
        words[j] = ""
    # Local order preserves the speaker, marked complements, and verse boundary.
    order = {}
    byid = {t["index"]: i for i, t in enumerate(ts)}

    def clear(a, b):
        return all(not re.search("[,.!?;:]", ts[z]["post"]) for z in range(a, b))

    for j, t in enumerate(ts):
        if not words[j]:
            continue
        h = byid.get(t["head"], -1)
        if meta[j] == "adposition" and (j + 1 < len(ts)):
            if (
                h <= j
                or h - j > 7
                or meta[h] not in ("noun", "name", "pronoun", "number", "calendar")
                or not clear(j, h)
                or any(
                    meta[z] in ("name", "noun", "adposition")
                    and words[z]
                    and "gen" not in ts[z]["b"]
                    and ts[z]["t"].startswith(("n", "p-"))
                    for z in range(j + 1, h)
                )
            ):
                h = next(
                    (
                        k
                        for k in range(j + 1, min(j + 6, len(ts)))
                        if words[k] and meta[k] not in ("poss", "modifier", "adverb")
                    ),
                    -1,
                )
            if (
                j < h
                and clear(j, h)
                and meta[h] in ("noun", "name", "pronoun", "number", "calendar")
                and all(
                    meta[z] != "verb" and ts[z]["sense"] not in ("and", "that", "or", "but")
                    for z in range(j + 1, h)
                )
            ):
                order[j] = (h, 1)
                if words[h].endswith((":a", ":d")):
                    words[h] = words[h][:-2]
        if meta[j] == "verb" and t["sense"] != "say":
            if (
                t["rel"] == "cop"
                and j < h
                and clear(j, h)
                and h - j <= 5
                and meta[h] not in ("verb", "adposition")
            ):
                order[j] = (h, 3)
            for z in range(j + 1, min(j + 8, len(ts))):
                if (
                    not clear(j, z)
                    or ts[z]["sense"] in ("and", "that", "which", "but", "or", "when", "how", "because", "if")
                    or meta[z] == "verb"
                    and words[z]
                ):
                    break
                if (
                    ts[z]["head"] == t["index"]
                    and ts[z]["rel"] in ("obj", "iobj", "obl", "advmod", "compound:prt", "nsubj")
                    and words[z]
                ):
                    order[j] = (z, 3)
    for j, q in extras.items():
        words[j] = q + " " + words[j]
    # Carry the punctuation at the edge of its clause, even if the last word moves.
    seq = []
    start = 0
    for j, t in enumerate(ts):
        punct = re.findall("[.,?!;:—]", t["post"])
        if punct or j == len(ts) - 1:
            section = [
                words[k] for k in sorted(range(start, j + 1), key=lambda z: order.get(z, (z, 0))) if words[k]
            ]
            seq += section
            if punct and seq:
                p = punct[0]
                if p == "!":
                    seq[-1] += ":excl."
                elif p == "—":
                    seq[-1] += " —"
                else:
                    seq[-1] += p
            start = j + 1
    if not seq:
        raise ValueError(("empty", ts[0]["i"], [t["w"] for t in ts]))
    return " ".join(seq), words


def register_spellings():
    # A whole-verse composition uses normalized referents. Retain local
    # spellings of the two invocations in the witness register as well.
    from tools.translation_policy import check_name

    f = WORK / "name-register.json"
    names = read(f)
    for name, spelling in [("galicia", "Galys"), ("galicia", "Gales"), ("richard", "Richer")]:
        e = names[name]
        assert any(spelling in LINES[i] and "^" + name in s for i, s in MANUAL.items())
        check_name(e["entry"], [name, spelling])
        e["aliases"] = sorted(set(e["aliases"]) | {spelling})
    save(f, names)


def build():
    reg = Lex()
    rows = pickle.load(open(CACHE / "parsed.pkl", "rb"))
    units = []
    initial = True
    notes = []
    counts = Counter()
    raw = SOURCE.read_text("utf8")
    byline = defaultdict(list)
    numid = Counter()
    for i, last, start, end, ts in prose_chunks(rows):
        src = display(raw[start:end].replace("\n", " "))
        ident = "CT%05d" % i
        if numid[i]:
            ident += "." + str(numid[i] + 1)
        numid[i] += 1
        ty = kind(i)
        heading = ty in ("heading", "contents")
        if heading or not units or units[-1]["kind"] in ("heading", "contents"):
            initial = True
        if i in MANUAL:
            analysis = checkscript(reg, MANUAL[i])
            words = []
        else:
            analysis, words = render(ts, reg)
        if not analysis.strip():
            raise ValueError(i)
        try:
            data = reg.lang.compile(analysis, initial=initial)
        except Exception as e:
            raise ValueError((i, src, analysis)) from e
        if not data["text"].strip():
            raise ValueError((i, src, analysis))
        u = dict(
            id=ident,
            chapter=(
                "Contents"
                if group(i) == 0
                else "Gamelyn"
                if group(i) == 10
                else "Group " + chr(64 + group(i))
            ),
            kind=ty,
            reference=str(i) if i == last else str(i) + "–" + str(last),
            sourceLine=i,
            lastLine=last,
            offsets=[start, end],
            source=src,
            analysis=analysis,
            initial=initial,
            transliteration=reg.lang.reading(data["text"]),
            **data,
        )
        units.append(u)
        counts.update(data["keys"])
        for j, t in enumerate(ts):
            byline[t["i"]].append(
                (
                    t["w"],
                    t["x"],
                    t["t"],
                    t["b"],
                    t["how"],
                    t.get("sense"),
                    words[j] if words else None,
                    t["r"],
                )
            )
        initial = heading or bool(re.search(r"[.!?][’”_)]*$", src)) or bool(re.search("[:;] *[‘“]$", src))
    notes = list(byline.items())
    lex = reg.used(counts)
    save(CACHE / "debug.json.gz", dict(units=units, notes=notes, lex=lex))
    print(
        "units",
        len(units),
        "keys",
        len(lex),
        "new",
        len(reg.extra),
        "names",
        len(reg.names),
        "numbers",
        len(reg.nums),
        flush=True,
    )
    names = validate_edition(units, lex)
    save(WORK / "ledger.json.gz", dict(sourceSha256=HASH, units=units))
    save(WORK / "used-vocabulary.json.gz", lex)
    save(
        WORK / "dictionary-additions.json", dict(entries={k: e for k, e in reg.extra.items() if k in counts})
    )
    save(
        WORK / "name-register.json",
        {
            x: dict(key=k, entry=lex[k], aliases=sorted(reg.usednames[x]))
            for x, k in reg.names.items()
            if k in lex
        },
    )
    save(WORK / "number-register.json", reg.nums)
    register_spellings()
    save(WORK / "token-review.json.gz", notes)
    print("proper name uses", sum(names.values()))


if __name__ == "__main__":
    build()
