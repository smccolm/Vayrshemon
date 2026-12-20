"""Chaucer readings. Meanings and new stems remain local to this book."""

from tools.chaucer_tags import mapping
from tools.chaucer_source import *
from tools.translation_policy import folded, check_name
from tools.riemann_language import Register
from tools.unta_language import semantic_key, quantity
from functools import lru_cache

# Middle English senses, including false friends and the register of the fabliaux.
SENSE = mapping("""
say=quoth also=eke to=unto from=fro before=ere,er,afore,aforn between=betwixt
often=oft always=aye,ay truly=certes,soothly,wisly,iwis really=verily immediately=anon,forthwith
since=sith,sithen,sithence because=forasmuch,forwhy therefore=wherefore,forthy
perhaps=peradventure nevertheless=natheless,neverthemo either=outher near=nigh again=eft
soon=eftsoon earlier=erst nothing=nought person=wight people=folk that=thilk same=ilk
lady=dame lord=lording sir=sire,dan look=lo formerly=whilom long-ago=yore
yes=yea nay=nay no-more=nomore never-again=nevermore that-place=thither thence=thenne
everyone=everich-on whoever=whoso whatsoever=whatso otherwise=otherways without=sans
within=inwith everywhere=overall at-once=at-once altogether=everydeal,altogidere,togidere,togider
always=algates willingly=fain glad=lief certain=sicker,siker easy=eath ignorant=lewd
shameful=shameful goodly=goodly glad=jolly lively=lusty bold=hardy
wealth=richesse anger=ire wrathful=wroth sorrowful=woeful saving=save_except
before=ere far=ferren known=couth ignorant=unknowing ignorant=lewd secret=privy
knowledge=science lesson=lore demand=hest oath=troth pleasure=pleasance,disport
mercy=ruth example=ensample judgement=doom judgment=judgement,doom help=succour
nobility=gentilesse nature=kind_nature kind=species desire=covetise greed=avarice
sorrow=wo sorrowful=woful dangers=perils dangerous=perilous proud=proudly
sloth=accidie virginity=maidenhead illness=malady lover=leman household=meinie
complaint=plaint secret=privity face=visage servant=knave house=hostel chamber=chambre
go=wend believe=trow suppose=ween devise=devise think=think hear=hear listen=hearken
name=clepe be-called=hight wait=abide judge=deem befall=betide happen=befall,hap
stop=stint seize=hent dwell=wone strike=smite perceive=espy help=avail avoid=eschew
rob=reave and=ande rise=arise agree=accord,assent disgrace=shend soil=defoul
punish=venge harm=annoy sigh=sike reveal=bewray guide=guy spend=dispend
drown=drench begin=gin inquire=enquire count=reck speak=speak cause=make_caus
cheerful=merry glad=blithe gladness=bliss happiness=weal blessed=blissful
journey=viage reason=skil fear=dread command=commandment joy=joy sorrow=woe
much=mickle,muchel many=fele several=sundry immediately=belive continually=alday
always=evermore first=first hereward=hither once=whilom alas=wellaway,wayloway
holy=holy soul=soul spiritual=ghostly rich=rich lawyer=man-of-law since=syn
marry=wed kill=slay rape=rape fuck=swive arse=arse fart=fart shit=turd
air=air herb=wort greed=covetousness jewel=jewel sin=sin judge=judge
two=tway charity=charity eyes=eyne green=green fight=fight
""")
FIX = mapping("""
abbot=abbotes adam=adames ready=adight before=afore,aforn after=aftir afterward=aftirward all-powerful=almight
belong=alonged together=altogidere,togider,togidere answer=answerest first=arst ask=askeden absolve=assoyled
advancement=avauncement bond=bendes remain=bileved address=bispak boldly=boldelich both=bothen
enjoy=browke care=cared,cark cart=cartes steward=catour cool=colen manner=continaunce
horse=coursers prepare=dighteth dismay=dismaye mournfully=dolfully fear=doutiden,dowt
draw=drewen inquire=enquered errand=erand,erande fathom=fadmen find=fand deceitful=fikil
flesh=fleisch arrow=floon fly=flowe temptation=fonding perish=forfare
perjure=forsworen faith=foy fresh=freisch gallows=gales,galys gentleman=gentilmen guilty=giltif,gultif
strike=girde greet=greteth deceive=gyled help=halp half=halvendel handle=handeled,handelen,handled,handlen
hang=hangen,honged bind=hondfast hope=hopede hire=hure,huyre hasten=hyeden into=intil
lack=lakkest men=leedes loyalty=lewte wicked=lither livery=liverey release=loosed lion=lyoun
strength=mayn bail=maynpris joy=merthes meet=metten gently=mildely earth=molde mouth=mowthe
myself=myselve near=neyh miser=niggoun oak=oken old=older ordain=ordeyne overtake=overtok,overtook
pantry=pantrye play=pleyden prove=preven,proven counsel=reedes rob=reved pity=rewthe saddle=sadeled,sadle
sit=saten peace=saughte woods=schawes cellar=seller sell=sellest shirt=serk servant=servants spend=spended
storehouse=spense spit=spet inquire=spire leap=sprengeth strong=stalworthe start=sterten
motionless=stoonstille strong=strengest destroy=stroye stirrup=styrop young-man=swaynes
speak=talkeden they=thay their=their there=therat think=thinkth within=thrinne tear=toret
blink=twinke unbelt=ungert unlock=unloke,unlokked insult=unsawe shame=vilonye warden=wardeynes
wagon=waynes door=wicket will=wilt wash=wisschen work=worche worse=wurs buy=ybought
break=ybroken lose=ylore drive=ypilt prove=yproved avenge=ywroken make=ywrought
""")
# Short native compounds for recurring people and places. Components identify the
# bearer within this book; they do not assert an etymology of the English name.
NATIVE = dict(
    x.split("=")
    for x in """
chaucer=word.song geoffrey=peace.friend canterbury=holy.gate oxford=river.learn southwark=river.house
tabard=path.house bath=water.town england=west.crown.land england_people=west.crown
arcite=sword.flower palamon=heart.flower theseus=battle.crown emily=morning.rose
hippolyte=horse.lady creon=stone.crown thebes=gate.hill athens=wise.hill
custance=hope.heart alla=white.king donegild=gold.night maurice=sea.child
may=flower.morning january=winter.tree damyan=fire.heart griselda=stone.heart walter=red.crown
jankin=young.book john=good.son johncarpenter=wood.home alison=apple.rose absolon=gold.song
nicholas=star.learn melibee=sweet.house prudence=wise.heart sophie=wise.daughter
chanticleer=morning.song pertelote=red.flower thopas=gold.stone symkyn=stone.hand
aleyn=north.path oswald=old.wood harry=home.lord bailly=house.gate
dorigen=sea.rose arviragus=sea.sword aurelius=gold.light
canace=wind.flower cambuskan=east.crown algarsif=east.star
cecilia=holy.song valerian=white.flower tiburtius=rose.son almachius=red.stone
gamelyn=young.wood ote=oak.friend bounds=field.gate adam=earth.son stewardadam=old.friend
phoebus=sun.song venus=love.star mars=battle.star diana=moon.wood
zephyr=west.wind aries=sheep.star jupiter=sky.crown mercury=wind.star
london=river.crown pluto=dark.crown proserpina=spring.flower
fortune=gold.wind love=love.crown nature=life.mother death=dark.gate
virginius=white.sword virginia=white.rose apius=law.stone
abbey=holy.house jove=sky.crown mary=holy.mother jerusalem=peace.city
placebo=good.word justinus=law.friend
""".split()
)
ALIAS = mapping("""
salomon=solomon marie=mary,mariam julius=iulio alexander=alexandro antiochus=anthiocho
cyprus=cipro spain=ispannie ugolino=hugelino lombardy=lumbardia holofernes=oloferno
balthasar=balthasar nebuchadnezzar=nabugodonosor,nabuchadnezzar zenobia=cenobia
samson=sampson,samson barnabo=bernabo julius=iulio croesus=cresus
pisa=pize melibee=melibeus,melibee jesus=iesu,iesus,jesu john=iohan,johan
chanticleer=chauntecleer damyan=damian chaucer=chaucers canterbury=caunterbury
lucifer=lucifer griselda=grisilde arthur=arthur emily=emelye,emilie tyrus=tyre
paul=paul,poul,paule christ=crist england=engelond augustine=austin
seneca=senek cicero=tullius diana=diane venus=venus
""")
HONORS = {
    "jesus": "kjv_jesus_matthew",
    "christ": "christ",
    "paul": "bac_onym_paul",
    "david": "bac_onym_david",
    "salomon": "bac_onym_solomon",
    "london": "bac_onym_london",
    "england": "bac_onym_england",
    "rome": "bac_onym_rome",
}
CALENDAR = {
    "january": "january_source_month",
    "february": "february_source_month",
    "march": "march_calendar",
    "april": "april_source",
    "may": "may_source",
    "june": "june_source",
    "august": "august_month",
    "december": "december_source",
    "monday": "monday_source",
    "friday": "friday_source",
    "sunday": "sunday_source",
    "saturday": "saturday_source",
}
SPECIAL = {
    "arse": ("pumak", "arse", "Blunt term for the backside in physical comedy."),
    "cunt": ("kräven", "cunt", "Coarse name for the genitals in the pun on queynte."),
    "fart": ("brūf", "fart", "Break wind, or the sound and expulsion itself."),
    "palm-pilgrim": ("palmir", "palm pilgrim", "One who returns from pilgrimage bearing a palm."),
    "court-summoner": ("lamdōv", "summoner", "Officer summoning parties to an ecclesiastical court."),
    "pardoner": ("selvār", "pardoner", "Seller or distributor of ecclesiastical pardons."),
    "clerk-scholar": ("goviren", "scholar", "A clerk as a learned or university man."),
    "reeve": ("mordāl", "reeve", "A manager and overseer of an estate."),
    "franklin": ("jondēr", "franklin", "Free landholder of substance below knightly rank."),
    "manciple": ("sovrin", "manciple", "Purchasing officer for a college or household."),
    "religious-canon": ("prodan", "canon", "Member of a religious chapter."),
    "prioress": ("prodēla", "prioress", "Woman governing a priory."),
    "hawser": ("venoril", "hawser", "Heavy rope for a vessel."),
    "squire-man": ("thalin", "squire", "Young retainer training in arms."),
    "yeoman": ("dorven", "yeoman", "Free serving man, often entrusted with arms or land."),
    "guild": ("dāvel", "guild", "Company united by a craft or trade."),
    "be-called": ("navin", "bear the name", "Have a given name, as distinct from calling aloud."),
    "inn": ("mardāl", "inn", "Lodging house for travellers."),
    "half-way": ("venom", "halfway", "At the midpoint of a course."),
    "heath": ("vesken", "heath", "Open uncultivated ground."),
    "drought": ("zarkem", "drought", "Parched condition of earth after water fails."),
    "shrine": ("prodāl", "shrine", "Place sacred to a saint, visited on pilgrimage."),
    "shoot-sprout": ("yeldin", "shoot", "Tender fresh growth of a plant."),
    "spirit-heart": ("sevarin", "inmost heart", "Heart understood as the seat of desire and impulse."),
    "miller-grain": ("kwerin", "miller", "Person who grinds grain for a toll."),
    "roadstead": ("marin", "roadstead", "Anchorage off a coast."),
    "pepper": ("krasel", "pepper", "Pungent seasoning."),
    "ram-sheep": ("tharol", "ram", "Male sheep."),
    "pilgrim-shower": ("nēval", "rain shower", "Brief fall of rain."),
    "spring-rain": ("yemsin", "sap", "Liquid nourishing growing plants."),
    "fornicate": ("verthim", "fornicate", "Have illicit sexual intercourse."),
    "attend-hearing": ("vethal", "give ear", "Attend closely to the speaker."),
    "bad-omen": ("kerzum", "ill omen", "An evil portent."),
    "wise-manner": ("sekan", "manner", "The way in which something is done."),
    "tale-end": ("tonēm", "epilogue", "Concluding words after a tale."),
    "tale-start": ("tonar", "prologue", "Words introducing a tale."),
    "tale-contents": ("tonel", "contents", "List of the parts of a book."),
    "fraternity": ("brādir", "fraternity", "An association of brethren."),
}


def validkey(x):
    return bool(re.fullmatch("[a-zA-Z_][a-zA-Z_-]*", x))


def slug(s):
    return re.sub("[^a-z_]+", "_", s.lower()).strip("_") or "term"


def idx(n):
    return "".join("abcdefghij"[int(x)] for x in str(n))


class Lex:
    slots = Register.slots
    root = Register.root

    def __init__(self):
        self.lang = pickle.load(open(CACHE / "lang.pkl", "rb"))
        self.d = self.lang.lexicon
        self.labels = defaultdict(list)
        self.lang.glosses["kjv_jesus_matthew"] = "Jesus"
        self.extra = {}
        self.names = {}
        self.nums = {}
        self.taken = set()
        self.occupied = {e["form"].casefold() for e in self.d.values()}
        self.namebylabel = {}
        for k, e in self.d.items():
            if not validkey(k) or k.startswith(("unta_", "reciprocal_", "math_")):
                continue
            label = self.lang.glosses.get(k, e.get("label", k.replace("_", " "))).lower().strip()
            if e["pos"] == "proper":
                if k.startswith("bac_onym_"):
                    self.namebylabel[fold(label)] = k
            else:
                for s in {k, label}:
                    self.labels[s].append(k)
        self.labels.pop("marry", None)
        self.usednames = {}
        self.memo = {}
        self.freq = Counter()

    def add(self, key, form, label, pos, definition, roots=(), **extra):
        assert form and validkey(key), key
        e = dict(
            form=form,
            roman=self.lang.reading(form),
            label=label,
            pos=pos,
            meaning=definition,
            derivationKeys=list(roots),
            origin="Chaucer working vocabulary, 17 December 2026",
            **extra,
        )
        self.lang.glosses[key] = label
        self.d[key] = self.extra[key] = e
        self.occupied.add(form.casefold())
        return key

    def name(self, x, alias):
        x = ALIAS.get(x, x)
        if x == "god":
            return "god"
        if x not in self.names:
            key = HONORS.get(x, self.namebylabel.get(fold(x), ""))
            if key in self.d:
                try:
                    check_name(dict(self.d[key], label=x), [alias])
                except ValueError:
                    key = ""
            if key not in self.d:
                roots = NATIVE.get(x, "").split(".") if x in NATIVE else []
                if x == "marie":
                    roots = ["holy", "mother"]
                if roots and all(z in self.d for z in roots):
                    form = "".join(self.d[z]["form"] for z in roots)
                else:
                    roots = []
                    form = self.root("person or place " + x)
                if (
                    folded(self.lang.reading(form)) in {folded(x), folded(alias)}
                    or form.casefold() in self.taken
                ):
                    roots = []
                    form = self.root("Chaucer referent " + x)
                label = {
                    "stewardadam": "Adam",
                    "johncarpenter": "John",
                    "jove": "Jupiter",
                    "salomon": "Solomon",
                    "marie": "Mary",
                }.get(x, x.title())
                desc = (
                    "Native compound of " + " and ".join(roots)
                    if roots
                    else "New two-syllable name formed in the native phonology"
                )
                key = self.add(
                    "ct_name_" + slug(x),
                    self.lang.maxima(form),
                    label,
                    "proper",
                    label + " in the Canterbury collection. " + desc + ".",
                    roots,
                    derivation=desc,
                    referent=x,
                )
            self.names[x] = key
            self.taken.add(self.d[key]["form"].casefold())
        self.usednames.setdefault(x, set()).add(alias)
        return self.names[x]

    def number(self, n, k="cardinal", den=1, mode="words"):
        key = semantic_key(n, k, den, notation=mode)
        if key not in self.nums:
            q = quantity(n, k, den, notation=mode)
            label = (str(n) if den == 1 else str(n) + "/" + str(den)) + {
                "ordinal": " (ordinal)",
                "times": " times",
                "fold": "-fold",
            }.get(k, "")
            self.d[key] = dict(
                form=q["form"],
                roman=self.lang.reading(q["spokenForm"]),
                pos="numeral",
                meaning=label,
                label=label,
            )
            self.lang.glosses[key] = label
            self.nums[key] = [n, k, den, mode, q["form"]]
        return key

    def choose(self, x, pos="noun", desc=""):
        if x == "marry":
            x = "wed"
        if x == "amen":
            return "amen"
        if x in SPECIAL:
            key = "ct_" + slug(x)
            if key in self.d:
                return key
            roman, label, meaning = SPECIAL[x]
            return self.add(key, self.slots(roman), label, pos, meaning)
        if x in self.labels:
            ks = self.labels[x]
            return next((k for k in ks if k == x), ks[0])
        if (x, pos) in self.memo:
            return self.memo[x, pos]
        if x in ("my", "his", "their", "our", "your", "thy", "her", "its"):
            return {
                "my": "i",
                "his": "he",
                "their": "they",
                "our": "we",
                "your": "you",
                "thy": "thou",
                "her": "she",
                "its": "it",
            }[x] + ":g"
        # Use an established construction when a transparent hyphenated expression is absent.
        bits = x.split("-")
        roots = [self.labels[w][0] for w in bits if w in self.labels]
        if len(roots) != len(bits) or len(bits) == 1:
            roots = []
        form = " ".join(self.d[k]["form"] for k in roots) if roots else self.root("Chaucer " + x + " " + pos)
        label = x.replace("-", " ")
        key = "ct_" + slug(x) + "_" + pos
        if key in self.d:
            key += "_alt"
        self.memo[x, pos] = self.add(key, form, label, pos, desc or (label + " (" + pos + ")"), roots)
        return key

    def used(self, keys):
        return {
            k: dict(
                self.d[k],
                label=self.lang.glosses.get(k, k.replace("_", "-")),
                roman=self.d[k].get("roman") or self.lang.reading(self.d[k]["form"]),
            )
            for k in sorted(keys)
        }
