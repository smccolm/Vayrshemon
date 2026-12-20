"""Lexical readings for Salusbury's astronomy, natural philosophy and speakers."""
from collections import defaultdict
from functools import lru_cache
from difflib import SequenceMatcher
from hashlib import sha256
import json
import re
import unicodedata
from tools.dampier_working import source_language
from tools.galileo_source import BOOK, ROOT, WORK, pairs
from tools.mathematical_register import load_into
from tools.riemann_language import Register
from tools.semantic_neighbours import Words

NAMES = {
    "Salviati":"salviati", "Sagredo":"sagredo", "Simplicius":"simplisius",
    "Galilei":"galilēi", "Copernicus":"kopernikus", "Ptolemy":"ptolemi",
    "Alcinous":"alkinous", "Seneca":"seneka", "Salusbury":"salisberi",
    "Leybourne":"lēborn", "Tycho":"tiko", "Brahe":"brahe", "Kepler":"kepler",
    "Scheiner":"shainer", "Claramontius":"klaramontius", "Hainzelius":"hainzelius",
    "Galileo":"@galileo_milton","Aristotle":"@aristotle_philosopher","Plato":"@hobbes_plato",
    "Pythagoras":"@pythagoras_philosopher", "Tuscany":"@native_place_tuscany",
    "Hagecius":"hagesius","Munocius":"munosius","Ursinus":"ursinus","Buchius":"bukius",
    "Gemma":"gemma","Apian":"apian","Peucerus":"peuserus","Sculerus":"skulerus",
    "Camerarius":"kamerarius","Chiaramonti":"kiaramonti","Reinholdus":"reinholdus",
    "Wurstisen":"vurstisen","Barozzi":"barotsi","Velserus":"velserus","Sagittarius":"sagitarius",
    "Buonarruotti":"buonaroti","Francesco":"franchesko","Giovan":"jovan","Filippo":"filipo",
    "Medici":"medichi","Lincei":"linchei","Cassiopeia":"kasiopeia","Sacrobosco":"sakrobosko",
    "Almagest":"almagest","Wittenberg":"vitenberg","Archimedes":"arkimēdes","Euclid":"euklid",
    "Pisa":"pisa","Sarsi":"sarsi","Saggiatore":"sajatore","Bosphorus":"bosforus",
    "Jupiter":"jupiter","Saturn":"saturn","Mercury":"merkuri","Venus":"venus","Mars":"mars",
    "Gilbert":"gilbert","Borrius":"borius","Christopher":"kristofer","Lorenzo":"lorenzo",
    "Homer":"homer",
}
HISTORICAL_NAMES=set("""Acteon Adriatic Aegean Africa Aleppo Alexander Alexandria America Angelo Apelles Apollonius
Aries Asia Atlantic Bologna Caesar Calabria Cancer Charybdis China Constantinople Crete Cygnus Egypt Euclid
Florence France Gibraltar Gibralter Greece Hector Hellespont India Italy Joachim Joshua Latin Leo Libra London
Lorenzo Luna Malta Marcus Medusa Messina Mexico Muscovy Naples Nero Nicholas Nile Ovid Padua Palestine
Philip Pluto Rome Scipio Scylla Seleucus Sicilia Sicily Socrates Sphinx Syria Taurus Venice Virgil
Hercules Neptune Diana Orion Andalusia Athens Cracow Damascus Danube Euphrates Germany Spain Persia
Argonauts Argo Tyrrhenian Mediterranean Roman Medici Pythagoras Tuscany God Jesus Christ Homer""".lower().split())
NAME_VARIANTS = pairs("""
aristolte=Aristotle aristot=Aristotle arist=Aristotle aristotles=Aristotle ptolemy=Ptolemy
vr sin=Ursinus vrsinus=Ursinus munosius=Munocius buschius=Buchius scheinerus=Scheiner
vurstit(i)us=Wurstisen vurstitius=Wurstisen buonaruotti=Buonarruotti
""".replace("vr sin=Ursinus ",""))
ALIASES = pairs("""
system=boyle_system philosophy=philosophy_inquiry astronomy=hobbes_astronomy astronomer=milton_astronomer
mathematics=hobbes_mathematics intellect=milton_intellect planet=planet_wandering_star
telescope=milton_telescope geometry=hobbes_geometry diurnal=milton_diurnal
latitude=dam_latitude longitude=milton_longitude angle=hobbes_angle diameter=math_diameter
axis=math_axis tide=sea_tide principle=locke_principle phenomenon=appearance
terrestrial=earthly celestial=celestial globe=sphere circumference=math_circumference
philosophical=philosophy_inquiry mathematician=mathematics_number_study:ag
philosophize=philosophy_inquiry translator=translate_tongue:ag translate=translate_tongue
gravity=heaviness gravitation=heaviness grave=heavy superficies=surface
semidiameter=math_radius semidiameters=math_radius subtend=math_subtend
figure=shape heavens=heaven instrument=instrument incorruptible=incorruptible
immobility=stillness moveable=movable immoveable=immovable
tardity=slowness argument=reason demonstration=proof signify=signify
discourse=discourse observation=observation velocity=speed magnitude=size
which=which that=that who=who whom=who whose=whose whosoever=whoever
revolve=turn rotation=turn revolution=revolution circular=round rotations=turn
thy=thou:g thyself=thou:refl thee=thou:a myself=i:refl
we=wepl us=wepl:a me=i:a him=he:a them=they:a
itself=it:refl himself=he:refl herself=she:refl yourselves=you:refl
themselves=they:refl ourselves=wepl:refl shalt=shall shouldst=should
amongst=among whilest=while minde=mind unto=to towards=towards
behold=see hath=have doth=do sayest=say since=since whilst=while
thereof=of_it therein=in_it therewith=with_it whereof=of_which
""")
SPECIAL = {
    "cosmos":("world whole","world","The ordered physical universe as a whole."),
    "worldsystem":("world arrange","world-system","An account of the arrangement and motions of the heavenly bodies."),
    "parallax":("see shift","parallax","Apparent displacement caused by changing the observer's position."),
    "generable":("birth can","generable","Capable of coming into being in Aristotelian natural philosophy."),
    "ingenerable":("birth not can","ungenerable","Incapable of coming into being."),
    "corruptible":("perish can","corruptible","Capable of ceasing to exist or of substantial change."),
    "incorruptible":("perish not can","incorruptible","Incapable of perishing or of substantial change."),
    "peripatetic":("aristotle_philosopher follow","Peripatetic","A follower of Aristotle's school."),
    "copernican":("gal_name_copernicus follow","Copernican","Associated with Copernicus or his world system."),
    "ptolemaic":("gal_name_ptolemy follow","Ptolemaic","Associated with the astronomer Ptolemy or his world system."),
    "aristotelian":("aristotle_philosopher follow","Aristotelian","Belonging to the teaching of Aristotle."),
    "lincean":("gal_name_lincei fellow","Lincean","Member of the Accademia dei Lincei."),
    "annual":("year","annual","Taking place over a year or recurring yearly."),
    "meridian":("noon circle","meridian","Celestial or terrestrial circle through the poles and local zenith."),
    "ecliptic":("sun way","ecliptic","The Sun’s apparent yearly path among the stars."),
    "radius":("half math_diameter","radius","Distance from the centre of a circle or sphere to its boundary."),
    "epicycle":("circle upon circle","epicycle","A circle whose centre travels on a further circle."),
    "pendulum":("hang swing","pendulum","A suspended body swinging about its support."),
    "orbitalpath":("star way","orbit","The path of a celestial body around its centre of motion."),
    "fixedstar":("star fix","fixed star","Star retaining its place in the apparent stellar pattern."),
    "formulaomitted":("reckon mark","[formula in source]","The transcription marks a mathematical expression without supplying its symbols."),
    "untranscribedscript":("write other tongue","[untranscribed script]","The source indicates writing in a non-Latin alphabet."),
    "illegibletext":("write see not can","[illegible]","The supplied transcription marks unreadable writing."),
    "duplicatedpage":("page repeat","[duplicate page]","The source marks a repeated page."),
    "twomissingpages":("page lack","[two pages missing]","The supplied transcription marks a two-page lacuna."),
    "watertub":("water vessel","water tub","The open vessel containing fish and water in the shipboard experiment."),
    "braccio":("arm length measure","braccio","Italian unit of length used in the original calculation, including the Florentine braccio."),
    "figureplate":("engrave figure","engraved plate","A printed leaf bearing engraved scientific figures."),
    "arcminute":("minute angle","arcminute","One sixtieth of a degree of arc."),
    "arcsecond":("minute angle part","arcsecond","One sixtieth of an arcminute."),
    "sorites":("reason chain","sorites","The chained argument named in the printed Greek marginal note."),
    "floodtide":("sea rise","flood tide","The rising or incoming phase of the tide."),
    "ebbtide":("sea ebb","ebb tide","The falling or outgoing phase of the tide."),
    "facsimile":("copy page","facsimile leaf","Leaf number in the supplied illustrated Salusbury volume."),
}
VARIANTS = pairs("""
ptolomaick=ptolemaic ptolomaique=ptolemaic ptolomean=ptolemaic
pythagorians=pythagoreans pythagorick=pythagorean aristotelical=aristotelian
peripateticks=peripatetic peripatetick=peripatetic peripatetics=peripatetic
copernicans=copernican lyncean=lincean primum=first coelo=heaven
phoenomena=phenomenon coelestiall=celestial parall=parallax
chymist=chemist medit(e)rrane=mediterranean mediterrane=mediterranean
stupendious=stupendous dialous=dialogue conceive=conceive
fo(r)aign=foreign foraign=foreign patrociny=patronage mathematicks=mathematics
suns=sun sunne=sun bodys=body cavitys=cavity studys=study thos=those
statua=statue gally=galley bas on=basin late ly=lately
synodick=synodic observator=observer opacous=opaque sisteme=system
projectile=projectile propension=inclination pro jicient=thrower
""".replace("bas on","bason").replace("late ly","lately").replace("pro jicient","projicient"))

def simple(text):
    return re.sub("[^a-z]","",unicodedata.normalize("NFKD",text.lower()).encode("ascii","ignore").decode())

class GalileoLexicon:
    slots = Register.slots
    root = Register.root

    def __init__(self):
        self.lang,*_ = source_language()
        self.rules = load_into(self.lang)
        for book in ("The Wealth of Nations - Four-Column Progressive Edition",
                     "Vayrshemon Thesaurus - Four-Column Progressive Edition"):
            path = ROOT/"Saves"/book/"Working/dictionary-additions.json"
            data=json.loads(path.read_bytes())
            for k,e in data.get("entries",data).items():
                if k not in self.lang.lexicon and e.get("form"):
                    self.lang.lexicon[k] = e
                    self.lang.glosses[k] = e.get("label",k.replace("_"," "))
        self.entries, self.names, self.labels = {}, {}, defaultdict(list)
        self.occupied = {e["form"].casefold() for e in self.lang.lexicon.values()}
        self.wn = Words()
        self.unknown = defaultdict(list)
        self.readings = {}
        if (WORK/"lexical-readings.json").exists():
            self.readings = json.loads((WORK/"lexical-readings.json").read_bytes())
        self.edits={}
        for line in (WORK/"lexical-edits.txt").read_text("utf8").splitlines():
            if line.strip():
                w,r=line.split(" | ")
                for v in w.split(","):self.edits[v]=r
        for k,e in self.lang.lexicon.items():
            label = self.lang.glosses.get(k,e.get("label", k)).lower()
            if e.get("pos") == "proper":
                if label in HISTORICAL_NAMES and not k.startswith(("kjv_", "math_")):
                    self.names.setdefault(label,k)
            elif not k.startswith(("unta_","reciprocal_")):
                self.labels[label].append(k)
        for name, form in NAMES.items():
            self.names[name.lower()] = (form[1:] if form.startswith("@") else
                self.add("name_"+name.lower(), self.slots(form), name, "proper",
                         "Historical name in Salusbury’s Dialogue."))
        for v,n in NAME_VARIANTS.items():
            self.names[v] = self.names[n.lower()]
        for w,(roots,label,meaning) in SPECIAL.items():
            rr = [self.existing(t) or self.labels[t][0] for t in roots.split() if self.existing(t) or t in self.labels]
            form = " ".join(self.lang.lexicon[k]["form"] for k in rr)
            self.add(w,form or self.root(w),label,"noun",meaning,rr)
        self.labels["tuscany"]=["native_place_tuscany"]
        self.lang.glosses["native_place_tuscany"]="Tuscany"

    def add(self,slug,form,label,pos,meaning,roots=()):
        key="gal_"+slug
        if key not in self.entries:
            self.lang.lexicon[key]=self.entries[key]=dict(form=form,roman=self.lang.reading(form),
                label=label,pos=pos,meaning=meaning,derivationKeys=list(roots),origin="Galileo working edition")
            self.lang.glosses[key]=label
            self.occupied.add(form.casefold())
        return key

    def existing(self,w):
        if w in self.lang.lexicon:
            return w
        if "drama_native_"+w in self.lang.lexicon:
            return "drama_native_"+w

    def sign(self,letters):
        values={"c":"si","g":"ji","h":"ēch","j":"jē","k":"kē","l":"el","n":"en","f":"ef","r":"ar",
                "s":"es","v":"vi","w":"dabelu","x":"eks","y":"wai","z":"zed","q":"kiu"}
        forms=[self.lang.lexicon["school_source_letter_"+c]["form"] if "school_source_letter_"+c in self.lang.lexicon
               else self.slots(values.get(c,c)) for c in letters.lower()]
        return self.add("label_"+letters.lower()," ".join(forms),letters,"figure label",
                        "Source letter designation, read in sequence as printed.")

    @lru_cache(None)
    def lookup(self,w,pos):
        w=VARIANTS.get(w,w)
        if w in SPECIAL:
            return "gal_"+w
        alias=ALIASES.get(w)
        if alias:
            if alias in {"of_it","in_it","with_it","of_which"}:
                return alias.replace("_"," ")
            if alias.split(":")[0] in self.lang.lexicon:
                return alias
            if alias in self.labels:
                return self.labels[alias][0]
        key=self.existing(w)
        if key and self.lang.lexicon[key].get("pos")!="proper":
            return key
        candidates=self.labels.get(w,[])
        if candidates:
            kind={"VERB":"verb","ADJ":"modifier","ADV":"adverb","NOUN":"noun"}.get(pos)
            return next((k for k in candidates if self.lang.lexicon[k]["pos"]==kind and not k.startswith("math_")),candidates[0])
        return None

    def resolve(self,w,pos,context):
        w=w.lower().strip(".,:")
        if w in self.edits:
            edit=self.edits[w]
            if edit.startswith("+"):
                name=edit[1:]
                if name.lower() in self.names:return self.names[name.lower()]
                return self.add("name_"+simple(name),self.slots(simple(name)),name,"proper","Historical name in this passage.")
            found=[]
            for v in edit.split():
                lex,sep,features=v.partition(":")
                if lex in self.lang.lexicon:key=lex
                else:key=self.known_form(lex,pos) or self.other(lex,pos,context)
                found.append(key+sep+features)
            return " ".join(found)
        direct=self.known_form(w,pos)
        if direct:return direct
        if w in self.readings:
            reading=self.readings[w].strip().strip(".")
            if reading.lower().startswith("name ") and re.fullmatch(r"[\wÀ-ÿ -]+",reading[5:]) and all(len(v)>0 for v in reading[5:].split()) and pos=="PROPN":
                name=reading[5:].strip()
                form=simple(name)
                if form and max(SequenceMatcher(None,w,simple(t)).ratio() for t in name.split())>=.66:
                    return self.names.get(name.lower()) or self.add("name_"+form,self.slots(form),name,"proper","Named referent in the supplied passage.")
            reading=reading.lower()
            if reading != w:
                if reading in self.edits:
                    return self.resolve(reading,pos,context)
                found=[self.known_form(piece,"NOUN" if j else pos) for j,piece in enumerate(reading.split())]
                if found and all(found):
                    return " ".join(found)
                if reading.isalpha() and reading not in {"unknown","unclear","unreadable"}:
                    w=reading
        direct=self.lookup(w,pos)
        if direct:
            return direct
        if w in self.names:
            return self.names[w]
        return self.other(w,pos,context)

    @lru_cache(None)
    def known_form(self,w,pos):
        direct=self.lookup(w,pos)
        if direct:return direct
        if w in self.names:return self.names[w]
        variants=[]
        if w.endswith("ies"):variants.append(w[:-3]+"y")
        if w.endswith("s") and not w.endswith(("us","ss","is")):variants.extend([w[:-1],w[:-2] if w.endswith("es") else ""])
        if w.endswith("ing"):variants.extend([w[:-3],w[:-3]+"e",w[:-4] if w[-5:-4]==w[-4:-3] else ""])
        if w.endswith(("ed","er","est")):
            length=3 if w.endswith("est") else 2
            base=w[:-length];variants.extend([base,base+"e",base[:-1]+"y" if base.endswith("i") else ""])
        return next((k for v in variants if len(v)>1 and (k:=self.lookup(v,pos))),None)

    def other(self,w,pos,context):
        kind={"VERB":"verb","ADJ":"adj","ADV":"adv"}.get(pos,"noun")
        options=self.wn.index.get((w,kind),[])
        options=options or next((self.wn.index[w,p] for p in ("noun","verb","adj","adv") if (w,p) in self.wn.index),[])
        if options:
            words=set(re.findall("[a-z]+",context.lower()))-{"the","with","this","that","from","which","their","have","they","them","what","into","shall","would","upon","more","there","being","these","such","than"}
            sid=max(enumerate(options),key=lambda item: len({t for t in words & self.wn.synsets[item[1]][3] if len(t)>3})*.7-min(item[0],9)*.8)[1]
            for synonym in self.wn.synsets[sid][1]:
                if synonym!=w and (key:=self.lookup(synonym, pos)):
                    return key
            slug="sense_"+simple(w)+"_"+sid[0]+"".join("abcdefghij"[int(c)] for c in sid[1:])
            if "gal_"+slug not in self.entries:
                definition=self.definitions[sid]
                self.add(slug,self.root("galileo "+slug),w,kind,definition)
            return "gal_"+slug
        self.unknown[w].append(context[:340])
        slug="reading_"+simple(w)+"_"+''.join(chr(97+v%26) for v in sha256(w.encode()).digest()[:4])
        return self.add(slug,self.root("galileo "+w),w or "[damaged type]",kind,
                        "Provisional reading of the source form “"+w+"”.")

    @property
    @lru_cache(None)
    def definitions(self):
        result={}
        for tag in ("noun","verb","adj","adv"):
            for line in (ROOT/".local/semantic-expansion"/("data."+tag)).read_text("ascii").splitlines():
                if line[:1].isdigit():
                    result[tag[0]+line[:8]]=line.partition(" | ")[2].partition('; "')[0]
        return result
