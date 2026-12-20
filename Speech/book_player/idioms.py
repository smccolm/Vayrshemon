"""English study links for the reviewed four-column Idiom Inventory."""
import re

from . import english


# Zero-based English tokens in spoken order. Pairs include both endpoints.
# For example, the two occurrences of "show" in the introduction correspond
# to "shows" and "gives". The latter belongs to the subject guide.
PASSAGES = {
    "p1.1": [2,(1,2),1,1,1],
    "p1.2": [0,0,0,1,3,4,6,5, 7,8,(10,12),(13,14),14,9, (16,17),20,21,22,23,24,18],
    # "The long way" returns as "a detour" in the explanation.
    "p9.2": [1,2,3,5, 9,11,12,14,7,7,8, 18,19,17,15,22,21],
    "p9.4": [4,3,1,2, (12,16),(12,13),13,14,(15,16),(15,16),15,10,10,11,6,7,(6,7), 17,21,22,20],
    "p9.6": [3,4,1, 8,9,10,11,6, (12,14),20,24,25,21,23,19],
    "p9.7": [0,1,4,5,6,2,10,11,7,8,12,14,18,19,17,(18,19),15,16,7,13],
    "p9.8": [1,2,3,5,6,0, 14,17,18,15,12,13,(7,8), 20,22,23,21],
    "p9.9": [3,4,2,0,1,7,5,6, 9,10,11,13,14,8, 15,20,17,18],
}

# These readings apply both to the guide and to its destination headings.
# A single English word sometimes carries a complete native construction.
SUBJECTS = {
    "The distance between two hands": [1,2,3,4],
    "The house that keeps watch": [1,2,(3,4)],
    "The names a household keeps": [1,(2,4),3,4],
    "Rules the children lend us": [0,(1,4),2,4,3],
    "The workbench": [1,1,1,1],
    "A boat on the stocks": [1,2,4,4],
    "The net on the mending pegs": [1,1,2,5,(4,5),4],
    "Work in company": [0,1,2],
    "From the landing stone to supper": [0,2,3,4,5],
    "The common square": [(1,2),(1,2),(1,2)],
    "Judgment and the hand in office": [0,1,3,4,5],
    "Harvest and aftermath": [0,1,2,2],
    "Traces and questions": [0,1,2],
    "The pilot's share of the harbor": [1,2,3,5],
    "Weather that comes aboard": [0,1,3,3,2],
    "What the beach gives back": [0,2,3,4],
    "Beasts and their seasons": [0,1,(2,3)],
    "At the end of the handline": [0,2,3,5],
    "Breath over the water": [0,1,3],
    "A garden with salt at its gate": [1,2,3,4,(5,6)],
    "Roads and the loss of home": [0,1,3,4,5],
    "The roads beyond the last headland": [1,2,4,5],
    "Prayer, doubt and awe": [0,(0,1),1,2,3],
    "Time, age and the dead": [0,(0,1),1,2,4],
    "Games with rules and games without": [0,1,2,3,4,5,(4,5)],
    "Getting the hang of things": [(1,2),4,(1,4),0],
    "The timing of laughter": [1,2,3],
    "What we owe ourselves": [0,3,3,2,1],
}

# Keep modern senses and inflections local to this book.
EQUIVALENTS = {
    **english.EQUIVALENTS,
    "person":"people someone somebody", "child":"children", "woman":"women",
    "tooth":"teeth", "foot":"feet", "mouse":"mice", "goose":"geese",
    "ox":"oxen", "bread":"loaf", "merchant":"seller", "labour":"work",
    "coverlet":"blanket", "harbour":"harbor", "neighbour":"neighbor",
    "colour":"color", "favour":"favor", "honour":"honor", "centre":"center",
    "near":"close nearby beside", "small":"little", "brief":"quick short",
    "common":"ordinary", "other":"another", "desire":"wish want",
    "beloved":"lover loved", "consent":"agreement", "intimate":"close",
    "whether":"if", "thy":"your", "self":"myself himself herself yourself ourselves themselves",
    "intend":"meant", "catch":"caught", "pay":"paid", "buy":"bought", "sell":"sold",
    "wear":"wore worn", "spend":"spent", "forget":"forgot forgotten", "write":"wrote written",
    "light":"lit", "feed":"fed", "weep":"wept", "sleep":"slept", "swim":"swam swum",
    "tear":"tore torn", "lend":"lent", "lay":"laid", "win":"won", "dig":"dug",
    "ring":"rang rung", "bind":"bound", "wind":"wound", "shake":"shook shaken",
    "shut":"closed", "depart":"left", "laugh":"laughter", "wake":"woke woken",
    "labourer":"worker", "law":"rule", "speak":"spoke spoken talk", "say":"said told",
    "scribe":"clerk", "pitcher":"jug", "supper":"dinner", "evening":"dusk",
    "ferryboat":"ferry", "mist":"fog", "threshold":"doorstep", "broth":"soup",
    "stone":"pebble", "magistrate":"judge", "dish":"saucer", "plank":"board",
    "jest":"joke", "each":"every", "further":"extra", "within":"inside",
    "way":"road", "judgment":"verdict", "start":"begin began", "error":"mistake",
    "guest":"visitor", "reckon":"count", "joy":"pleasure", "little":"small",
    "shore":"beach", "absent":"missing", "yet":"still", "above":"over", "upon":"on",
    "before":"ahead", "space":"room", "day":"daylight", "after":"later", "wish":"want",
    "repair":"mend", "picture":"photograph", "smile":"grin", "story":"tale", "tale":"story",
    "i":"me mine im ive", "we":"us weve", "you":"youre youve",
}

# English often collapses several words in the construction gloss to one.
# Only share an anchor when that form occurs once in the same passage section.
SHARED = {
    "no person": ("nobody",), "no thing": ("nothing",), "all person": ("everyone","everybody"),
    "each person": ("everyone","everybody"), "person of maturity": ("adult","adults"),
    "with voice": ("aloud",), "to side": ("sideways",), "lower side": ("underside",),
    "one more": ("extra",), "at last": ("finally",), "before all": ("public","publicly"),
    "water among rock": ("pool","pools"), "written sign": ("letter","letters"),
    "without danger": ("safe","safely"), "ripe become": ("ripens","ripened"),
    "little by little": ("gradually",), "longer way": ("detour",),
    "small dish": ("saucer","saucers"), "physical heavens": ("heaven","heavens"),
    "burnt-residue": ("ash","ashes"), "wall-plank": ("shelf","shelves"),
    "weave-frame": ("loom","looms"), "wood-nail": ("peg","pegs"),
    "buy-person": ("customer","customers"), "boat-person": ("boatman","boatmen"),
    "foot-mark": ("footprint","footprints"), "food-chest": ("cupboard","cupboards"),
    "bake-house": ("bakery",), "bed-cloth": ("blanket","blankets"),
}
SENTENCE = re.compile(r'[.!?][”’"]?\s+')


def match_section(part):
    links = english.align(part,equivalents=EQUIVALENTS)
    if all(links) or not all(w["glossRange"] for w in part["words"]):
        return links
    groups = {}
    for i,word in enumerate(part["words"]):
        groups.setdefault(tuple(word["glossRange"]),[]).append(i)
    labels = [english.FEATURE.sub("",part["gloss"][a:b]).casefold().strip(".,;:?!") for a,b in groups]
    indices = list(groups.values())
    tokens = list(english.WORD.finditer(part["source"]))
    for i in range(len(labels)):
        for end in range(min(i+3,len(labels)),i,-1):
            forms = SHARED.get(" ".join(labels[i:end]))
            if forms:
                matches = [list(t.span()) for t in tokens if t[0].casefold() in forms]
                members = [j for group in indices[i:end] for j in group]
                if len(matches)==1 and all(links[j] in (None,matches[0]) for j in members):
                    for j in members:
                        links[j] = matches[0]
                    break
    return links


def reviewed(row):
    source = row["source"]
    links = PASSAGES.get(row["key"])
    if links is None:
        title,sep,number = source.partition(" · ")
        if title not in SUBJECTS or not (row["kind"]=="heading" or (sep and number.isdecimal())):
            return None
        links = SUBJECTS[title]
        if sep:
            links = [*links,-1]
    tokens = list(english.WORD.finditer(source))
    if len(links)!=len(row["words"]) or not tokens:
        return None
    spans = []
    for link in links:
        a,b = (link,link) if isinstance(link,int) else link
        if b>=len(tokens):
            return None
        spans.append([tokens[a].start(),tokens[b].end()])
    return spans


def sections(row):
    """Keep a definition from claiming English words in its idiom or citation."""
    native,source = row["native"],row["source"]
    end = len(re.sub(r" \([^()]+\)$","",source))
    first = left = 0
    if ": " in native and " — " in source:
        colon = native.index(": ")
        first = next(j for j,w in enumerate(row["words"]) if w["nativeRange"][0]>colon)
        dash = source.index(" — ")
        yield 0,first,0,dash
        left = dash+3
    # Sentence breaks differ in some paraphrases. Keep the whole explanation
    # together in that case instead of assuming one sentence on either side.
    starts = [j for j in range(first+1,len(row["words"])) if row["words"][j]["sentence"]]
    cuts = list(SENTENCE.finditer(source,left,end))
    if len(starts)==len(cuts):
        for j,cut in zip(starts,cuts):
            yield first,j,left,cut.start()
            first,left = j,cut.end()
    yield first,len(row["words"]),left,end


def attach(rows):
    """Annotate the display copy only. A context span is not a word match."""
    for row in rows:
        spans = reviewed(row)
        if spans is None:
            spans = []
            for first,last,a,b in sections(row):
                words = row["words"][first:last]
                part = dict(words=words,gloss=row["gloss"],source=row["source"][a:b])
                links = match_section(part)
                for w,link in zip(words,links,strict=True):
                    if link is None:
                        w["sourceContext"] = [a,b]
                    spans.append([a+link[0],a+link[1]] if link else None)
        row["sourceRanges"] = spans
    return rows
