"""Translate Bacon's two books and retain source anchors for every aligned block."""

from collections import defaultdict, Counter
from functools import lru_cache
import gzip
import json
import re
from tools.bacon_source import CACHE, HASH, LINES, ROOT, TITLE, WORK, pairs, table
from tools.galileo_language import GalileoLexicon, simple
from tools.galileo_working import Reading, POSSESS, CARD, ORD, save
from tools.astronomical_register import load_into
from tools.leviathan_working import number_gloss


def language():
    # Language loading, historical dictionaries and shared registers match the Galileo edition.
    r = GalileoLexicon()
    load_into(r.lang)
    return r.lang


def letters(i):
    return "".join("abcdefghij"[int(x)] for x in str(i))


# New readings belong to this work. They do not change the dictionary of the issued books.
SENSES = {
    "fashionform": (
        "form make",
        "fashion",
        "To give something shape or to construct it in thought or language.",
    ),
    "treatment": ("subject examine", "treat", "To discuss a question or branch of learning."),
    "digestion": (
        "food change",
        "digestion",
        "The transformation of food in the body, also used figuratively of thoughts.",
    ),
    "reluctance": (
        "will against",
        "reluctance",
        "Unwillingness to act, as when someone resists giving up past labour.",
    ),
    "confederacy": (
        "join bond",
        "alliance",
        "A compact for mutual aid or cooperation, even between faculties of the mind.",
    ),
    "carver": ("carve person", "carver", "One who works by cutting or carving."),
    "tolerance": (
        "allow act",
        "toleration",
        "Deliberate permission for practices that might have been suppressed.",
    ),
    "marshalorder": ("order set", "marshal", "To arrange several things in a deliberate order."),
    "military": ("war about", "martial", "Pertaining to war or military affairs."),
    "mixture": ("mix thing", "mixture", "A blending of different things or qualities."),
    "apophthegm": ("short wise word", "apophthegm", "A pointed and memorable saying."),
    "roman": (
        "kjv_rome_acts person",
        "Roman",
        "A citizen of Rome or a person of Roman culture. As a modifier, belonging to Rome.",
    ),
    "subtilty": ("fine thought", "subtlety", "Sharpness of discrimination in matters hard to distinguish."),
    "universal": ("all general", "universal", "Extending to all members of the kind or to all cases."),
    "papacy": ("church head", "papacy", "The office and authority of the bishop of Rome."),
    "abstract": ("short word", "digest", "An abridged account of another person’s thought or work."),
    "god": ("god", "god", "A deity among others, as in the ancient polytheistic examples."),
    "consist": ("part be", "consist", "To have the stated elements as constituent parts."),
    "proceeding": ("go", "proceed", "To go forward from a given starting point."),
    "advocate": ("speak aid", "advocate", "One who argues for a cause."),
    "workplace": ("work place", "workshop", "Place of skilled work."),
    "behaviour": ("life manner", "conduct", "The way a person behaves in society."),
    "object": ("seek thing", "object", "What a power, activity or investigation takes as its subject."),
    "position": ("set word", "proposition", "A thesis advanced or maintained in argument."),
    "proposition": ("set word", "proposition", "An assertion offered for examination or argument."),
    "reduce": ("back bring", "reduce", "To bring back to a principle, order, class or form."),
    "genitive": ("own", "own", "Possession or particular relation."),
    "curiosity": ("know desire", "curiosity", "The desire to know, which can pass into prying."),
    "prerogative": ("special right", "prerogative", "A right or privilege peculiar to a person or faculty."),
    "statecraft": ("political_rule art", "statecraft", "The art of managing a state."),
    "freeknowledge": ("know free", "liberal learning", "Branches of learning pursued by a free person."),
    "learning": (
        "learn knowledge",
        "learning",
        "The body of cultivated knowledge, including its disciplines, as distinct from an individual act of learning.",
    ),
    "advancement": (
        "advance aid",
        "advancement",
        "Active furthering of a field of learning, as distinct from promotion in office.",
    ),
    "proficience": (
        "learn grow",
        "proficience",
        "Progress made in learning, as distinct from the acts that promote it.",
    ),
    "induction": (
        "part general reason",
        "induction",
        "Reasoning from examined particulars towards a general proposition.",
    ),
    "tradition": (
        "knowledge give",
        "transmission",
        "Delivery of knowledge to others through speech, writing and method.",
    ),
    "invention": ("seek find", "invention", "Finding what is sought, including arguments and the arts."),
    "divinity": ("divine doctrine", "divinity", "The discipline of revealed doctrine and worship."),
    "faculty": ("mind power", "faculty", "A particular working power of the mind."),
    "deficiency": (
        "work lack",
        "deficiency",
        "Work wanting in a field of knowledge, or a shortfall in its treatment.",
    ),
    "science": (
        "knowledge order",
        "science",
        "An ordered branch of knowledge, including the practical and liberal disciplines.",
    ),
    "civil": ("city rule", "civil", "Of human association and public affairs."),
    "political": ("rule art", "political", "Concerning the art and conduct of government."),
    "term": ("name word", "term", "A word or expression with a particular signification."),
    "naturalhistory": (
        "nature history",
        "natural history",
        "The record of nature in course, in variation and under human art.",
    ),
    "poesy": (
        "imagination history",
        "poesy",
        "Feigned history, the province of imagination, whether written in verse or prose.",
    ),
    "shop": ("sell house", "shop", "Premises where goods are offered for sale."),
    "goodness": ("good quality", "goodness", "The quality of being good."),
    "learningplace": ("learn place", "seat of learning", "Institution or place of study."),
    "eloquence": ("speak art", "eloquence", "The trained power of persuasive expression."),
    "cheerful": ("joy full", "cheerful", "With a willing and joyful disposition."),
    "interpretation": (
        "meaning show",
        "interpretation",
        "Drawing out or explaining the sense of signs, words or natural phenomena.",
    ),
    "argument": ("reason speak", "argument", "Reason or topic brought forward in discourse."),
    "axiom": ("general judgment", "axiom", "A general proposition or principle."),
    "refutation": ("error show", "refutation", "Answer to an objection or exposure of a fallacy."),
    "precept": ("teach rule", "precept", "A prescriptive rule for belief or practice."),
    "contemplative": ("mind see", "contemplative", "Directed to reflection or the apprehension of truth."),
    "contemplation": ("mind see", "contemplation", "Sustained consideration by the mind."),
    "scripture": ("holy write", "scripture", "The sacred writings under discussion."),
    "practiceart": ("work art", "practice", "Application or exercise of an art."),
    "morality": ("manner law", "morality", "Study or ordering of right conduct."),
    "philosophical": ("philosophy_inquiry", "philosophical", "Pertaining to philosophy."),
    "rightconduct": ("good manner", "right conduct", "Moral behaviour as a subject of study."),
    "sound": ("true firm", "sound", "Well grounded or free of defect."),
    "positive": ("set teach", "positive", "Established or directly stated as doctrine or law."),
    "learnedman": ("learn person", "scholar", "A learned person."),
    "deficient": ("lack", "deficient", "Wanting, or left insufficiently cultivated."),
    "intellectual": ("understanding", "intellectual", "Belonging to the understanding."),
    "formal": ("form", "formal", "Concerning the form of a thing."),
    "final": ("purpose", "final", "Concerning the end for which a thing exists."),
    "cause": ("cause", "cause", "A ground or explanation in the inquiry into things."),
    "negation": ("not say", "negation", "The denial of a proposition."),
    "perfection": ("full good", "perfection", "Completion or excellence in a given kind."),
}
ALIASES = pairs("""be=be he=he she=she us=wepl:a we=wepl me=i:a him=he:a them=they:a whom=who:a himself=he:refl herself=she:refl itself=it:refl themselves=they:refl ourselves=wepl:refl myself=i:refl oneself=one:refl
whereby=which_by wherein=which_in whereof=which_of wherewith=which_with whereunto=which_to whereto=which_to whereupon=which_upon thereby=that_by therewith=that_with therein=it_in thereof=it_of thereunto=that_to thereupon=that_upon wherefore=therefore
damagedtext=gal_illegibletext unwrittenscript=gal_untranscribedscript duplicatepage=gal_duplicatedpage
poetry=poetry_art philosophy=philosophy_inquiry philosopher=philosopher theology=bac_divinity theologian=divine_cleric metaphysic=metaphysics_first_causes metaphysics=metaphysics_first_causes physics=hobbes_physics physic=medicine logic=logic_argument_study
discover=discover inventor=find:ag about=about unless=unless unto=to upon=upon judgment=judgment judgement=judgment excellence=excellence excellency=excellence virtuous=virtue:m virtue=virtue learning=bac_learning discovery=discovery
teacher=teach:ag reader=read:ag government=political_rule church=church god=god author=writer writer=writer charity=kjv_charity_love_corinthians
oblation=oblation offering=oblation sacrifice=sacrificial_gift direction=direction regarding=about concerning=about touching=about
sense=sense subject=subject honour=honour honor=honour labour=labour neglect=neglect hold=hold render=give eloquent=bac_eloquence:m carry=carry oration=speech
consider=consider method=hobbes_method prince=prince primary=first chiefly=chief:adv mainly=chief:adv common=common commonly=common:adv
active=act:m passive=suffer:m turn=turn principle=locke_principle matter=topic_matter affair=business argument=bac_argument speak=speak may=may can=can must=must could=can ought=should might=may would=will shall=will
seem=seem hath=have yourself=you:refl thy=thou:g thee=thou:a thou=thou towards=towards toward=towards &c=other:pl
body=body faculty=bac_faculty there=there one=one not=not do=do according=accord:m this=this that=that those=those these=these each=each such=such must=must
although=although yet=yet therefore=therefore however=however hereby=this_by because=because nevertheless=nevertheless neither=neither either=either
colours=colour colour=colour color=colour history=history general=general speech=speech discourse=discourse will=will mighty=great preach=preach bless=bless
wisdom=wisdom power=power study=study use=use adopt=adopt_practice apply=apply murder=nēvar kill=kill
men=man:pl man=man persons=person:pl learn=learn knowledge=knowledge prophecy=prophecy inquire=seek enquiry=inquiry
diverse=various variety=variety_forms war=war especially=special:adv specially=special:adv truth=truth
whereas=whereas soever=ever whatsoever=whatever nevertheless=nevertheless christian=christian fall=fall
twice=twice appear=appear thing=thing ought=should honourable=honour:m relation=relation observe=observe
proof=proof figure=shape state=state rank=rank able=able if=if heart=heart understand=understand understanding=understanding habit=habit
old=old ancient=ancient count=reckon excellent=excellent lawful=lawful discourse=discourse action=action deliberate=deliberate
demonstration=proof demonstrate=prove grant=grant affirmation=affirm:ev exposition=bac_interpretation book=book
doctrine=doctrine being=be:ev possession=possess:ev
""")
PRON = {
    "i",
    "he",
    "she",
    "it",
    "we",
    "you",
    "they",
    "me",
    "him",
    "her",
    "us",
    "them",
    "this",
    "that",
    "these",
    "those",
    "itself",
    "himself",
    "herself",
    "themselves",
    "oneself",
    "myself",
    "ourselves",
    "yourself",
    "thou",
    "thee",
}


class RegisterBacon(GalileoLexicon):
    def __init__(self):
        self.lang = language()
        self.entries = {}
        self.names = {}
        self.labels = defaultdict(list)
        self.unknown = defaultdict(list)
        self.occupied = {e["form"].casefold() for e in self.lang.lexicon.values()}
        self.index = {}
        self.defs = {}
        for pos in ("noun", "verb", "adj", "adv"):
            folder = ROOT / ".local/semantic-expansion"
            for l in (folder / ("index." + pos)).read_text("ascii").splitlines():
                if l.startswith(" "):
                    continue
                f = l.split()
                if "_" not in f[0]:
                    self.index[f[0], pos] = ("r" if pos == "adv" else pos[0]) + f[-int(f[2])]
            for l in (folder / ("data." + pos)).read_text("ascii").splitlines():
                if l[:1].isdigit():
                    self.defs[("r" if pos == "adv" else pos[0]) + l[:8]] = (
                        l.partition(" | ")[2].partition('; "')[0].strip()
                    )
        self.alias = {}
        for k, e in self.lang.lexicon.items():
            label = self.lang.glosses.get(k, e.get("label", k)).lower()
            if not k.startswith(("math_", "unta_", "reciprocal_")):
                self.labels[label].append(k)
        for k, (roots, label, meaning) in SENSES.items():
            rr = [self.existing(x) or self.labels[x][0] for x in roots.split()]
            form = "".join(self.lang.lexicon[x]["form"] for x in rr)
            self.alias[k] = self.add(
                k,
                form,
                label,
                "modifier"
                if k
                in "political philosophical deficient intellectual formal final positive contemplative cheerful civil sound universal military".split()
                else "verb"
                if k in ("treatment", "fashionform", "marshalorder", "consist", "reduce", "proceeding")
                else "noun",
                meaning,
                rr,
            )
        self.alias.update(
            {
                k: v.replace("_", " ") if v.startswith(("which_", "that_", "it_", "this_")) else v
                for k, v in ALIASES.items()
            }
        )
        for l in table("choices.txt"):
            if not l or l.startswith("#"):
                continue
            x, v = l.split(" | ")
            for w in x.split():
                self.alias[w] = v
        for w in table("names.txt"):
            self.name(w)
        for k, v in pairs(
            "alexander=alexander_conqueror aristotle=aristotle_philosopher plato=hobbes_plato rome=kjv_rome_acts london=london_source caesar=caesar_julius augustus=augustus_caesar cicero=cicero_roman_senator solomon=kjv_solomon"
        ).items():
            if v in self.lang.lexicon:
                self.names[k] = v
        self.lang.glosses["god"] = "God"

    def add(self, slug, form, label, pos, meaning, roots=()):
        key = "bac_" + slug
        if key in self.entries:
            return key
        self.occupied.add(form.casefold())
        e = dict(
            form=form,
            roman=self.lang.reading(form),
            label=label,
            pos=pos,
            meaning=meaning,
            derivationKeys=roots,
            origin="Bacon, The Advancement of Learning · working vocabulary",
        )
        self.lang.lexicon[key] = self.entries[key] = e
        self.lang.glosses[key] = label
        return key

    def name(self, name):
        w = name.lower()
        if w in self.names:
            return self.names[w]
        k = next(
            (
                k
                for k in self.labels[w]
                if self.lang.lexicon[k]["pos"] == "proper" and not k.startswith(("kjv_", "gal_name_"))
            ),
            None,
        )
        if w in ("bacon", "henry", "francis", "gray", "tomes", "james", "job", "solomon", "holborn"):
            k = None
        if k and w in set(
            "adrian antonius cambridge charles chiron claudius elizabeth gaul gregory helena martin metellus titus varro york agrippa arthur castor julius pallas scylla cleon cornelius diomedes gilbert gonzalo hortensius jason lucius magnus marcellus marcus pompey quintus brutus levi philip lysander alexander".split()
        ):
            k = self.add(
                "name_" + simple(w),
                self.lang.lexicon[k]["form"],
                name,
                "proper",
                "Historical name in Bacon, "
                + name
                + ". The inherited spelling is shared with other bearers of the name.",
                [k],
            )
        if not k:
            form = {
                "francis": "fransis",
                "bacon": "bēkon",
                "henry": "henri",
                "tomes": "tōms",
                "holborn": "hōlborn",
                "gray": "grē",
                "james": "jēms",
                "tacitus": "takitus",
                "cato": "kāto",
            }.get(w, simple(w).replace("ph", "f").replace("qu", "kw"))
            if not form:
                raise ValueError(w)
            k = self.add(
                "name_" + simple(w),
                self.slots(form),
                name,
                "proper",
                "Name in the supplied text of Bacon, " + name + ".",
            )
        self.lang.glosses[k] = name
        self.names[w] = k
        return k

    def ok(self, ts):
        return ts and all(t.split(":")[0] in self.lang.lexicon for t in ts.split())

    @lru_cache(None)
    def find(self, w, p):
        if w in self.names:
            return self.names[w]
        x = self.alias.get(w)
        if self.ok(x):
            return x
        if self.existing(w) and self.lang.lexicon[self.existing(w)]["pos"] != "proper":
            return self.existing(w)
        wanted = {
            "VERB": {"v", "verb"},
            "ADJ": {"modifier", "adjective", "adj"},
            "NOUN": {"noun", "n"},
            "ADV": {"adverb", "adv"},
        }.get(p, set())
        words = [k for k in self.labels.get(w, ()) if self.lang.lexicon[k]["pos"] != "proper"]
        if words:
            return next((k for k in words if self.lang.lexicon[k]["pos"] in wanted), words[0])
        if p == "ADV" and w.endswith("ly"):
            for v in (w[:-2], w[:-3] + "y", w[:-2] + "e", w[:-4] if w.endswith("ally") else ""):
                if v and (b := self.find(v, "ADJ")):
                    return b + ":adv"
        return None

    @lru_cache(None)
    def choose(self, w, p, lo):
        kind = {"VERB": "verb", "ADJ": "adj", "ADV": "adv"}.get(p, "noun")
        for x in dict.fromkeys([w, lo]):
            if k := self.find(x, p):
                return k
            if x in self.names:
                return self.names[x]
        for x in dict.fromkeys([w, lo]):
            for q in dict.fromkeys([kind, "noun", "verb", "adj", "adv"]):
                if sid := self.index.get((x, q)):
                    slug = "sense_" + simple(x) + "_" + sid[0] + letters(sid[1:])
                    if "bac_" + slug in self.entries:
                        return "bac_" + slug
                    k = self.add(slug, self.root("bacon " + slug), x, q, self.defs[sid])
                    self.entries[k]["wordnet"] = sid
                    return k
        if w.endswith("s") and (k := self.find(w[:-1], p)):
            return k + ":pl"
        return None

    def resolve(self, w, p, context="", lo=None):
        lo = lo or w
        k = self.choose(w.lower(), p, lo.lower())
        if not k and lo != w and lo in INFLECTIONS:
            k = self.choose(INFLECTIONS[lo], p, lo)
        if not k:
            self.unknown[lo].append(context)
            return "gal_illegibletext"
        return k


INFLECTIONS = pairs(" ".join(table("inflections.txt")))
FORCE = {
    "ought": "should",
    "should": "should",
    "could": "can",
    "can": "can",
    "may": "may",
    "might": "may",
    "would": "cond",
    "will": "fu",
    "shall": "fu",
    "must": "must",
}
BE = set("am is are was were been be being".split())
CONN = set(
    "and or either both neither nor but yet since for because though although that if then until as than which when where while however whether notwithstanding unless whence whereby therefore also wherefore whereas thereby thereby therein thus so only even still why not without with upon against between before by after about above among from of on at in to into unto towards up under through over again what whereof wherein each every own such all no never more most less many some much other very like first second therefore each ever how now then sometimes likewise neither rather too".split()
)
AUX = BE | set("have has had having do does did".split()) | set(FORCE)
NOUNS = pairs(
    """learning=bac_learning knowledge=knowledge faculty=bac_faculty reason=reason judgment=judgment understanding=understanding memory=memory imagination=imagination divinity=bac_divinity invention=bac_invention tradition=bac_tradition study=study experience=experience will=will manner=manner government=political_rule meaning=meaning light=light science=bac_science good=good action=action mind=mind speech=speech art=art philosophy=philosophy_inquiry poesy=bac_poesy discipline=discipline order=order scripture=hobbes_scripture matter=topic_matter number=number_abstract glory=glory nature=nature virtue=virtue cause=cause faith=faith church=church history=history book=book doctrine=doctrine state=state name=name law=law word=word power=power induction=bac_induction use=use work=work sense=sense"""
)


def stem(k):
    return k.partition(":")[0]


def feature(k, *fs):
    if not k:
        return ""
    for f in fs:
        if f and f not in k.split()[-1].split(":")[1:]:
            k += ":" + f
    return k


def parse_records():
    for item in gzip.open(WORK / "syntax.jsonl.gz", "rt", encoding="utf8"):
        yield json.loads(item)


def clip(s, t):
    # Prefer complete clauses. No cut may separate tokens of one expanded source word.
    if len(s) <= 40:
        return [s]
    candidates = []
    for j in range(7, len(s) - 6):
        a, b = s[j - 1][7], s[j][6]
        if a >= b or not t[a:b].isspace():
            continue
        prev = s[j - 1][0]
        next_ = s[j][0].lower()
        if prev in ("(", "[") or next_ in ".,:;])":
            continue
        crossed = sum(
            1
            for k, x in enumerate(s)
            if x[4]
            and x[5] in ("obj", "nsubj", "amod", "det", "case", "aux", "compound", "mark")
            and (x[4] - 1 < j) != (k < j)
        )
        cost = abs(j - min(29, len(s) / 2)) * 0.56 + crossed * 7
        if prev.lower() in set(
            "of the and a an by my in his to about with without from because which your can could may might will shall do or all very must should as both upon that a an unto be he i our their at on by have is has we for this such into any great small other after than these to more less not as its who they it would".split()
        ) or s[j - 1][2] in ("DET", "ADP", "ADJ", "AUX", "CCONJ"):
            cost += 90
        if s[j][5] in ("obj", "iobj") or next_ in (".", ";", ":", ",", ")", "]"):
            cost += 50
        gain = (
            23
            if prev in (".", ":", ";", "?")
            else 14
            if prev == ","
            else 9
            if next_
            in (
                "but",
                "although",
                "and",
                "which",
                "whereas",
                "when",
                "for",
                "that",
                "if",
                "so",
                "because",
                "or",
            )
            else 0
        )
        candidates.append((cost - gain, j))
    if not candidates:
        return [s]
    j = min(candidates)[1]
    return clip(s[:j], t) + clip(s[j:], t)


class Bacon:
    def __init__(self):
        self.reg = RegisterBacon()
        self.lang = self.reg.lang
        self.nums = {}
        self.uses = Counter()
        self.align = defaultdict(list)
        for w, k in pairs(
            "aaron=kjv_aaron daniel=kjv_daniel_captive jacob=kjv_jacob jude=kjv_jude_epistle samuel=kjv_samuel jesus=kjv_jesus_matthew paul=kjv_paul_acts moses=kjv_moses david=kjv_david job=kjv_job_sufferer adam=adam_primordial peter=kjv_peter solomon=kjv_solomon abraham=kjv_abraham isaiah=kjv_isaiah"
        ).items():
            if k in self.lang.lexicon:
                self.reg.names[w] = k
                self.lang.glosses[k] = w.title()

    def number(self, n, kind="cardinal", den=1, mode="words"):
        k = Reading.number(self, n, kind, den, mode)
        if kind in ("ordinal", "cardinal"):
            self.lang.glosses[k] = number_gloss(n, kind == "ordinal", mode)
        elif kind == "fraction" and den == 2:
            self.lang.glosses[k] = "half"
        return k

    def edited(self, v):
        def known(m):
            w = m[0]
            if w in self.reg.names:
                return self.reg.names[w]
            if w.startswith("bac_name_") and w[9:] in self.reg.names:
                return self.reg.names[w[9:]]
            if w in self.lang.lexicon:
                return w
            k = self.reg.resolve(w, "NOUN", "authored " + v)
            return k

        v = re.sub(r"(?<![\w:])[a-z][a-z_]*", known, v)
        return re.sub(
            r"([@#])(\d+)(o?)",
            lambda m: self.number(
                int(m[2]), "ordinal" if m[3] else "cardinal", mode="digits" if m[1] == "#" else "words"
            ),
            v,
        )

    def translate(self, s, n, quoted):
        N = len(s)
        words = [a[0].lower().strip(".") if a[0].strip(".") else "." for a in s]
        keys = [""] * N
        dep = defaultdict(list)
        skips = set()
        tense = {}
        neg = set()
        for i, (w, b, p, tag, h, rel, a, end) in enumerate(s):
            dep[h - 1].append(i)

        def skip(i):
            skips.add(i)

        def near(i):
            return " ".join(words[max(0, i - 8) : i + 9])

        def cop(i):
            return next((c for c in dep[i] if s[c][5] == "cop" and words[c] in BE), i)

        def isverb(i):
            return i >= 0 and (s[i][2] in ("AUX", "VERB") or words[i] in BE)

        for i, (w, b, p, tag, h, rel, a, end) in enumerate(s):
            h -= 1
            lo = words[i]
            if h < 0:
                continue
            host = cop(h)
            if (
                not isverb(host)
                or (n == 213 and words[host] == "wonder")
                or abs(host - i) > 6
                or words[host]
                in ("concerning", "touching", "according", "as", "of", "who", "learning", "will", "knowledge")
            ):
                continue
            if any(
                x in (",", ";", ":", "and", "or", "but", "which", "that")
                for x in words[min(host, i) + 1 : max(host, i)]
            ):
                continue
            if words[host] in (
                PRON
                | CONN
                | {
                    "learning",
                    "science",
                    "faith",
                    "law",
                    "man",
                    "knowledge",
                    "art",
                    "judgment",
                    "understanding",
                    "nature",
                    "good",
                    "wisdom",
                    "poesy",
                    "history",
                    "divinity",
                    "philosophy",
                    "opinion",
                    "religion",
                    "mind",
                    "speech",
                    "matter",
                    "book",
                    "memory",
                    "atheism",
                    "remote",
                    "besides",
                    "hereof",
                    "fourthly",
                    "aloft",
                    "creatures",
                }
            ):
                continue
            if rel.startswith("aux") and lo in AUX and host != i:
                tense.setdefault(host, []).append(i)
                skip(i)
            elif rel == "mark" and lo == "to" and host != i:
                tense.setdefault(host, []).append(i)
                skip(i)
            elif (
                lo in ("not", "n't")
                and rel in ("advmod", "neg")
                and not (
                    i + 1 < N
                    and words[i + 1]
                    in (
                        "only",
                        "so",
                        "merely",
                        "simply",
                        "always",
                        "all",
                        "that",
                        "because",
                        "as",
                        "without",
                        "by",
                        "for",
                    )
                )
            ):
                neg.add(host)
                skip(i)
        for i, (w, b, p, tag, h, rel, a, end) in enumerate(s):
            if i in skips:
                continue
            h -= 1
            lo = words[i]
            lemma = b.lower().strip(".")
            prev = words[i - 1] if i else ""
            nxt = words[i + 1] if i + 1 < N else ""
            ctx = near(i)
            raw = LINES[n][a:end] if not quoted else w

            def resolve(v, kind=p):
                return self.reg.resolve(v, kind, ctx, lo)

            def phrase(count, key):
                keys[i] = key
                for j in range(i + 1, i + count):
                    skip(j)

            if lo in ("the", "a", "an"):
                continue
            if (
                lo == "concerning"
                or lo == "touching"
                and prev not in ("was", "by", "are", "be", "were", "is")
            ):
                keys[i] = "about"
                continue
            if lo == "according" and nxt != "to":
                keys[i] = "by"
                continue
            if lo == "whereas":
                keys[i] = "math_whereas"
                continue
            if lo == "oft":
                keys[i] = "often"
                continue
            if lo == "god":
                keys[i] = "god"
                continue
            if lo == "gods":
                # The transcription lacks possessive apostrophes. Compare "Gods works" with "the heathen Gods".
                keys[i] = (
                    "god:g" if n in (25, 77, 103, 131, 137, 141, 340, 1002) and not quoted else "bac_god:pl"
                )
                continue
            if lo in ("greeks", "athenians", "latins", "hebrews") or (lo == "caesars" and n == 43):
                keys[i] = feature(self.reg.names[lo[:-1]], "pl", "a" if rel == "obj" else "")
                continue
            if lo == "besides":
                keys[i] = "besides"
                continue
            if lo == "pray" and n == 864:
                keys[i] = resolve("prey", "NOUN")
                continue
            if lo == "one" and nxt == "other" and n == 213:
                keys[i] = self.number(1)
                continue
            if lo == "learning":
                keys[i] = "bac_learning" + (":a" if rel == "obj" else "")
                continue
            if lo in (
                "we",
                "you",
                "they",
                "us",
                "he",
                "i",
                "me",
                "him",
                "she",
                "it",
                "who",
                "whom",
                "themselves",
                "himself",
                "herself",
                "itself",
                "oneself",
                "myself",
                "ourselves",
                "thy",
                "thou",
                "thee",
                "yourself",
            ):
                x = resolve(lo)
                if rel == "obj" and ":" not in x:
                    x += ":a"
                elif rel == "iobj":
                    x = stem(x) + ":d"
                keys[i] = x
                continue
            if lo == "agnostic":
                keys[i] = "know:neg"
                continue
            if n == 243 and lo == "25":
                keys[i] = self.number(2500, mode="digits")
                continue
            if n == 243 and lo == "hundred":
                continue
            if n == 700 and lo == "7":
                keys[i] = self.number(7, "ordinal", mode="digits")
                continue
            if lo == "damagedtext" and raw.lower() == "angel•…icall":
                keys[i] = "angel:m"
                continue
            if lo == "our" and nxt == "selves":
                phrase(2, "wepl:refl")
                continue
            if lo == "trium" and nxt == "virs":
                phrase(2, self.number(3) + " rule:ag:pl")
                continue
            if lo == "vouch" and nxt == "safes":
                phrase(2, "grant:pr")
                continue
            if lo == "per" and nxt == "persuasions":
                continue
            if n == 332 and lo == "—imitabile":
                keys[i] = "imitate:psv:can"
                continue
            if n == 332 and lo == "caelum":
                keys[i] = "heaven"
                continue
            if lo in ("'s", "’s"):
                if i and keys[i - 1]:
                    keys[i - 1] = feature(re.sub(":(a|d)$", "", keys[i - 1]), "g")
                continue
            if lo in ("damagedtext", "duplicatepage", "unwrittenscript"):
                keys[i] = "[ " + resolve(lo) + " ]"
                continue
            if not any(c.isalnum() for c in lo):
                if lo in ".,:;?()[]":
                    keys[i] = lo
                elif lo == "!":
                    keys[i] = "."
                elif lo in ("—", "–"):
                    keys[i] = "—"
                else:
                    keys[i] = "".join(x for x in lo if x in ".,:;?()[]")
                continue
            if lo in ("one", "each") and nxt in ("another", "other"):
                phrase(2, "each_other")
                continue
            if lo == "as" and nxt == "well" and words[i + 2 : i + 3] == ["as"]:
                phrase(3, "and also")
                continue
            if lo == "according" and nxt == "to":
                phrase(2, "by")
                continue
            if lo == "in" and nxt == "respect" and words[i + 2 : i + 3] == ["of"]:
                phrase(3, "about")
                continue
            if lo == "natural" and nxt == "history":
                phrase(2, "bac_naturalhistory")
                continue
            if lo == "learned" and nxt in ("man", "men"):
                phrase(
                    2,
                    "bac_learnedman"
                    + (":pl" if nxt == "men" else "")
                    + (":a" if s[i + 1][5] == "obj" else ""),
                )
                continue
            if lo in ("once", "twice", "thrice") and p != "SCONJ":
                keys[i] = self.number({"once": 1, "twice": 2, "thrice": 3}[lo], "times")
                continue
            if lo == "half":
                keys[i] = self.number(1, "fraction", 2)
                continue
            if lo in CARD or lo in ORD or lo.isdigit() or lo in ("hundred", "thousand", "million"):
                if lo == "one" and p == "PRON" and nxt not in ("of", "part", "only", "and") and prev != "the":
                    keys[i] = "one"
                    continue
                ordinal = lo in ORD or (
                    lo.isdigit()
                    and (
                        (lo == "2" and "part of metaphysics" in ctx)
                        or (lo in ("7", "5") and n in (702, 951) and prev in ("the", "."))
                    )
                )
                num = (ORD | CARD | {"hundred": 100, "thousand": 1000, "million": 1000000}).get(
                    lo, int(lo) if lo.isdigit() else None
                )
                if nxt in ("hundred", "thousand") and lo not in ORD:
                    num *= 100 if nxt == "hundred" else 1000
                    skip(i + 1)
                k = self.number(
                    num, "ordinal" if ordinal else "cardinal", mode="digits" if lo.isdigit() else "words"
                )
                keys[i] = feature(k, "m" if ordinal and rel == "amod" else "")
                continue
            if lo in POSSESS:
                keys[i] = POSSESS[lo]
                continue
            if lo == "her":
                keys[i] = "she:g" if rel in ("det", "nmod:poss") or tag == "PRP$" else "she:a"
                continue
            if lo in ("not", "n't"):
                keys[i] = "not"
                continue
            if lo == "that" and rel in ("nsubj", "obj") and h >= 0 and s[h][5] == "acl:relcl":
                keys[i] = "which"
                continue
            if lo in ("more", "less", "most", "least", "better", "best", "worse", "worst"):
                keys[i] = {
                    "better": "more good",
                    "best": "most good",
                    "worse": "more evil",
                    "worst": "most evil",
                }.get(lo, lo)
                continue
            if lo in (
                "as",
                "than",
                "of",
                "or",
                "by",
                "but",
                "to",
                "for",
                "at",
                "and",
                "if",
                "while",
                "that",
                "from",
                "with",
                "not",
                "which",
                "how",
                "what",
                "upon",
                "in",
                "under",
                "no",
                "where",
                "when",
                "there",
                "some",
                "so",
                "very",
                "all",
                "then",
                "every",
            ):
                keys[i] = lo
                continue
            if lo in ("roman", "romans"):
                keys[i] = feature(
                    "bac_roman",
                    "pl" if lo == "romans" else "m" if rel == "amod" else "",
                    "a" if rel == "obj" else "",
                )
                continue
            if lo in self.reg.names:
                keys[i] = feature(
                    self.reg.names[lo], "a" if rel == "obj" else "g" if rel == "nmod:poss" else ""
                )
                continue
            if lo.endswith("s") and lo[:-1] in self.reg.names and lo not in self.reg.names:
                keys[i] = feature(self.reg.names[lo[:-1]], "g")
                continue
            verb = isverb(i)
            if lo in (
                "learning",
                "understanding",
                "being",
                "will",
                "means",
                "mind",
                "work",
                "power",
                "name",
                "study",
                "advance",
                "sense",
                "reason",
                "matter",
                "history",
                "knowledge",
                "act",
                "end",
                "use",
                "light",
                "book",
                "man",
                "art",
                "manner",
                "form",
                "order",
                "rule",
                "cause",
                "subject",
                "experience",
                "labour",
                "love",
                "desire",
                "discipline",
                "state",
                "practice",
                "science",
                "inquiry",
                "judgment",
                "religion",
                "doctrine",
                "government",
                "faith",
                "speech",
                "law",
                "place",
                "world",
            ) and (
                lo
                in (
                    "knowledge",
                    "learning",
                    "art",
                    "history",
                    "judgment",
                    "science",
                    "understanding",
                    "law",
                    "faith",
                    "religion",
                    "book",
                    "man",
                    "matter",
                    "world",
                )
                or prev
                in (
                    "my",
                    "their",
                    "his",
                    "our",
                    "the",
                    "a",
                    "its",
                    "and",
                    "your",
                    "of",
                    "more",
                    "this",
                    "that",
                    "in",
                    "an",
                    "own",
                )
                and lo != "being"
            ):
                verb = False
                lemma = lo
            if (
                lo in CONN
                or lo in PRON
                or lo
                in (
                    "unto",
                    "thereof",
                    "wherewith",
                    "indeed",
                    "too",
                    "just",
                    "again",
                    "wit",
                    "howsoever",
                    "whom",
                    "whose",
                    "whosoever",
                    "whereunto",
                    "who",
                    "necessarily",
                    "seldom",
                )
            ):
                verb = False
                lemma = lo
            if lo in ("has", "had", "have", "did", "does", "do", "having") or lo in BE:
                verb = True
            if lo in BE:
                lemma = "be"
            elif lo in ("have", "has", "had", "having"):
                lemma = "have"
            elif lo in ("does", "did", "do"):
                lemma = "do"
            elif (
                lo
                in (
                    "learned",
                    "afflicted",
                    "blessed",
                    "wicked",
                    "sacred",
                    "divine",
                    "human",
                    "natural",
                    "good",
                    "ill",
                    "false",
                    "ancient",
                    "perfect",
                    "true",
                    "wise",
                    "intellectual",
                    "civil",
                    "general",
                    "particular",
                    "several",
                    "moral",
                    "political",
                )
                and i not in tense
            ):
                verb = False
                lemma = lo
                p = "ADJ"
            elif lo == "men":
                lemma = "man"
                tag = "NNS"
                p = "NOUN"
            elif lo in ("women", "children"):
                lemma = {"women": "woman", "children": "child"}[lo]
                tag = "NNS"
            elif lo in (
                "whereof",
                "thereof",
                "whereunto",
                "whereby",
                "wherein",
                "wherewith",
                "whereupon",
                "likewise",
                "itself",
                "nevertheless",
                "whereas",
                "husband",
                "indeed",
                "herself",
                "myself",
                "themselves",
            ):
                lemma = lo
            elif lo in (
                "sciences",
                "arts",
                "axioms",
                "causes",
                "words",
                "things",
                "parts",
                "times",
                "degrees",
                "cases",
                "kinds",
                "actions",
                "virtues",
                "manners",
                "studies",
                "faculties",
                "works",
                "matters",
                "letters",
                "minds",
                "books",
                "churches",
                "laws",
                "scriptures",
                "names",
                "senses",
                "ends",
                "diseases",
                "states",
                "forms",
                "spirits",
                "observations",
                "arguments",
                "rules",
                "histories",
                "deficiencies",
                "methods",
                "experiments",
                "tables",
                "hands",
                "bodies",
                "examples",
                "writers",
                "teachers",
                "fathers",
                "princes",
                "inventions",
                "kings",
                "philosophers",
                "wits",
                "truths",
                "schools",
                "disciples",
                "precepts",
                "branches",
                "opinions",
                "reasons",
                "principles",
                "duties",
            ):
                lemma = lo[:-3] + "y" if lo.endswith("ies") else lo[:-2] if lo.endswith("ches") else lo[:-1]
                tag = "NNS"
                p = "NOUN"
                verb = False
            if (
                lo
                in (
                    "means",
                    "news",
                    "physics",
                    "metaphysics",
                    "mathematics",
                    "politics",
                    "ethics",
                    "mechanics",
                    "politics",
                    "logic",
                )
                and not verb
            ):
                lemma = lo
                tag = "NN"
            if lo in (
                "chosen",
                "called",
                "said",
                "made",
                "given",
                "taught",
                "known",
                "written",
                "found",
                "seen",
                "thought",
                "brought",
                "taken",
                "done",
                "read",
                "began",
                "went",
                "gave",
                "saw",
                "took",
                "gave",
                "spoke",
                "stood",
                "held",
                "met",
                "grew",
                "knew",
                "came",
                "did",
                "had",
                "fell",
                "led",
                "lay",
                "gave",
                "shown",
                "wrote",
                "meant",
                "sent",
                "told",
                "slept",
                "spake",
                "said",
                "begun",
                "killed",
                "swore",
                "rose",
                "left",
            ):
                if (
                    p in ("VERB", "AUX")
                    or i in tense
                    or lo
                    in (
                        "said",
                        "gave",
                        "told",
                        "wrote",
                        "spoke",
                        "saw",
                        "began",
                        "grew",
                        "knew",
                        "stood",
                        "came",
                        "went",
                    )
                ):
                    verb = True
                    lemma = dict(
                        zip(
                            "chosen called said made given taught known written found seen thought brought taken done read began went gave saw took spoke stood held met grew knew came did had fell led lay shown wrote meant sent told slept spake begun killed swore rose left".split(),
                            "choose call say make give teach know write find see think bring take do read begin go give see take speak stand hold meet grow know come do have fall lead lie show write mean send tell sleep speak begin kill swear rise leave".split(),
                        )
                    ).get(lo, lemma)
            if lo in INFLECTIONS:
                lemma = INFLECTIONS[lo]
                if (
                    lo.endswith("s")
                    and not verb
                    and lo
                    not in (
                        "whereas",
                        "ciceroes",
                        "weakenes",
                        "loosenes",
                        "cleanes",
                        "sharpenes",
                        "afterwardes",
                        "upwardes",
                        "seditiously",
                        "nevertheless",
                    )
                    and lemma != lo
                ):
                    tag = "NNS"
            if lo in (
                "printed",
                "inquired",
                "wrote",
                "spoke",
                "gave",
                "rose",
                "forgot",
                "lay",
                "told",
                "came",
                "fell",
                "taught",
                "answered",
                "forbade",
                "stood",
                "saw",
                "undertook",
                "said",
                "commanded",
                "took",
                "drank",
                "called",
                "commandeth",
            ) and prev not in ("the", "a", "his", "her", "by", "our"):
                verb = True
            if lo in ("being", "having") and i not in tense:
                tag = "VBG"
            if lo in (
                "-men",
                "-heretics",
                "arts-man",
                "-man",
                "-lid",
                "-ruling",
                "-early",
                "-hard",
                "arch-heretics",
                "statesmen",
                "-man",
                "propounders",
                "antiquities",
                "ciceroes",
                "physicians",
                "licence",
                "truth",
                "learning",
                "understanding",
                "divinity",
                "philosophy",
                "human",
                "subject",
                "order",
                "knowledge",
                "mankind",
                "wisdom",
                "king",
                "men",
                "matter",
                "study",
                "judgment",
                "honour",
                "poesy",
                "government",
                "books",
                "divine",
                "scripture",
                "scriptures",
                "axiom",
                "science",
                "church",
                "speech",
                "virtue",
                "heaven",
                "memory",
                "mind",
                "wisdom",
                "school",
                "reason",
                "religion",
                "experience",
                "cause",
                "opinion",
                "further",
                "soul",
                "history",
                "nature",
                "word",
                "words",
                "doctrine",
                "invention",
                "practice",
                "art",
                "works",
                "work",
                "law",
                "way",
                "law",
                "life",
                "will",
                "good",
                "evils",
                "order",
                "think",
                "sense",
                "book",
                "power",
                "wits",
                "faith",
                "man",
                "true",
                "contemplation",
                "right",
                "honour",
                "truth",
                "end",
                "state",
                "day",
                "world",
                "use",
                "thing",
                "time",
                "kingdom",
                "rule",
                "country",
                "wrong",
                "business",
                "question",
                "father",
                "phrase",
                "things",
                "expression",
                "own",
                "name",
                "king",
                "arts",
                "subject",
                "cause",
                "middle",
                "prince",
                "king",
                "ages",
                "knowing",
                "example",
                "days",
                "heart",
                "part",
                "sun",
                "learned",
                "proper",
                "political",
                "personal",
                "conclusion",
            ) and not (
                i in tense
                or i in neg
                or lo in ("think", "knowing")
                or prev == "to"
                and lo
                in (
                    "use",
                    "name",
                    "study",
                    "rule",
                    "work",
                    "cause",
                    "order",
                    "practice",
                    "end",
                    "subject",
                    "further",
                    "reason",
                    "question",
                )
            ):
                verb = False
            if (
                lo in self.reg.alias
                and self.reg.ok(self.reg.alias[lo])
                and lo
                not in (
                    "have",
                    "had",
                    "saw",
                    "were",
                    "being",
                    "men",
                    "divines",
                    "figure",
                    "mean",
                    "work",
                    "state",
                    "light",
                    "cause",
                    "matter",
                    "means",
                    "learned",
                    "use",
                    "book",
                    "learning",
                    "honour",
                    "word",
                    "history",
                    "judgment",
                    "will",
                    "may",
                    "should",
                    "shall",
                    "would",
                    "ought",
                    "could",
                    "might",
                    "power",
                    "one",
                    "not",
                    "do",
                    "have",
                    "be",
                    "can",
                    "natural",
                    "good",
                    "human",
                    "knowledge",
                    "law",
                    "virtue",
                    "they",
                    "him",
                    "her",
                    "it",
                    "we",
                    "he",
                    "their",
                    "i",
                    "speak",
                    "go",
                    "tell",
                )
            ):
                k = self.reg.alias[lo]
            elif raw.lower() == "proficience":
                k = "bac_proficience"
            elif (
                lo in ("learned", "learning")
                and i in tense
                and any(words[j] in ("has", "had", "have", "to", "may") for j in tense[i])
            ):
                k = "learn"
            elif lo == "state" and ("crown" in ctx or "civil" in ctx):
                k = "political_state"
            elif lo == "matter" and ("form" in ctx or "substance" in ctx or "body" in ctx):
                k = "matter"
            elif lo == "will" and not verb:
                k = "will"
            elif not verb and lemma in NOUNS and self.reg.ok(NOUNS[lemma]):
                k = NOUNS[lemma]
            elif lo == "proficience" or raw.lower() == "proficience":
                k = "bac_proficience"
            elif lo == "that":
                k = "that"
            elif lo in (
                "he",
                "we",
                "she",
                "it",
                "them",
                "us",
                "me",
                "i",
                "you",
                "him",
                "who",
                "whose",
                "ourselves",
                "themselves",
                "thy",
                "thou",
                "these",
                "those",
                "this",
                "its",
            ):
                k = resolve(lo)
            elif (
                lo
                in (
                    "speech",
                    "art",
                    "man",
                    "this",
                    "other",
                    "those",
                    "men",
                    "holy",
                    "very",
                    "true",
                    "wise",
                    "king",
                    "mind",
                    "truth",
                    "power",
                    "desire",
                    "understanding",
                    "knowledge",
                    "learned",
                    "time",
                    "place",
                    "own",
                    "good",
                    "only",
                    "whole",
                    "more",
                    "though",
                    "great",
                    "certain",
                    "given",
                    "long",
                    "present",
                    "day",
                    "out",
                    "use",
                    "human",
                    "being",
                    "some",
                    "nature",
                    "general",
                    "little",
                    "any",
                    "opinion",
                    "wise",
                    "part",
                )
                and not verb
            ):
                k = resolve(lemma if lo in ("men", "given") else lo)
            elif lo == "mean" and verb:
                k = "signify"
            elif lo == "means" and not verb:
                k = "means"
            elif lo == "state" and ("crown" in ctx or "civil" in ctx):
                k = "political_state"
            elif lo in ("light", "grave") and ("weight" in ctx or "heavy" in ctx):
                k = "light_weight" if lo == "light" else "heavy"
            elif lo == "figure" and "speech" in ctx:
                k = "rhetorical_figure"
            elif lo == "divines":
                k = "divine_cleric"
            elif lo == "physics":
                k = "hobbes_physics"
            elif lo == "learned":
                k = "learned"
            elif lo in FORCE:
                k = resolve(lo, "AUX")
            elif not lemma:
                k = resolve(lo)
            else:
                k = resolve(lemma, "VERB" if verb else p)
            if lo in ("apothegmes", "apothegms"):
                k = "word"
                tag = "NNS"
                verb = False
            if i in tense or i in neg:
                verb = True
            if (
                not quoted
                and raw.lower().endswith("eth")
                and raw.lower()
                not in (
                    "beneath",
                    "teeth",
                    "elizabeth",
                    "trueth",
                    "twentieth",
                    "thirtieth",
                    "fourtieth",
                    "fiftieth",
                    "seventieth",
                    "eightieth",
                    "ninetieth",
                )
                and n > 13
                and lo.endswith("s")
            ):
                verb = True
                tag = "VBZ"
            if lo == "learned" and i in tense and "have" in [words[j] for j in tense[i]]:
                k = "learn"
            if lo in (
                "seemes",
                "mowes",
                "knowes",
                "leeses",
                "falles",
                "concernes",
                "thinkes",
                "beares",
                "putts",
                "attaines",
                "imposes",
                "mingles",
                "consists",
                "expresses",
            ):
                verb = True
                tag = "VBZ"
            if lo in FORCE and i not in tense and i not in neg:
                verb = False
            if lo == "contrariwise":
                keys[i] = "contrary:adv"
                continue
            if lo in ("apothegmes", "apothegms", "apophthegms"):
                k = "bac_apophthegm"
            if lo == "thought" and verb:
                k = "think"
            if lo in ("censures", "censure", "censured") and verb:
                k = "judge"
            if lo in ("term", "terms", "termed") and verb:
                k = "call"
            if lo in ("handle", "handles", "handled", "handling"):
                k = "bac_treatment"
            if lo == "red" and n in (147, 322, 767):
                k = "read"
            if lo == "affirmed":
                k = "milton_affirm"
            if lo in ("frame", "frames", "framed") and (verb or n in (67, 75, 530)):
                k = "bac_fashionform"
                verb = True
            elif k == "picture_frame":
                k = "milton_frame_n"
            if lo == "marshall":
                k = "bac_military" if n == 899 else "bac_marshalorder"
                verb = n == 927
            if lo in ("sound", "sounds", "sounding") and k.startswith("bac_sound"):
                if n in (141, 850, 929, 976):
                    k = "sound"
                    verb = True
                elif n in (155, 392, 439, 562, 970):
                    k = "musical_sound" if n in (155, 970) else "sound"
                    verb = False
                elif n == 866 and nxt == "fault":
                    k = "find"
                    verb = True
                    tag = "VBD"
                else:
                    verb = False
                    p = "ADJ"
                    tag = "JJ"
            if n == 213 and lo == "wonder":
                verb = False
            if lo in ("hereof", "fourthly", "creatures", "remote", "memory", "atheism", "ever"):
                verb = False
            if lo == "aloft" and n == 864:
                if i >= 2 and words[i - 2 : i] == ["can", "soar"]:
                    keys[i - 2] = ""
                keys[i - 1] = "soar_high:can:pr"
                keys[i] = "high:adv"
                continue
            if verb and k.endswith(":pl"):
                k = k[:-3]
            if lo == "laboured" and verb and i not in tense:
                tag = "VBD"
            fs = []
            if verb:
                aux = [words[j] for j in tense.get(i, ())]
                if (
                    any(s[j][5] == "aux:pass" for j in tense.get(i, ()))
                    or tag == "VBN"
                    and (set(aux) & BE or not aux and rel in ("acl", "amod"))
                ):
                    fs.append("psv")
                if i in neg:
                    fs.append("neg")
                modal = next((FORCE[x] for x in aux if x in FORCE and FORCE[x] not in ("fu", "cond")), "")
                if modal:
                    fs.append(modal)
                if "would" in aux:
                    fs.append("cond")
                past = (
                    lo
                    in (
                        "was",
                        "were",
                        "spoke",
                        "gave",
                        "took",
                        "wrote",
                        "said",
                        "went",
                        "came",
                        "saw",
                        "slept",
                        "stood",
                        "knew",
                        "grew",
                        "met",
                        "did",
                        "began",
                        "told",
                    )
                    or tag == "VBD"
                    or set(aux) & {"was", "were", "did"}
                )
                if "to" in aux:
                    fs.append("inf")
                elif set(aux) & {"has", "had", "have"}:
                    fs.append("pp" if "had" in aux else "perf")
                elif set(aux) & {"shall", "will"}:
                    fs.append("fu")
                elif (lo in ("having", "being") or tag == "VBG") and not aux:
                    fs.append("cv")
                elif tag == "VBN" and not aux and rel in ("acl", "amod"):
                    fs.append("m")
                elif (
                    tag == "VB"
                    and rel == "root"
                    and not aux
                    and not any(s[j][5].startswith("nsubj") for j in dep[i])
                    and (
                        lo
                        in (
                            "see",
                            "consider",
                            "let",
                            "observe",
                            "behold",
                            "mark",
                            "take",
                            "give",
                            "keep",
                            "remember",
                            "seek",
                            "look",
                            "suppose",
                            "hear",
                            "put",
                            "think",
                            "tell",
                            "set",
                            "turn",
                            "go",
                            "say",
                            "compare",
                            "grant",
                            "stand",
                            "leave",
                            "note",
                            "do",
                            "make",
                            "love",
                            "ask",
                        )
                        or quoted
                    )
                ):
                    fs.append("imp")
                else:
                    fs.append("pa" if past else "pr")
            elif lo not in CONN and lo not in PRON and lo not in FORCE:
                if (
                    tag in ("NNS", "NNPS")
                    and lo
                    not in (
                        "like",
                        "light",
                        "this",
                        "worse",
                        "these",
                        "unless",
                        "thus",
                        "as",
                        "his",
                        "its",
                        "whose",
                        "against",
                        "news",
                        "ciceroes",
                        "himself",
                        "first",
                        "you",
                        "subject",
                        "obnoxius",
                        "during",
                        "privative",
                        "whereas",
                        "while",
                        "only",
                        "order",
                    )
                    and not lo
                    in (
                        "means",
                        "learning",
                        "knowledge",
                        "power",
                        "matter",
                        "being",
                        "time",
                        "word",
                        "reason",
                        "truth",
                        "speech",
                        "man",
                        "law",
                        "art",
                        "light",
                        "nature",
                        "experience",
                        "faith",
                        "mind",
                        "book",
                        "doctrine",
                        "wisdom",
                        "government",
                        "logic",
                        "memory",
                        "history",
                        "understanding",
                        "philosophy",
                        "religion",
                        "god",
                        "good",
                        "science",
                        "judgment",
                        "form",
                        "this",
                        "that",
                        "own",
                        "kind",
                        "place",
                        "world",
                        "sense",
                        "state",
                        "use",
                        "will",
                        "cause",
                        "end",
                    )
                ):
                    fs.append("pl")
                if p == "ADJ" and rel in ("amod", "compound"):
                    fs.append("m")
                if (
                    tag in ("JJR", "JJS", "RBR", "RBS")
                    and lemma != lo
                    and lo
                    not in (
                        "others",
                        "former",
                        "latter",
                        "further",
                        "later",
                        "last",
                        "next",
                        "else",
                        "other",
                        "after",
                        "another",
                        "either",
                        "rather",
                        "never",
                        "ever",
                    )
                ):
                    k = ("most " if tag.endswith("S") else "more ") + k
            if (
                (not verb)
                and not set(k.split()[-1].split(":")[1:]) & {"a", "g", "d"}
                and (p in ("PRON", "NOUN", "PROPN") or lo in PRON)
                and lo not in CONN
            ):
                if rel == "obj":
                    fs.append("a")
                elif rel == "iobj":
                    fs.append("d")
            keys[i] = feature(k, *fs)
            if lo != lemma or stem(k) != lo:
                self.uses[lo, k] += 1
        for i, x in enumerate(keys):
            if x and words[i] not in ("the", "a", "an") and x not in ".,:;?()[]":
                self.align[words[i]].append(x)
        return keys

    def order(self, s, keys, part, *, indices=False):
        start = next(i for i, t in enumerate(s) if t is part[0])
        end = start + len(part)
        # Keep marked noun phrases intact. Postpose adpositions, then put a finite head after its local complements.
        dest = {}
        for j in range(start, end):
            w, b, p, tag, h, rel, *_ = s[j]
            h -= 1
            if not keys[j]:
                continue
            if (
                rel == "case"
                and j < h < end
                and p == "ADP"
                and all(
                    s[i][2] not in ("PUNCT", "VERB", "AUX", "CCONJ", "SCONJ") for i in range(j + 1, h + 1)
                )
            ):
                dest[j] = (h, 1)
            if (
                rel == "cop"
                and j < h < end
                and all(
                    s[i][2] not in ("PUNCT", "VERB", "AUX", "CCONJ", "SCONJ") for i in range(j + 1, h + 1)
                )
            ):
                dest[j] = (h, 2)
            if p in ("VERB", "AUX") and rel != "cop" and ":" in keys[j]:
                for i in range(j + 1, end):
                    if s[i][2] in ("PUNCT", "CCONJ", "SCONJ", "VERB", "AUX") or s[i][5] in (
                        "mark",
                        "nsubj",
                        "acl",
                    ):
                        break
                    if s[i][4] == j + 1 and s[i][5] in (
                        "obj",
                        "iobj",
                        "obl",
                        "advmod",
                        "compound:prt",
                        "xcomp",
                    ):
                        dest[j] = (i, 2)
        ids = sorted(range(start, end), key=lambda i: dest.get(i, (i, 0)))
        if indices:
            return ids
        return " ".join(keys[i] for i in ids if keys[i])


def compile_book():
    """Build only the revised edition. The original staging code is archived."""
    from tools.bacon_revision import revise

    return revise()


AUTHORED = defaultdict(list)
for row in table("readings.txt"):
    if row.strip():
        n, last, v = row.split(" | ")
        AUTHORED[int(n)].append(("" if last == "$" else last, v))
if __name__ == "__main__":
    compile_book()
