"""Estimate one English focus word per spoken word from the construction gloss.

All offsets are in the unmodified source. Spelling variants, inflections and
translation equivalents are comparison keys only. Milton often puts the verb
first where Vayrshemon puts it last, so matches may cross.
"""
from collections import defaultdict
from functools import lru_cache
import re

import numpy as np
from scipy.optimize import linear_sum_assignment

WORD = re.compile(r"[^\W_]+(?:[’'\-][^\W_]+)*")
AMOUNT = r"([0-9]+(?:/[0-9]+)?)"
EQUATION = re.compile(rf"{AMOUNT} [÷+−] {AMOUNT} = {AMOUNT} \(decimal values\)")
FEATURE = re.compile(r"\([^)]*\)")
ROMAN = "I II III IV V VI VII VIII IX X XI XII".split()

# Gloss -> Milton's words, including historical spellings and irregular verbs.
# Prefer a direct match when both readings occur in a passage.
EQUIVALENTS = {
    "mirror":"glass", "remember":"recall",
    "you":"thou thee ye yee", "your":"thy thine", "thy":"thine your",
    "they":"them", "their":"thir", "he":"him hee", "she":"her shee", "i":"me mee",
    "we":"us wee", "my":"mine", "yourself":"thyself self", "thyself":"self",
    "myself":"self", "itself":"self", "herself":"self", "themselves":"selves",
    "be":"is am art are was wast wert were been bin being", "have":"has hath had hast",
    "do":"does doth did didst dost done don doe doing", "go":"went gone gon goe going goes", "give":"gave given givn impart",
    "bring":"brought", "take":"took taken", "see":"saw seen seest", "lie":"lay lain lying",
    "say":"said saith", "speak":"spake spoke spoken", "fall":"fell fallen falln",
    "come":"came", "choose":"chose chosen", "teach":"taught", "know":"knew known",
    "forbid":"forbidden forbidn", "make":"made madst", "rise":"rose risen risn arose arise ascend",
    "begin":"began begun", "bear":"bore born borne bare", "hold":"held",
    "sit":"sat sate satst", "stand":"stood", "run":"ran", "fly":"flew flown",
    "strike":"struck strook smote", "seek":"sought", "think":"thought", "find":"found",
    "hear":"heard", "tell":"told relate", "leave":"left", "grow":"grew grown",
    "throw":"threw thrown", "eat":"ate eatn eaten", "lead":"led", "lose":"lost loose",
    "feel":"felt", "sing":"sung sang", "draw":"drew drawn", "send":"sent",
    "behold":"beheld", "meet":"met", "flee":"fled fly flie", "shine":"shone shon",
    "show":"shew shewn shown present propose", "only":"onely sole",
    "than":"then", "although":"though", "until":"till", "about":"of",
    "which":"that whom wherein whereon whereof whereat", "who":"that whom", "that":"which yon yonder thereon",
    "human":"man men mans mankind", "humanity":"mankind mankinde", "deadly":"mortal",
    "heaven":"heavn heavns heavnly", "heavenly":"heavnly", "earthly":"earthlie",
    "air":"aire", "centre":"center", "middle":"midst mid amidst", "hasten":"hast haste hastn rush",
    "skip":"past", "thereby":"thereupon", "help":"aid", "taste":"tast",
    "blessed":"blissful blest", "horeb":"oreb", "zion":"sion", "mountain":"mount",
    "time":"space", "conquer":"vanquish invincible", "company":"crew", "darkness":"darknes gloom",
    "before":"ere erst earst", "around":"round", "often":"oft",
    "from":"out thence whence hence", "lest":"least", "among":"amongst",
    "drive":"drove driven drivn chase", "against":"from", "flower":"flour flourie",
    "appear":"appeer", "war":"warr", "join":"joyn unite link", "receive":"receave",
    "govern":"rule", "rule":"reign", "answer":"reply replid", "safety":"secure safe",
    "morning":"morn matin", "evening":"eevning eevn", "animal":"beast",
    "sphere":"sphear orb orbe", "fire":"fiery fierie", "pass":"past",
    "open":"opn", "wander":"wandr stray", "roll":"rowl", "over":"ore",
    "weapon":"arms armes", "there":"thence thither therein", "where":"whence whither",
    "here":"hither hence heer", "some":"som", "near":"nigh neer adjoyning",
    "afterward":"afterwards", "on":"upon whereon", "immediately":"forthwith strait",
    "different":"various divers differing", "none":"no", "earth":"soil soile soyle ground",
    "towards":"toward", "fear":"dread", "thus":"so", "meanwhile":"while",
    "battle":"battel", "great":"huge grand", "terrible":"dire horrid horrible",
    "terror":"horrid", "lack":"want wanting", "hang":"hung pendant", "finally":"last lastly length",
    "scarcely":"scarce scarse", "break":"broke broken", "happen":"befall befell befalln",
    "outside":"outward without", "straight":"strait direct upright", "wonder":"wondr",
    "spread":"spred outspread", "dark":"obscure dusky duskie", "except":"save but",
    "within":"inward", "anything":"aught", "virtue":"vertue vertu", "perfect":"perfet",
    "wide":"spacious", "bend":"bent", "whole":"entire total", "move":"moove",
    "clear":"cleer", "resist":"oppose withstood", "fight":"fought combat", "dwell":"dwelt",
    "soon":"anon", "between":"betwixt twixt", "clothe":"clad cloath", "hide":"hid hidden",
    "many":"numerous", "enough":"sufficient anough suffice", "build":"built",
    "wrath":"wrauth ire", "forever":"ever", "seize":"seise", "deceive":"deceave beguile",
    "work":"wrought wraught", "vast":"immense huge", "evil":"ill bad", "keep":"kept retain",
    "angel":"angelic angelical", "curse":"accurst", "fittingly":"fitliest", "rhyme":"rhime",
    "council":"councel", "decide":"determin", "discover":"find", "companion":"associate",
    "close":"fast", "not":"no", "region":"tract clime", "sight":"view", "prophecy":"prophesie",
    "in":"wherein therein", "upon":"thereon whereon", "undertake":"undertook undertaken",
    "adventurous":"adventrous",
    "light":"illumin", "height":"highth", "beginning":"first", "bright":"orient",
    "raise":"rear erect", "high":"sublime aloft", "separate":"divide sever",
    "all":"universal", "pleasure":"pleasant", "alter":"change", "change":"alter",
    "destroy":"destruction abolish", "use":"usd useful", "create":"creator creatour",
    "beget":"begot begotten", "tower":"towr", "valley":"dale vale", "east":"orient eastern",
    "stock":"race", "darken":"obscure", "foretell":"foretold", "rejoice":"rejoyce",
    "pour":"powr", "alone":"single sole", "satisfy":"satiate satisfid", "purpose":"intent",
    "why":"wherefore wherfore", "equally":"alike", "always":"alwayes ever",
    "face":"visage", "judge":"deem adjudge", "follow":"ensue succeed", "dreadful":"dire",
    "man":"men", "hell":"hellish infernal", "win":"won", "boundary":"bound limit",
    "reveal":"discover", "perceive":"perceave", "shake":"shook shaken shakn", "bless":"blest",
    "sovereign":"sovran", "higher":"superior superiour", "crowd":"throng",
    "cherub":"cherubim cherubic", "sink":"sunk sank", "twofold":"double",
    "threaten":"threatn", "shadow":"shade",
    "strength":"vigour", "extinguish":"extinct", "helmet":"helm", "order":"array",
    "aim":"aspire", "allow":"let", "blade":"brand",
    "blow":"blew blown", "furrow":"trench",
    "far":"remote", "exceed":"surpass excel", "up":"upward", "down":"downward",
    "soothe":"swage", "ease":"mitigate", "courage":"valour", "consider":"deliberate",
    "smoke":"smoak", "banner":"ensign", "red":"ruddy", "bounce":"redound",
    "closely":"close", "measure":"immeasurable",
}


@lru_cache(maxsize=16384)
def forms(text):
    """Index possible bases without changing the text or its scalar positions."""
    word = text.casefold().replace("’","").replace("'","").replace("vv","w")
    result = {word:100}
    for ending in ("s","es","d","ed","ing","st","est","eth","er","ly","e","t","en","or","ous"):
        if word.endswith(ending) and len(word)-len(ending)>=3:
            stem = word[:-len(ending)]
            result.setdefault(stem,92)
            if ending in ("ing","d","ed","st","est","t","er","eth"):
                result.setdefault(stem+"e",90)
                if stem[-1]==stem[-2]:
                    result.setdefault(stem[:-1],90)
    if word.endswith(("ies","ied")):
        result[word[:-3]+"y"] = 92
    if word.endswith("ie"):
        result[word[:-2]+"y"] = 92
    if word.endswith(("ier","iest")):
        result[word.rsplit("i",1)[0]+"y"] = 91
    for stem in list(result):
        if len(stem)>=5 and stem.endswith(("er","or")):
            result.setdefault(stem[:-2],84)
        for ending in ("less","ful","able","ible","ie","ly","ish","y"):
            if stem.endswith(ending) and len(stem)-len(ending)>=3:
                result.setdefault(stem[:-len(ending)],82)
        if len(stem)>3 and stem[-1]==stem[-2]:
            result.setdefault(stem[:-1],89)
        if stem.startswith("un") and len(stem)>5:
            result.setdefault(stem[2:],86)
    if "-" in word:
        for part in word.split("-"):
            for stem,score in forms(part).items():
                result.setdefault(stem,score-5)
    return result


def terms(gloss):
    roots = [s.casefold() for s in re.findall(r"\w+",FEATURE.sub("",gloss))]
    if "acc." in gloss:
        obj = {"he":"him","she":"her","i":"me","they":"them","we":"us","you":"thee"}
        if roots and roots[-1] in obj:
            roots.append(obj[roots[-1]])
    return roots


def match(glosses, tokens, *, equivalents=EQUIVALENTS):
    """One-to-one assignment of anchors. Distance only disambiguates evidence."""
    index = defaultdict(list)
    for j,token in enumerate(tokens):
        for base,weight in forms(token).items():
            index[base].append((j,weight))
        # "Calls back the lovely April" uses the whole phrase for remember.
        # Leave an ordinary call alone and prefer a literal match when present.
        if "call" in forms(token) and j+1<len(tokens) and tokens[j+1].casefold()=="back":
            index["remember"].append((j,80))
    n,m = len(glosses),len(tokens)
    scores = np.zeros((n,m+n))
    for i,roots in enumerate(glosses):
        for k,root in enumerate(reversed(roots)):
            for candidate in [root,*equivalents.get(root,"").split()]:
                for j,weight in index.get(candidate,()):
                    distance = abs((i+.5)/n-(j+.5)/m)
                    value = weight - (18 if candidate!=root else 0) - 24*k - 10*distance
                    scores[i,j] = max(scores[i,j],value)
    left,right = linear_sum_assignment(scores,maximize=True)
    links = {i:j for i,j in zip(left.tolist(),right.tolist()) if scores[i,j]>0}
    # A single English form can express an entire construction.
    for i,roots in enumerate(glosses):
        if i in links or not roots:
            continue
        for neighbor in (i+1,i-1):
            if neighbor not in links:
                continue
            j = links[neighbor]
            token = tokens[j].casefold()
            if ((roots==["most"] and token.endswith("est")) or
                (roots==["more"] and token.endswith("er")) or
                (scores[i,j]>0 and ("-" in token or token.startswith(("where","there","whence","thence"))))):
                links[i] = j
                break
    return links


def align(row, *, equivalents=EQUIVALENTS):
    """Produce passage-relative scalar ranges. A shared gloss can span several
    spoken words. Retain one English anchor when the source also has one word.
    """
    source = row["source"]
    words = row["words"]
    if "sourceRanges" in row:
        return row["sourceRanges"]
    result = [None]*len(words)
    tokens = list(WORD.finditer(source))
    if not tokens or not row["gloss"]:
        return result
    groups = defaultdict(list)
    for j,word in enumerate(words):
        if word["glossRange"]:
            groups[tuple(word["glossRange"])].append(j)
    glosses, slots = [], []
    for (a,b),indices in groups.items():
        roots = terms(row["gloss"][a:b])
        if roots==["according","to"]:
            roots = ["according"]
        if roots in (["two","times"],["three","times"]):
            adverb = "twice" if roots[0]=="two" else "thrice"
            if any(t[0].casefold()==adverb for t in tokens):
                roots = [adverb]
        if row.get("kind")=="heading" and len(roots)==1 and roots[0].isdigit() and 1<=int(roots[0])<=12:
            roots = [ROMAN[int(roots[0])-1].lower()]
        if len(indices)>1 and len(indices)==len(roots):
            for root,i in zip(roots,indices):
                glosses.append([root])
                slots.append([i])
        else:
            glosses.append(roots)
            slots.append(indices)
    links = match(glosses,[t[0] for t in tokens],equivalents=equivalents)
    for k,j in links.items():
        for i in slots[k]:
            result[i] = list(tokens[j].span())
    return result


def align_calculation(row,words):
    """Highlight each operand and the result as a complete quantity in the Grammar."""
    equation = EQUATION.match(row["source"])
    if not equation or not words:
        return
    # The written parts-out-of-equal-parts construction shares one gloss.
    groups = list(re.finditer(r"[0-9ÀÁ]+ threnin tha [0-9ÀÁ]+ ilmem threnin(?:’tha)?|\S+",row["native"]))
    slots = list(re.finditer(r"[^·\s](?:[^·]*[^·\s])?",row["gloss"]))
    if len(groups)!=len(slots):
        return
    amounts = [s[0].split("(")[0] for s in slots if s[0][0].isdigit()]
    if tuple(amounts)!=equation.groups():
        return
    spans = []
    index = 0
    for group,slot in zip(groups,slots):
        source = None
        if slot[0][0].isdigit():
            index += 1
            source = list(equation.span(index))
        spans.extend([(list(slot.span()),source)]*len(group[0].split()))
    if len(words)==len(spans):
        for word,(gloss,source) in zip(words,spans):
            word["glossRange"],word["sourceRange"] = gloss,source


def with_lead(previous, row, previous_ranges, ranges):
    """Some verse blocks start with the end of Milton's preceding line.

    Require two distinct unclaimed words within the same chapter. Repeated
    terms such as "and" can also belong to both sides of a verse break.
    """
    source = row["source"]
    if "sourceRanges" in row:
        return row.get("sourceWithLead",(source,ranges))
    if (row.get("kind")!="verse" or previous.get("kind")!="verse" or
            previous["chapter"]!=row["chapter"] or all(ranges[:5])):
        return source,ranges
    last = max((s[1] for s in previous_ranges if s),default=len(previous["source"]))
    before = previous["source"]
    # A repeated word near the end of the source can obscure a whole
    # continuation. In this case check the final clause as well.
    if not any(ranges[:3]):
        last = max(before.rfind(ch,0,last) for ch in ";:.!?,")+1
    tail = before[last:]
    tokens = list(WORD.finditer(tail))[-16:]
    if len(tokens)<2:
        return source,ranges
    start = last+tokens[0].start()
    lead = before[start:].rstrip()+"\n"
    expanded = align(dict(row,source=lead+source))
    used = {s[0] for s in previous_ranges if s}
    borrowed = {a[0]+start for a in expanded[:12] if a and a[0]<len(lead)}
    if len(borrowed-used)>=2 and expanded.count(None)<ranges.count(None):
        skip = min(a[0] for a in expanded if a)
        shifted = [[span[0]-skip,span[1]-skip] if span else None for span in expanded]
        return lead[skip:]+source,shifted
    return source,ranges
