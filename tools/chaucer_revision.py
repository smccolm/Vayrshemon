"""Readings selected during the comparison with the first saved Chaucer draft."""

from tools.chaucer_lexicon import *
from tools.chaucer_gamelyn import READINGS

# Manual target-order clauses retain the printed verse boundary. For prose,
# each range belongs to one paragraph and the range ends before the next line.
VERSIONS = {
    18: "group @2o. law:g man:g tale-start to introduction",
    19: "law:g man:g tale-start",
    20: "law:g man:g tale",
    31: "^nebuchadnezzar; ^balthasar; ^zenobia; ^spain:g king ^peter concerning;",
    32: "^cyprus:g king ^peter concerning; ^lombardy of ^barnabo concerning;",
    33: "^pisa:g earl ^ugolino concerning; ^nero; ^holofernes concerning;",
    34: "king ^antiochus concerning; ^alexander concerning; ^julius ^caesar concerning; ^croesus",
    44: "group @4o. ^bath of wife:g tale-start",
    45: "^bath of wife:g tale",
    87: "which whole:m night open:m eye with sleep:pr,",
    111: "wepl:g way:a take:inf, as i you:d describe:pr.",
    112: "but nevertheless, while i time and space:a have:pr,",
    113: "before i this tale in farther go:pr,",
    114: "i:d it reason with agree:pr seem:pr,",
    115: "you:d whole:m condition:a tell:inf",
    116: "they of each of, as it i:d seem:pa,",
    117: "and who they be:pa, and what rank of;",
    118: "and also what clothing in they be:pa:",
    119: "and then i @1o knight with begin:fu.",
    124: "very worthy he he:g lord:g war in be:pa,",
    125: "and moreover he ride:pp, no man farther,",
    126: "as well christian-land in as heathen-land in,",
    127: "and always he:g worth for honour:psv:pa.",
    128: "^alexandria at he be:pa, when it take:psv:pa;",
    129: "very often he table at first-place:a take:pp",
    130: "every nation above ^prussia in.",
    131: "^lithuania in he campaign:pp and ^russia in,",
    132: "no christian:m man he:g rank of so often.",
    133: "^granada in siege at also he be:pp",
    134: "^algericas of, and ^benmarin in ride:pp.",
    135: "^ayas at he be:pa, and ^antalya at,",
    136: "when they take:psv:pa; and great:m sea in",
    137: "many noble:m landing at he be:pp.",
    138: "@15 deadly:m battle:pl at he be:pp,",
    139: "and wepl:g faith for ^tramissene at fight:pp",
    140: "tournament-field in @3t, and always he:g foe:a kill:pp.",
    141: "this same worthy:m knight also be:pp",
    142: "once ^balat of lord with,",
    143: "another:m heathen against ^turkey in:",
    144: "and always he highest:m renown:a have:pa.",
    145: "and though he worthy be:pa, he wise be:pa,",
    146: "and he:g bearing in as meek as maiden be:pr.",
    147: "he never yet discourtesy:a say:pa",
    148: "he:g whole:m life in, any person to.",
    149: "he true:m perfect:m noble:m knight be:pa.",
    150: "but you:d he:g clothing about tell:inf,",
    151: "he:g horse:pl good be:pa, but he splendid not be:pa.",
    152: "fustian of doublet:a he wear:pa",
    153: "entirely he:g mail-shirt by stain:psv:m;",
    154: "for he recently he:g journey from come:pp,",
    155: "and he:g pilgrimage:a do:inf go:pa.",
    156: "he with there he:g son be:pa, young:m squire-man,",
    157: "lover, and vigorous:m bachelor,",
    158: "curly:m lock:pl with, as though press in lay:psv:pa.",
    159: "@20 year:pl of age he be:pa, i guess:pr.",
    160: "he:g stature in he middle:m height of be:pa,",
    161: "and wonderfully agile, and strength in great.",
    162: "and he once mounted-raid on be:pp,",
    163: "^flanders in, ^artois in, and ^picardy,",
    164: "and self:a well bear:pp, so little:m time for,",
    165: "he:g lady:g favour in stand:inf hope in.",
    209: "courtesy in she:g pleasure very much set:psv:pa.",
    226: "or if man:pl it:a rod with sharply strike:pa:",
    286: "licensed-beggar, very dignified:m man.",
    330: "and fixed:m rent:a permission for pay:pa;",
    331: "he:g brother:pl of none he:g district in there come:pa;",
    730: "@12 month:pl, and he:a fully excuse:inf:",
    939: "here this book:g tale-start end:pr; and here @1o begin:pr",
    940: "tale, which knight:g tale be:pr.",
    1017: "wepl whole:m @14 day:pl wait:perf;",
    3045: "and they:g garment:pl about, which they wear:pr,",
    3386: "as clerk-scholar:pl very subtle and very cunning be:pr;",
    3387: "and secretly he she:a cunt by seize:pa,",
    4094: "except child @half year of age be:pa;",
    4410: "you:g hand:pl into:excl. lord, thou to i call:pr:excl.",
    4565: "law:g man:g tale-start to introduction.",
    4571: "@quarter part, and @half hour, and more;",
    4580: "degree:pl @45 up high climb:pp;",
    4585: "this day:g @quarter part go:perf;",
    5474: "@3 day:pl and @quarter tide of;",
    7015: "young:m man ^melibee name:psv:m, powerful and rich, he:g wife ^prudence name:psv:m by, daughter ^sophie name:psv:m beget:pa.",
    8524: "here monk:g tale begin:pr, famous:m man:pl:g fall:pl concerning.",
    8972: "^spain:g king ^peter concerning.",
    8992: "^cyprus:g king ^peter concerning.",
    9003: "^lombardy of ^barnabo concerning.",
    9014: "^pisa:g earl ^ugolino concerning.",
    9180: "^holofernes concerning.",
    9209: "illustrious:m king ^antiochus concerning.",
    9274: "^alexander concerning.",
    9321: "^julius ^caesar concerning.",
    9846: "woman man:g confusion be:pr;",
    9872: "march_calendar since begin:pa, @32 day:pl,",
    9881: "@41 degree:pl, and more, truly.",
    10196: "@1000f more virtuous she be:pa.",
    11149: "^bath of wife:g tale-start.",
    11484: "you evening at cunt:a enough have:fu.",
    11596: "it because you i:g cunt:a alone have:inf wish:pa be:pr?",
    12015: "^bath of wife:g tale.",
    12048: "he maiden:a he before walk:cv see:pa,",
    12049: "which maiden from immediately, she:g will against,",
    12050: "she:g virginity:a sheer:m force by he take:pa;",
    12051: "which outrage for such:m outcry there be:pa",
    12052: "and such:m pursuit king ^arthur to,",
    12071: "@12 month:pl and @1 day, seek:inf and learn:inf",
    12939: "god:g @half penny or mass-penny,",
    12973: "i you:a this @14 day:pl or more not see:pa.",
    13153: "ah:excl. that convent:d @half quarter oat:pl of give:imp:excl.",
    15925: "@1000000 story:pl:a i tell:can:pr",
    16063: "he thou:a fuck:pa, i it:a i:g eye:pl with see:pa,",
    17824: "^marie to invocation.",
    18409: "but half-dead, she:g neck there cut:psv:m,",
    18451: "double:m bag he:g crupper on lie:pa,",
    19648: "for thou:g bed on i he:a thou:g wife:a fuck:inf see:pa.",
    20354: "penance:g @1o part end:pr; and same:g @2o part follow:pr.",
    20540: "penance:g @2o part end:pr.",
    20542: "@7 deadly:m sin:pl concerning follow:pr and they:g consequence:pl",
    20543: "circumstance:pl and kind:pl.",
    22175: "penance:g @2o part end:pr; and same:g @3o part follow:pr,",
    22176: "satisfaction concerning.",
    22365: "he upbringing of enough know:pa and game of much.",
    22366: "@3 son:pl:a knight have:pa, which he he:g body with beget:pa;",
    22367: "oldest very wicked:m man be:pa and soon he begin:pa.",
    22368: "he:g brother:pl they:g father:a well love:pa and he of afraid be:pa,",
    22369: "oldest he:g father:g curse:a deserve:pa and last at it:a have:pa.",
    22370: "good:m knight he:g father so long live:pa,",
    22371: "that death he to come:pp and he:a very harshly treat:pa.",
    22963: "here sheriff come:pr and wepl:g head:pl:a have:inf intend:pr.",
    23080: "god you:a all save:pr:opt, lord:pl who now here be:pr:excl.",
    23259: "and then ^gamelyn both good:m and fair:m wife:a wed:pa;",
    23260: "they together live:pa while ^christ will:pa,",
    23261: "and then ^gamelyn earth under bury:psv:pa.",
    23262: "and so wepl all shall, no man escape:can:pr:",
    23263: "god wepl:a joy to bring:pr:opt which forever be:fu:excl.",
}
VERSIONS.update(
    {
        85: "^aries in he:g course:g @half:a run:perf,",
        121: "who time from which he @1o begin:pa",
        420: "he:g bread, he:g ale, always same be:pa;",
        758: "but thinly it lie:pa, lock:pl by @1 and @1;",
        1862: "woman:pl of, for they continually weep:pr;",
        1872: "but pride and humility:a equally weigh:pr.",
        3592: "house:g @4 side:pl on around,",
        3998: "wepl:g will folly:a continually desire:pr.",
        5962: "who that place to continually draw:pprog.",
        6554: "now thou sing:may:pr, continually follow:cv",
        10871: "listen:imp, fellow:pl, wepl @3 all agree:pr;",
        11202: "wed:inf, god:g name in, where it i:a please:pr.",
        11361: "wise:m woman she:a continually set:fu",
        11786: "god by, he i:a @1t ear on strike:pa,",
        12646: "various:m shape:pl in, and always same in not?",
        13158: "look, each thing which self in unite:psv:pr",
        13159: "more strong be:pr than when it scatter:psv:pr.",
        14181: "but always equally steadfast and kind.",
        14269: "and she continually so patient be:pa,",
        15771: "that he continually jealous not be:pa;",
        16558: "and continually she always cry:pa and shriek:pa,",
        22491: "all they aside draw:pa when he play:inf begin:pa.",
        22492: "what:excl. how now? ^gamelyn say:pa, you badly prosper:pr:opt:excl.",
        22517: "and wepl peace at be:fu thou this i:d grant:must:pr:",
        22527: "and go:pa and he:g brother:a kiss:pa and, when they peace at be:pa,",
        22595: "thou @1t i:g hand in come:imp thou never prosper:fu.",
        22605: "all trick:pl of which he know:pa he he:d only @1 show:pa,",
        22607: "and also he:g @1 arm which great:m crack:a give:pa.",
        22611: "he who @1t thou:g hand in come:pr he never prosper:fu:excl.",
        22666: "and he:a that @1 arm by take:pa and he:a water_well into throw:pa,",
        22724: "then false:m knight say:pa, he badly prosper:pr:opt:excl.",
        22740: "brother, ^gamelyn say:pa, so i prosper:pr:opt:excl.",
        22774: "^stewardadam, ^gamelyn say:pa, so i prosper:pr:opt,",
        22809: "if i i:g side on fail:pr i badly prosper:pr:opt:excl.",
        22899: "and he:a fetter:pl in set:pa where he before sit:pa.",
        22938: "porter, ^gamelyn say:pa, so i well prosper:pr:opt:excl.",
        23081: "but broken-back:m sheriff thou badly prosper:pr:opt:excl.",
        23194: "young:m man:pl, ^gamelyn say:pa, so i well prosper:pr:opt:excl.",
        203: "for ^paris of ~french she to unknown be:pa.",
        233: "for, surely, she short not be:pa.",
        743: "young:m child:pl diocese of,",
        773: "for he he:g bag in pillow-case:a have:pa,",
        1683: "but prison from grace by escape:perf,",
        1968: "and especially ~theban:pl often.",
        2699: "spear:pl rest into very firmly go:pr;",
        3219: "this rightly go:pr; bag unbuckle:psv:pr;",
        5764: "scarcely she she:g foot:pl upon stand:may:pa.",
        12130: "that necessarily some word she from escape:must:pa;",
        13758: "very often this marquis he:g eye:a set:pa",
        14755: "and she:g swoon in so firmly she hold:pr",
        18926: "and this canon he:a often thank:pa,",
        19789: "unbuckle:imp, and wepl:d what thou:g bag in be:pr show:imp;",
        22437: "and then he it for he:g fair:m skin with pay:pa.",
        22448: "he:g house:pl unroof:psv:pa and very badly maintain:psv:pa;",
        22512: "down then he:g brother come:pa, who deceitful and cruel be:pa,",
        22617: "he wicked:m master be:pr and he:g play very fierce be:pr;",
    }
)
VERSIONS.update({22361 + n: reading for n, reading in READINGS.items()})
# The comparative tags often identify the stem even when the prefix reverses
# the sense. Resolve the whole attested form before choosing its native root.
PREFIX_READINGS = mapping("""
unknown=unknowe,unknowen,unwist false=untrewe unset=unset unborn=unborn
loose=untressed ignorant=unkonning unfamiliar=uncouth,uncouthe unhorse=unhorsed
unsubdued=unyolden unbuckle=unbokeled,unbokel,unbokele scarcely=unnethe,unnethes
untold=untold feeble=unwelde,unweldy ingratitude=unthank,unkindenesse
timid=unhardy unfortunate=unsely,unhappy unkind=unkinde,unkindely
reveal=unwrappeth unexpected=unwar treachery=untrouthe spotless=unwemmed
excessive=unmesurable unburnt=unbrent unstable=unstable,instable
uncertain=uncertein,uncerteyn idle=unoccupied unbind=unbounde,unbounden,unbynden,unbindeth,unbinde
unworthy=unworthy,undigne ignorance=unconninge unclean=unclene uncouple=uncouple
dissimilar=unlyk indiscreet=undiscreet voluntary=unconstreyned sickness=unhele
unwittingly=unwitingly injustice=unright unrest=unreste fickle=unsad
harsh=unsofte open=unshette unlikely=unlykly distrust=untrust rudely=uncurteisly
unarmed=unarmed joyless=unfestlich unreasonable=unresonable unaware=unwiting
unburied=unburied sincere=unfeyned unquenched=unslekked wastefully=unthriftily
folly=unwit unable=unable rash=unavysed improper=uncovenable distasteful=unsavory
irreverently=unreverently inconstancy=unstedefastnesse unlawful=unleveful
unseam=unsowen uncharitably=uncharitably uncovered=uncovered aversion=unlust
impiety=undevocioun unholy=unholy unordained=unordred hidden=unshewed
wrong-time=untyme unroof=unhiled
""")
GLOSS = mapping("""
then=tho asunder=a-two spirit=ghost teach=teach news=tiding prayer=orison 
learn=lere labour=swink bright=sheen splendid=gay worthy=digne rock=roche joke=jape
together=yfere wish=wilne dream=sweven agreement=foreward prosperity=thrift kin=kindred
slave=thrall lament=bewail make=wrought eager=lusty simple=seely compensation=meed,mede
faithfulness=soothfastness eternal=perdurable,eterne enough=suffisant corpse=corse lawful=leeful
humility=humblesse common=burel merchant=chapman nurse=nourice show=kithe promise=behight
forsake=forlet prepare=dight refuse=renay praise=hery obedient=obeisant write=indite
restore=warish suitable=covenable time=stound achievement=emprise 
hasten=hie quickly=swith attempt=assay endure=dure foe=foeman describe=descrive
forgive=assoil lose=forgo
""")
AFFIL = {
    "english": "england",
    "briton": "britain",
    "french": "france",
    "greek": "greece",
    "roman": "rome",
    "syrian": "syria",
    "flemish": "flanders",
    "fleming": "flanders",
    "scot": "scotland",
    "italian": "italy",
    "german": "germany",
    "arabian": "arabia",
    "spanish": "spain",
    "jew": "judah",
    "christian": "christ",
    "hebrew": "israel",
    "trojan": "troy",
    "parisian": "paris",
    "athenian": "athens",
    "theban": "thebes",
    "egyptian": "egypt",
    "persian": "persia",
    "turk": "turkey",
    "breton": "brittany",
}


def contextual(t, x, ts, j):
    i = t["i"]
    w = fold(t["w"])
    b = t["b"]
    p = t["t"]
    d = t["d"]
    if x in AFFIL:
        if x == "christian":
            return x
        return "~" + x
    if kind(i) in ("contents", "heading"):
        if w in (
            "hen",
            "crowe",
            "he",
            "god",
            "your",
            "be",
            "for",
            "is",
            "who",
            "that",
            "his",
            "this",
            "and",
            "also",
            "thus",
            "of",
            "which",
            "by",
        ):
            return w if w != "crowe" else "crow"
        if w == "seinte":
            return "saint"
        if w in ("yeomans", "yemen"):
            return "yeoman"
        if w in ("dame", "lady"):
            return "lady"
        return x
    if x.startswith("^"):
        return x
    if w == "thestaat" and i == 20397:
        return "state" if t["x"] == "reason" else ""
    if w == "fourthe" and i == 21853:
        if t["x"] == "have":
            return ""
        t["b"], t["t"] = "num_adj", "ord"
        return "fourth"
    if w == "hire" and i == 21853:
        return "their"
    if w == "albeit" and x in ("be", "it"):
        return ""
    if w == "whereas" and x == "as":
        return ""
    if w == "parishclerk" and x == "parish":
        return ""
    if w == "oneden":
        return "unite"
    if x == "well" and p.startswith("n"):
        if i in (3134, 4930, 6641, 11259, 16646, 17835):
            return "source"
        return "spring" if i in (8591, 13541, 17056) else "water_well"
    if x == "one-person" and i in (
        225,
        396,
        2139,
        2428,
        2434,
        3125,
        5664,
        6017,
        6868,
        7105,
        7585,
        7990,
        7993,
        8142,
        8508,
        8663,
        9365,
        9666,
        10605,
        11110,
        11188,
        11467,
        11519,
        11832,
        11901,
        12381,
        12501,
        12638,
        13195,
        13225,
        15674,
        15976,
        16867,
        17517,
        18054,
        18323,
        18691,
        19103,
        19779,
        19900,
        20049,
        20298,
        20597,
        20601,
        20755,
        20845,
        20896,
        20927,
        20969,
        21517,
        21518,
        21854,
        21902,
        21903,
        22285,
        22926,
    ):
        return "one"
    if w in ("ones", "oones") and i in (
        4081,
        5234,
        5546,
        5972,
        7882,
        8866,
        8871,
        8876,
        10110,
        11165,
        12860,
        14944,
        15030,
        18156,
        20425,
        22169,
        22171,
        22172,
    ):
        return "once-count"
    if w in PREFIX_READINGS:
        if w == "unwar" and b == "adv":
            return "unawares"
        if w in (
            "unknowe",
            "unknowen",
            "unwiting",
            "unburied",
            "unarmed",
            "unordred",
            "uncovenable",
            "uncovered",
            "unconninge",
        ):
            t["t"], t["b"] = ("n1", "n") if w == "unconninge" else ("j", "adj")
        return PREFIX_READINGS[w]
    if w == "ordred" and i == 22004:
        t["t"], t["b"] = "j", "adj"
        return "ordained"
    if w == "male":
        return "male" if i in (11274, 22003) else "bag"
    if w == "wont" and x == "dwell":
        t["t"], t["b"] = "j", "adj"
        return "accustomed"
    if w == "bycause":
        if t["x"] == "by":
            return ""
        t["t"], t["b"] = "cs", "conj"
        return "because"
    if w == "hardily":
        return "boldly" if i == 15958 else "surely"
    if w == "lightly":
        return "readily"
    if w in ("outrely", "uterly", "utterly"):
        return "utterly"
    if w == "sadly":
        return {5412: "deeply", 6011: "carefully"}.get(i, "firmly")
    if w in ("sad", "sadde"):
        if i == 18769:
            return "weary"
        if i in (3082, 13762, 13826, 14124, 14287, 15084):
            return "solemn"
        if i in (4715, 14643):
            return "sensible"
        if i == 19650:
            return "reliable"
        return "steadfast"
    if x == "astart":
        return "escape"
    if x == "fell" and b == "adj":
        return "fierce"
    if x == "swow":
        return "swoon"
    if x == "wax" and p.startswith("v"):
        return "grow"
    if x == "misericord":
        return "mercy"
    if x == "misease":
        return "distress"
    if x == "abye":
        return "pay-dearly"
    if x == "c" and "&c." in LINES[i]:
        return "and-more"
    if x == "je" and w == "ie":
        return "i"
    if w in ("deus", "dominus", "domine"):
        return "lord" if w != "deus" else "god"
    if x == "tho":
        return "then" if b.startswith("adv") else "those"
    if x == "wood" and (p.startswith("j") or "insane" in d):
        return "mad"
    if x == "courage":
        return "spirit-heart"
    if x == "list":
        if "impersonal" in d:
            return "please"
        if "tournament" in d:
            return "tournament-field"
        if "desire" in d:
            return "desire"
    if x == "price" and i not in (894, 11675):
        return (
            "renown"
            if i in (144, 314, 2335, 6930, 9294, 12314, 14670, 17069, 17092, 23133, 23165)
            else "worth"
        )
    if x == "host" and "army" in d:
        return "army"
    if x == "keep" and "attention" in d:
        return "attention"
    if x == "light" and "weight" in d:
        return "light_weight"
    if x == "light" and "lightly" in d:
        return "easily"
    if x == "save" and "except" in d:
        return "except"
    if x == "voyage":
        return "journey"
    if x == "yard" and ("rod" in d or "stick" in d):
        return "rod"
    if x == "smart" and p.startswith("j"):
        return "sharp"
    if x == "array" and p.startswith("n") and i in (118, 150, 447):
        return "apparel"
    if x == "shrive":
        return "hear-confession" if b.startswith("v%") else "confession"
    if x == "shrift":
        return "confession"
    if x == "limiter":
        return "licensed-beggar"
    if x == "fowl":
        return "bird"
    if x == "silly":
        return "innocent"
    if x == "prick" and i in (
        268,
        6766,
        6769,
        6789,
        6790,
        6795,
        6817,
        6831,
        6860,
        16559,
        18446,
        18461,
        18469,
    ):
        return "gallop"
    if x == "right" and p == "j" and "true" in d:
        return "true"
    if x == "very" and "verray" in w:
        return "true"
    if (
        x == "very"
        and w == "right"
        and j + 1 < len(ts)
        and ts[j + 1]["x"] in ("so", "thus", "as", "now", "anon", "there", "here")
    ):
        return "just"
    if x in ("a", "an") and b == "prep":
        return "on"
    if x == "an" and p == "dt":
        return ""
    if x == "therewithal" or x == "therewith":
        return "with-that"
    if x == "therein":
        return "in-that"
    if x == "thereof":
        return "of-that"
    if x == "thereas":
        return "where"
    if x == "there" and j + 1 < len(ts) and ts[j + 1]["x"] == "as" and fold(ts[j + 1]["w"]) == "theras":
        return "where"
    if w == "theras" and x == "as":
        return ""
    if w == "butif":
        return "unless" if x != "if" else ""
    if w == "wheras" and x == "as":
        return ""
    if w == "noght" and j and any(y["x"] == "ne" for y in ts[max(0, j - 3) : j]) and x == "nothing":
        return "not"
    if w == "quod":
        return "say"
    if (
        x == "nor"
        and w == "ne"
        and j == 0
        and any(y["x"] in ("not", "no", "never", "nought") for y in ts[1:6])
    ):
        return "nor"
    if w == "benedicite":
        return "bless"
    if x in ("nature", "fortune", "death", "love") and t["w"].istitle() and j > 0 and b.startswith("n"):
        return "^" + x
    if x == "listen" and p.startswith("n") and w == "herkeneth":
        return "listen"
    if x == "seely" and "poor" in d:
        return "poor"
    if i >= 22362:
        if w == "here" and j + 1 < len(ts) and ts[j + 1]["t"].startswith(("n", "j")):
            return "their"
        if w == "cure" and j + 1 < len(ts) and ts[j + 1]["t"].startswith("n"):
            return "our"
        if w == "sone" and j + 1 < len(ts) and ts[j + 1]["x"] in ("he", "they", "she", "it", "i", "we", "as"):
            return "soon"
        if w in ("deeth", "deth"):
            return "death"
        if w in ("gilt", "gult"):
            return "guilt"
        if w in ("londe", "lond"):
            return "land"
        if w == "outlawes":
            return "outlaw"
        if w in ("leste", "lesten"):
            return "listen" if p.startswith("v") else x
        if w == "wardeynes":
            return "warden"
        if w == "norture":
            return "upbringing"
        if w == "wilde" and p.startswith("j"):
            return "wild"
        if w == "queste":
            return "jury"
    return GLOSS.get(x, x)


def derive(reg, x, tag):
    name = AFFIL[x]
    who = reg.name(name, name)
    adj = tag.startswith("j")
    key = "ct_relation_" + x + ("_adj" if adj else "_person")
    if key in reg.d:
        return key
    unit = reg.d[who]["form"]
    if x in ("latin", "english", "french", "greek", "hebrew") and not adj:
        roots = [who, "tongue"]
        form = unit + " " + reg.d["tongue"]["form"]
    elif adj:
        form = unit + reg.lang.suffix["adj"][0]
        roots = [who]
    else:
        form = unit + reg.lang.suffix["ag"][0]
        roots = [who]
    return reg.add(
        key,
        form,
        x.title(),
        "modifier" if adj else "noun",
        x.title() + ", derived from the native name for " + name.title() + ".",
        roots,
    )


def prose_chunks(rows):
    # Use the actual witness offsets including any intervening newline. A clause
    # is allowed to cross a physical TXT wrap, but never a paragraph boundary.
    raw = SOURCE.read_text("utf8")
    from bisect import bisect_right

    for i in rows:
        if kind(i) != "prose":
            yield i, i, OFF[i - 1], OFF[i] - 1, rows[i]
            continue
        if i - 1 in rows and kind(i - 1) == "prose":
            continue
        j = i
        while j + 1 in rows and kind(j + 1) == "prose":
            j += 1
        lo = OFF[i - 1]
        hi = OFF[j] - 1
        if i == 7015:
            yield i, j, lo, hi, rows[i] + rows[j]
            continue
        tokens = []
        starts = []
        ends = []
        for n in range(i, j + 1):
            mt = list(WORD.finditer(LINES[n]))
            for t in rows[n]:
                m = mt[t["j"]]
                starts.append(OFF[n - 1] + m.start())
                ends.append(OFF[n - 1] + m.end())
                tokens.append(t)
        start = 0
        offset = lo
        while start < len(tokens):
            choices = []
            for z in range(start, min(start + 29, len(tokens))):
                if z + 1 < len(tokens) and starts[z + 1] < ends[z]:
                    continue
                end = z + 1
                endtext = hi if end == len(tokens) else starts[end]
                gap = raw[ends[z] : endtext]
                if endtext - offset > 175 and choices:
                    break
                if end == len(tokens):
                    choices.append((200, end, hi))
                    break
                if not re.search(r"\s", gap):
                    continue
                count = end - start
                if count < 5:
                    continue
                penalty = abs(19 - count)
                score = (
                    110
                    if re.search("[.!?]", gap)
                    else 89
                    if re.search("[;:]", gap)
                    else 57
                    if "," in gap
                    else 25
                    if tokens[end]["x"]
                    in ("when", "and", "for", "but", "because", "if", "which", "who", "that", "or")
                    else 0
                )
                if len(tokens) - end < 5:
                    score -= 52
                if tokens[z]["b"] in ("prep", "indef_art", "def_art", "pron%gen", "part", "conj", "adj"):
                    score -= 42
                split = ends[z] + re.search(r"\s", gap).start()
                choices.append((score - penalty, end, split))
            _, z, end = max(choices)
            a = bisect_right(OFF, offset)
            b = bisect_right(OFF, end - 1)
            yield a, b, offset, end, tokens[start:z]
            start = z
            offset = end
            while offset < hi and raw[offset].isspace():
                offset += 1
