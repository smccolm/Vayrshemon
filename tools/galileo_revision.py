"""Compile editorial readings using source-linked senses and the established morphology."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
import re
import unicodedata

from tools.galileo_review import ARCHIVE, CACHE, ROOT, TOKEN, database, digest, known, load, material
from tools.galileo_sense_review import evidence, lexical_input
from tools.galileo_source import WORK, inventory
from tools.galileo_working import Reading, save


def plain(s):
    return re.sub(r"[^a-z]+","_",unicodedata.normalize("NFKD",s.casefold()).encode("ascii","ignore").decode()).strip("_")


def letters(s):
    return "".join(chr(97+int(c,16)) for c in sha256(s.encode()).hexdigest()[:9])


def table(name):
    return [line.split("\t") for line in (ROOT/"tools"/name).read_text("utf8").splitlines() if line.strip()]


def relevant(s):
    return set(re.findall(r"[a-z]{3,}",s.lower()))-set("the and may that this form used also with which its for from being something someone having".split())


ALIASES = {
    "centre":"centre","center":"centre","this":"this","its":"it:g","his":"he:g","him":"he:a",
    "ourselves":"wepl:refl","themselves":"they:refl","myself":"i:refl","itself":"it:refl",
    "himself":"he:refl","yourself":"you:refl","their":"they:g","my":"i:g","our":"wepl:g",
    "we":"wepl","us":"wepl:a","they":"they","me":"i:a","you":"you","your":"you:g",
    "thesis":"gal_phy_dispute_position","proponent":"gal_phy_proponent","newness":"new:ev","novelty":"new:ev",
    "interesting":"interest_attention:m","concede":"grant","concerning":"about","consequently":"therefore",
    "naturally":"gal_phy_intrinsic","distinguished":"eminent","nerve":"milton_nerve","mathematician":"mathematics_number_study:ag",
    "original":"first:m","oversight":"mistake","reciprocal":"back forth","rest_content":"satisfied:m be",
    "times":"time:pl","set_forth":"present_offer","serene":"gal_phy_serene","change_place":"move",
    "diameter":"gal_phy_diameter","axis":"gal_phy_axial_line","solar_disk":"gal_phy_apparent_disk",
    "lunar_disk":"gal_phy_apparent_disk","visible_disk":"gal_phy_apparent_disk","oscillation":"gal_phy_oscillation",
    "inclined_plane":"gal_phy_tilted plane_surface","motion_of_rotation":"gal_phy_rotation",
    "rotational_axis":"gal_phy_axial_line","axis_of_rotation":"gal_phy_axial_line","rotation_axis":"gal_phy_axial_line",
    "rest_in_place":"gal_phy_stillness","straight_line":"straight:m line","right_angle":"hobbes_right_angle",
    "inclined":"gal_phy_tilted","north":"north","south":"south","east":"east","west":"west",
    "sky":"sky","divine":"divine","devoted":"devote:psv","equinox":"equinox_equal_night",
    "allege":"put_forward","concession":"grant:ev","gondola":"gondola_boat","academic":"gal_phy_academician",
    "university":"gal_phy_university","argument":"gal_phy_argument","curvature":"curve:ev",
    "satisfied":"satisfy:psv","inquiry":"investigate:ev","dispute":"debate","oblige":"owe:caus",
    "naturally_luminous":"gal_phy_luminous","half_diameter":"gal_radius","semidiameter":"gal_radius",
    "astronomical_body":"celestial:m body","physical_body":"body","physical":"gal_phy_corporeal",
    "poorly":"badly","modern":"gal_phy_present_age","fiery":"fire:m","nobody":"no person",
    "gal_sense_landgrave_nbacefacj":"gal_review_landgrave",
}

EXTRA = [
    ("university","university","noun","An institution of higher learning, including the University of Pisa.","learn high school"),
    ("serene","Serene","modifier","A formal title of princely dignity in the dedication to the Grand Duke.","high dignity"),
    ("academician","Academician","noun","The member of the academy to whom the speakers attribute the new science of motion.","learn assembly fellow"),
    ("region","region of space","noun","A place or region, as distinguished from the act of placing something.","space part"),
    ("renewal","newness","noun","The quality of an idea or discovery that is new to the hearer.","new quality"),
    ("equilibrium","equilibrium","noun","A balance in which opposing tendencies counteract each other.","weight balance"),
    ("thesis_defend","maintain a thesis","verb","To uphold a proposition in a discussion or answer objections to it.","opinion hold firm"),
    ("dissent","dissent","verb","To disagree with another speaker or with a stated doctrine.","opinion differ"),
    ("pose","put forward","verb","To submit an argument, conjecture or question for consideration.","before other present"),
    ("interesting","of interest","modifier","Worthy of attention through its subject or its ingenuity.","attention draw"),
    ("ordinary_fellow","gentleman","noun","A gentleman identified by social standing in the historical title or conversation.","person rank"),
    ("physical_plane","plane","noun","A flat surface, level or inclined, whether imagined or material.","flat surface"),
    ("eastward","eastward","adverb","In the direction of the east.","east toward"),
    ("zodiac_capricorn","Capricorn","proper","The zodiacal sign or constellation of the Goat.","goat star"),
    ("zodiac_cancer","Cancer","proper","The zodiacal sign or constellation of the Crab.","crab star"),
    ("plane_perpendicular","perpendicularity","noun","The meeting of two directions at a right angle.","right angle relation"),
    ("heavens","physical heavens","noun","The sky and the celestial region under discussion in astronomy.","star sky region"),
    ("planet_earth","planet Earth","proper","The terrestrial globe considered as a whole in the comparison of the two world systems.","earth sphere"),
    ("earth_element","element earth","noun","Earth as the heavy, dry element of the traditional physical account.","earth nature substance"),
    ("acute_angle","acute","modifier","Of an angle smaller than a right angle.","angle narrow"),
    ("anaphor","one of the stated kind","pronoun","A thing already identifiable from a preceding noun, as in 'the larger one'.","that thing"),
    ("affection","affection of a body","noun","A condition, property or change attributed to a physical thing.","body state"),
    ("path","path of motion","noun","The course taken by a moving thing through a given space.","move way"),
    ("consent","incline to grant","verb","To allow a premise or concede a point to an interlocutor.","allow reason"),
    ("content","rest content","verb","To accept a conclusion as sufficient and leave the matter there.","accept rest"),
    ("physical_change","mutation","noun","A change in the state, appearance or properties of the thing discussed.","state change"),
    ("station","planetary station","noun","An apparent pause of a planet against the fixed stars before its direction changes.","planet appear stillness"),
    ("participation","participation in motion","noun","Sharing the motion of something that carries the object along.","share motion"),
    ("astronomical_facility","ease of calculation","noun","The convenience with which an astronomical computation or explanation can be carried out.","reckon easy"),
    ("oversight","oversight","noun","Something that someone has overlooked or failed to consider.","mind miss"),
    ("right_side","right-hand side","noun","The lateral direction opposite a person's left, or its counterpart in a figure.","hand side"),
    ("keen","acute in judgment","modifier","Perceptive and quick to discern the force of a distinction.","mind sharp"),
    ("tip","tip","noun","The narrow or projecting extremity of an object.","end narrow"),
    ("kindly","benevolent","modifier","Kindly in disposition towards a person.","good will"),
]

ALIASES.update(newness="gal_phy_renewal",novelty="gal_phy_renewal",interesting="gal_phy_interesting",
               set_forth="gal_phy_pose",put_forward="gal_phy_pose",allege="gal_phy_pose",dissent="gal_phy_dissent",
               plane_surface="gal_phy_physical_plane")
ALIASES.update(rest_content="gal_phy_content",oversight="gal_phy_oversight",concede="gal_phy_consent",
               right_hand_side="right_hand",reason_through="reason:ev make",darken="dark:caus",
               idea="milton_idea",undergo="experience",unclear="clear:neg",kindly="kind_hearted",
               curious="curiosity have",evident="clear",ratio="math_ratio")
ALIASES.update(right_hand_side="gal_phy_right_side",kindly="gal_phy_kindly",keen="gal_phy_keen",tip="gal_phy_tip",
               forced="force:psv",original="source",faculty="ability",during="in",turn_out="happen")
ALIASES.update(admission="acknowledge:ev",author="gal_phy_writer",incline="gal_phy_tilt",
               treat="gal_phy_handle_subject",resembling="gal_phy_similar",physical_principle="gal_phy_active_principle")
ALIASES.update(devoted="devoted",maintain="gal_phy_thesis_defend",sound_teaching="gal_phy_sound_teaching",
               cited_authority="gal_phy_cited_authority",mental_exercise="gal_phy_exercise_mind")
ALIASES.update(ponder="meditate",discussion="discourse",viewpoint="gal_phy_viewpoint",
               commonly="gal_phy_ordinary_usage",immobility="gal_phy_stillness",
               rigorously="exact:adv",teacher="teach:ag",reasonable="gal_phy_consistent_reason",
               discerning="gal_phy_keen",elevation="gal_phy_angular_altitude",boundless="limit:neg",
               shorter="more short",heated="hot",disposed="inclination have",
               terrestrial="gal_phy_planet_earth:g",corresponding="correspond:m")
ALIASES.update(accidental_property="boyle_accident",suspended="hang:psv",species="gal_phy_specific_kind",
               spiral="gal_phy_spiral_curve",deem="judge",deflect="turn",disentangle="solve")
ALIASES.update(health_giving="gal_phy_salutary",alps_beyond="gal_phy_transalpine",
               make_known="know:caus",prove_to_be="be",speakers="speak:ag:pl",adviser="advise:ag",
               prelate="gal_phy_prelate",clip="cut",arms="weapon:pl",censure="gal_phy_official_judgment")
ALIASES.update(conjunction="gal_phy_alignment",celestial_limb="gal_phy_celestial_limb",
               eclipse_event="gal_phy_eclipse_event",observing_site="gal_phy_observing_site")
ALIASES.update(alphabet="gal_phy_alphabet",founder="gal_phy_found_discipline:ag",inventor="gal_phy_invent:ag",
               by_a_straight_path="straight:m path by",beside="gal_phy_beside",
               physical_depth="gal_phy_physical_depth",primary_light="gal_phy_primary_light",
               supporter="support:ag",brighter="more bright",smaller="more small",
               in_its_nature="gal_phy_intrinsic",impart="give",linguistic_translation="translate_tongue:ev")
ALIASES.update(perfectly="perfect:adv",probability="likelihood",universal="general",totality="whole:ev",
               wholeness="whole:ev",nearness="near:ev",absolutely="gal_phy_without_qualification",
               boundless="boundary:neg",uniformity="gal_phy_unvarying:ev",fiery="fire:m",
               curvature="bend:ev",generate="gal_phy_engender",entire="whole",rapid="swift",
               principally="gal_phy_chiefly",motionless="gal_phy_at_rest",demonstrative="gal_phy_demonstrative_method",
               occurrence="event",equality="equal:ev")
ALIASES.update(occur="happen",exist="be",illuminate="gal_phy_light_surface",oscillate="gal_phy_rock_back_forth",
               upward="up",downward="down",vertically="gal_phy_vertical:adv",constantly="always",
               wholly_other="whole:adv different")

FIXED = {
    "gal_sense_profundity_nafjcgdfi":"gal_phy_physical_depth","gal_sense_reflex_naaigdfbd":"gal_phy_reflect_light:psv:m",
    "gal_sense_pendulous_aabcdieig":"hang:psv:m","gal_sense_complacency_nahfdbhbd":"gal_phy_wish_to_please",
    "gal_sense_depose_vaceafcfc":"gal_phy_lay_aside",
    "kjv_senate_acts":"gal_phy_senate",
    "gal_sense_aire_najbjbhah":"air","gal_sense_interne_nbacbbcad":"inner",
    "gal_sense_assur_naijbjceb":"assure","gal_sense_lyon_naijdggeh":"lion",
    "gal_sense_denomination_naibeghic":"name:ev","gal_sense_adhesion_nbecagcce":"gal_phy_adhesion",
    "gal_sense_palette_nafbcidha":"gal_phy_paint_palette","gal_sense_affinity_nbbecghhi":"likeness",
    "gal_sense_orb_nafdbgacf":"gal_phy_annual_orb","gal_sense_depression_nbeeaebga":"gal_phy_stellar_depression",
    "gal_sense_impetuosity_naeggchda":"gal_phy_impetus","gal_sense_curry_vacbjcccf":"traverse",
    "gal_sense_election_naabibhib":"choice","gal_sense_allegation_nahcdgahh":"gal_phy_point_in_dispute",
    "gal_sense_perspicacity_nafgcbedj":"insight","gal_sense_fiery_aabceijfi":"fire:m","gal_sense_fiery_aabhcgcdf":"fire:m",
    "gal_sense_conclusive_aaaffacic":"gal_phy_conclusive_argument",
    "gal_sense_irradiation_nbefhhhfd":"gal_phy_optical_irradiation",
    "gal_sense_flux_nbfchibdc":"gal_floodtide","gal_sense_flexure_nbeadfjaj":"gal_phy_flexure",
    "gal_sense_peradventure_nafgjjgaa":"perhaps","gal_sense_conserve_vacgicfgh":"preserve",
    "gal_sense_modern_aabfdfhaj":"gal_phy_present_age","gal_sense_modern_nbadcgffb":"gal_phy_present_age writer",
    "gal_sense_precedent_naficbeig":"precede:m","gal_sense_precedent_aaabcgejh":"precede:m",
    "gal_sense_indifferently_aaadhcdcc":"without distinction","gal_sense_progressive_aabihgaag":"forward",
    "gal_sense_annex_vaccbfdff":"join","gal_sense_inconvenience_nbeeegihi":"difficulty",
    "gal_sense_landgrave_nbacefacj":"gal_review_landgrave",
    "giddy_haste":"gal_phy_rotation","gal_sense_reciprocation_nabcdgaej":"gal_phy_oscillation","dam_drift":"gal_phy_impetus",
    "gal_sense_figuration_naaijjjch":"shape",
    "kjv_sole":"only","kjv_quiver":"gal_phy_oscillation","math_downward":"down","math_upward":"up",
    "math_diameter":"gal_phy_diameter","math_axis":"gal_phy_axial_line","math_naturally":"gal_phy_intrinsic",
    "math_density":"gal_phy_physical_density","math_principally":"gal_phy_chiefly","math_involution":"share:ev",
    "math_repulsion":"resistance","math_integral":"whole","math_entire":"whole","math_tangent":"gal_phy_tangent",
    "math_vertical":"gal_phy_vertical","math_horizontal":"gal_phy_horizontal","math_perpendicularity":"gal_phy_plane_perpendicular",
    "math_sort":"kind","math_variation":"gal_phy_physical_change","math_accordingly":"therefore",
    "gal_sense_passe_aaajhebfj":"pass","gal_sense_discus_nahehacif":"gal_phy_apparent_disk",
    "gal_sense_lucid_aaaecjdff":"gal_phy_luminous","gal_sense_corruption_naeifdjei":"gal_phy_corruption",
    "gal_sense_recession_nbeabddgi":"gal_phy_recession","gal_sense_accession_nbdeceehh":"gal_phy_approach",
    "gal_sense_facility_naddbfacd":"ease","gal_sense_cadent_aacabjgdf":"gal_phy_cadent",
    "gal_sense_mundane_aabghecec":"gal_phy_mundane","gal_sense_rug_naebbiacb":"rough",
    "gal_sense_intern_nbacbbcad":"inner","gal_sense_circulation_nagcfddhb":"gal_phy_revolution",
    "kjv_oversight":"gal_phy_oversight",
    "kjv_firmament":"gal_phy_stellar_firmament","math_dense":"gal_phy_dense_material",
    "gal_sense_demonstrative_aaahcacjg":"gal_phy_demonstrative_method",
    "gal_sense_demonstratively_aaadcgjgi":"gal_phy_demonstrative_method:adv",
}
# In this source the marked witnesses are uniformly optical, astronomical,
# linguistic or mechanical. Other editions retain their own uses of these keys.
MISREAD_IN_GALILEO={"milton_idiot","gal_sense_verst_nbdgfchjj","gal_sense_eb_nbdgdbbje",
    "gal_sense_v_nbdgedchg","gal_sense_g_nbdhcdhbc","gal_sense_scilla_nbcegbegg",
    "gal_sense_aristarchus_nbaicbigh","leo_pontiff","gal_sense_sextant_nbdgbcffa",
    "verse_metre","gal_sense_a_nbdgfiach","legal_extent","gal_sense_dimmer_nadbjjeii"}
IDIOMS = [
    (r"grasse?[- ]hopper","gal_phy_grasshopper"),
    (r"ex professo","expressly"),(r"ex rerum natura","nature of thing:pl from"),
    (r"ex suppositione","supposition from"),(r"dis-ingage","free"),(r"dis-appeareth","appear:neg:pr"),
    (r"dis-intangle","untangle"),
    (r"secondary light","gal_phy_secondary_light"),
    (r"point blan[ck]+","level:adv"),
    (r"to[ -]day","today"),(r"to[ -]morrow","tomorrow"),(r"in fine","finally"),
    (r"to wit","namely"),(r"that is to say","that be:pr"),(r"as much as to say","same as say:inf"),
    (r"in regard (?:that|of)","because"),(r"by reason of","because of"),(r"by no means","in no way"),
    (r"for the most part","usually"),(r"without (?:all |any )?doubt","without doubt"),
    (r"on the other (?:side|hand)","other side on"),(r"to and fro","back and forth"),
    (r"as it were","as if"),(r"in other words","other word:pl in"),
    (r"according to","kjv_according"),(r"as for example","for example"),
    (r"upon the whole (?:matter|businesse)","whole matter consider:cv"),
    (r"out of question","beyond doubt"),(r"for the time being","now"),
    (r"ad unguem","exact:adv"),(r"ad medium","centre toward"),
    (r"ad pleniorem scientiam","more complete:m knowledge for"),(r"de coelo","heaven about"),
    (r"i\.\s*e\.","that be:pr"),(r"v\.\s*gr?\.","for example"),
    (r"verb\.\s*grat\.","for example"),
]


class Editor:
    def __init__(self):
        self.reader=Reading()
        self.reg=self.reader.reg
        self.lang=self.reader.lang
        self.units,self.old=material()
        self.lang.lexicon.update(self.old)
        self.lang.glosses.update({k:v["label"] for k,v in self.old.items()})
        self.reg.occupied.update(e["form"].casefold() for e in self.lang.lexicon.values())
        self.reader.nums.update(load(ARCHIVE/"Working/unta-readings.json"))
        self.entries={}
        self.missing=Counter()
        self.trace=load(CACHE/"source-slot-witnesses.json.gz")
        self.source={r["line"]:r["source"] for r in inventory()}
        self.bylabel=defaultdict(list)
        for k,e in self.lang.lexicon.items():
            label=self.lang.glosses.get(k,e.get("label",k))
            self.bylabel[plain(label)].append(k)
        witnesses={u["id"] for u in self.units}
        for short,uid,definition in table("galileo_named_referents.tsv"):
            key="gal_name_"+short
            previous=self.old[key]
            assert uid in witnesses and previous["pos"]=="proper"
            self.lang.lexicon[key]={**previous,"meaning":definition,"exampleSource":uid,
                                    "previousMeanings":[previous["meaning"]]}
        self.add("gal_review_name_vitellion","Vitellion","proper",
                 "An authority cited by name between Cleomedes and Macrobius in the reported argument.",
                 form=self.reg.slots("vitellion"))
        self.add("gal_review_simplicius_commentator","Simplicius the commentator","proper",
                 "The author of commentaries admired by the Peripatetic speaker who bears his name.",
                 form=self.old["gal_name_simplicius"]["form"])
        self.add("gal_review_charles_wain","Charles’s Wain","proper",
                 "The named group of stars from which the speaker chooses one to watch at its meridian passage.",
                 form=self.old["gal_name_charles"]["form"]+" "+self.old["gal_sense_wain_nbbdhacab"]["form"])
        self.add("gal_review_contestare","contestare","noun",
                 "The source word that the note says has been mistranslated in the Latin version.",
                 form=self.reg.slots("contestare"))
        self.add("gal_review_contentare","contentare","noun",
                 "The word which the translator’s note identifies as the mistaken rendering of contestare.",
                 form=self.reg.slots("contentare"))
        self.add("gal_review_aristarchus","Aristarchus","proper",
                 "The astronomer whose moving-Earth opinion is named beside that of Copernicus.",
                 form=self.reg.slots("aristarchus"))
        self.add("gal_review_restino_indietro","restino indietro","noun",
                 "The quoted Italian expression for lagging behind, explained by Salusbury through a bowling comparison.",
                 form=self.reg.slots("restino")+" "+self.reg.slots("indietro"))
        self.add("gal_review_scipio_claramontius","Scipio Claramontius","proper",
                 "The writer named by Salusbury in the margin beside the argument about the stars.",
                 form=self.reg.slots("scipio")+" "+self.old["gal_name_claramontius"]["form"])
        self.add("gal_review_mill_grain","Mill","noun",
                 "The alternate name printed for the grain called Mylet in the comparison of angular measures.",
                 form=self.reg.slots("mill"))
        self.add("gal_review_spelloncola","Spelloncola","noun",
                 "The small fish named in the margin to exemplify the least of fishes in a comparison of size.",
                 form=self.reg.slots("spelloncola"))
        self.add("gal_review_landgrave","the Landgrave","proper",
                 "The Landgrave of Hassia, whose observations of the new star are compared with those of Tycho and others.",
                 form=self.reg.slots("landgrave"))
        for key,label,definition in [
                ("vertigine","Vertigine","The Italian word for the turning or reeling that carries the object in this passage."),
                ("villa_delle_selve","La mia villa delle Selve","The quoted Italian designation for the country seat where the speaker observed a sunspot.")]:
            self.add("gal_review_"+key,label,"noun",definition,
                     form=" ".join(self.reg.slots(w.lower()) for w in label.split()))
        for name,label,meaning in (
            ("america","America","The named region compared with other countries and with the far greater distance of the Moon."),
            ("progymnasma","Progymnasma","The title given for Tycho’s work in the citation to page 684 concerning Rothmannus."),
            ("euripus","Euripus","The strait adjoining Negropont in the passage about its changing currents."),
            ("lunar_dragon","lunar Dragon","The Dragon of the Moon's path, whose greatest latitudes the speaker places on either side of the ecliptic."),
            ("pietra_serena","Pietra Serena","The stone compared with jasper and named again alongside chalcedony in the account of Gilbert."),
            ("scylla","Scylla","The coastal hazard paired with Carybdis in the account of currents through the Strait of Messina."),
            ("carybdis","Carybdis","The coastal hazard paired with Scylla in the account of currents through the Strait of Messina.")):
            if name=="lunar_dragon":
                form=self.lang.lexicon["moon"]["form"]+" "+self.lang.lexicon["dragon"]["form"]
            elif name=="pietra_serena":
                form=self.reg.slots("pietra")+" "+self.reg.slots("serena")
            else:
                form=self.reg.slots(name)
            self.add("gal_review_"+name,label,"proper",meaning,form=form)
        for form,meaning in (
                ("tempestata","The word cited in Salusbury’s heraldic sense of a surface studded with small spots."),
                ("tempestato","The word that Salusbury says the translator mistook for tempestata."),
                ("tempestata si muove","The Italian wording quoted for the motion of each layer studded with spots."),
                ("incitata movetur","The Latin wording criticised in Salusbury’s note for suggesting forceful transport as in a storm.")):
            self.add("gal_review_"+plain(form),form,"noun",meaning,
                     form=" ".join(self.reg.slots(w) for w in form.split()))
        for key,phrase,meaning in (
                ("ionian_gulf","Ionian Gulf","The named body of water in the account of how the island and the gulf confine the waters to the eastern part of the sea."),
                ("grand_cairo","Grand Cairo","The historical name for Cairo given as one of two possible destinations for the proposed observation."),
                ("america","America","The distant land paired with China in the comparison about what a person in Italy has actually witnessed."),
                ("funi_del_cielo","cerca di attaccarsi alle funi del cielo","The Italian saying quoted before its English explanation about a man trying to catch hold of the ropes of heaven."),
                ("crepusculum","crepusculum","The Latin word for twilight, immediately glossed in English by the questioner comparing the Moon and Sun."),
                ("alexander_ab_alexandro","Alexander ab Alexandro","The author whose earlier quotations about the soul the speaker distinguishes from the philosopher’s newly cited texts."),
                ("meonion","Meonion","The geographic epithet given to the maidens among whom Hercules tells merry tales in the speaker’s contrast."),
                ("vadia_monte","Vadia del tutto a monte","The Italian expression cited for straight motion being wholly set aside in the argument."),
                ("pessum_eat","omnino pessum eat","The Latin rendering of the Italian phrase in the margin, understood here as going entirely to ruin."),
                ("lettere_solari","Lettere Solari","Galileo’s letters on the Sun named beside Il Saggiatore in the marginal note."),
                ("augusta","Augusta","Augsburg, the city in which Galileo’s correspondent Marcus Velserus served as a magistrate."),
                ("greco","Greco","The wind name explained by the ensuing Northeast in the ship passage."),
                ("corum_ventum","Corum Ventum","The Latin wording for the northwest wind which Salusbury attributes to the earlier translator."),
                ("ventum_libanotum","Ventum Libanotum","The other Latin wording for the wind given by Salusbury in the same corrective note."),
                ("neroungna","Vn nero d’ ugna","The quoted Italian measure explained immediately as the black or paring of a fingernail."),
                ("parete_commune","Tendono le parete al commune","The Italian expression quoted in the margin to the complaint about treating other people’s inventions as common property."),
                ("giu","all’ ingiù","The Italian wording for downward which Salusbury contrasts with the Latin translator’s upward."),
                ("sursum","sursùm","The Latin word for upward which Salusbury says reverses the author’s meaning."),
                ("quod_est","Quod est","What is in fact the case, which the speaker declines to claim he has settled by observation."),
                ("corum","Corum","The Latin wind name glossed northwest in Salusbury’s note about the rising of the Harp."),
                ("tantum_abest","ut tantum abest","The Latin turn of phrase immediately glossed by the speaker as being so far from presenting a difficulty."),
                ("lyra","the Harp","The constellation named for a harp and used by the observer to compare the apparent breadths of a rope and a star.")):
            phonetic="".join(c for c in unicodedata.normalize("NFD",phrase.lower())
                             if not unicodedata.combining(c))
            self.add("gal_review_"+key,phrase,"proper" if key in {"augusta","lettere_solari","lyra","alexander_ab_alexandro","meonion","america","grand_cairo","ionian_gulf"} else "noun",meaning,
                     form=self.old["america_dromio_world"]["form"] if key=="america" else " ".join(self.reg.slots(w) for w in phonetic.split()))
        for slug,label,pos,meaning,roots in table("galileo_editorial_senses.tsv")+EXTRA:
            k="gal_phy_"+slug
            comps=[]
            for word in roots.split():
                key=self.reg.known_form(word,"NOUN")
                if key and key in self.lang.lexicon:comps.append(key)
            self.add(k,label,pos,meaning,comps)
        authored=(table("galileo_editorial_passages.tsv")+table("galileo_frontmatter_readings.tsv")+
                  table("galileo_lunar_light.tsv")+table("galileo_damaged_clauses.tsv")+
                  table("galileo_units_and_spheres.tsv")+table("galileo_disputed_passages.tsv"))
        self.manual={i:(a,why) for i,a,why in authored}
        assert len(self.manual)==len(authored)
        for ids,analysis,note in table("galileo_quotation_readings.tsv"):
            for uid in ids.split(","):
                if uid in self.manual:raise ValueError("Repeated passage reading "+uid)
                self.manual[uid]=(analysis,note)
        self.print_readings={}
        for uid,leaf,words,analysis,note in table("galileo_salusbury_readings.tsv"):
            if uid in self.print_readings or int(leaf)<1:
                raise ValueError(f"Invalid printed witness {uid}")
            self.print_readings[uid]=dict(scanLeaf=int(leaf),printed=words,editorialReading=note)
            self.manual[uid]=(analysis,f"Salusbury 1661, scan leaf {leaf}. "+note)
        by_id={u["id"]:u for u in self.units}
        for uid,leaf,start,end,fragment,expanded in table("galileo_dotted_readings.tsv"):
            source=by_id[uid]["source"]
            assert source[int(start):int(end)]==fragment and "•" in fragment
            analysis,note=self.manual[uid]
            if uid not in self.print_readings:
                self.print_readings[uid]=dict(scanLeaf=int(leaf),printed="",
                              editorialReading=note,kind="Normalized reading of damaged type in context")
                self.manual[uid]=(analysis,f"Salusbury 1661, scan leaf {leaf}. "+note)
            witness=self.print_readings[uid]
            assert witness["scanLeaf"]==int(leaf),(uid,witness["scanLeaf"],leaf)
            words=witness.setdefault("partialWords",[])
            words.append(dict(sourceOffsets=[int(start),int(end)],fragment=fragment,reading=expanded))
            if "kind" in witness:witness["printed"]=" · ".join(w["reading"] for w in words)
        self.name("Demosthenes")
        sources={u["id"]:u["source"] for u in self.units}
        for margin,indexes,analysis,comment in table("galileo_parallel_readings.tsv"):
            note=re.fullmatch(r"\[Note:\s*(.*?)\]",sources[margin].strip(),re.I)
            if not note:raise ValueError("Expected a whole marginal note at "+margin)
            words=lambda s:re.findall(r"\w+",s.casefold())
            self.manual.setdefault(margin,("[ note: "+analysis+" ]",comment))
            for uid in indexes.split(","):
                if words(sources[uid])!=words(note[1]):
                    raise ValueError("Different wording in marginal and index witnesses: "+uid)
                if uid in self.manual:raise ValueError("Repeated index reading "+uid)
                self.manual[uid]=(analysis,comment+" The same wording occurs in the margin at "+margin+".")

    def add(self,key,label,pos,definition,parts=(),form=None):
        if key in self.entries:return key
        if form is None and len(parts)>1:
            form=" ".join(self.lang.lexicon[k]["form"] for k in parts)
            if form.casefold() in self.reg.occupied:form=None
        form=form or self.reg.root(key)
        e=dict(form=form,roman=self.lang.reading(form),pos=pos,meaning=definition.strip(),label=label,
               origin="Galileo literary review",status="authored",derivationKeys=list(parts))
        self.entries[key]=self.lang.lexicon[key]=e
        self.lang.glosses[key]=label
        self.reg.occupied.add(form.casefold())
        self.bylabel[plain(label)].append(key)
        return key

    def name(self,name):
        nick=name.lower().replace("_"," ")
        if nick in self.reg.names:return self.reg.names[nick]
        k="gal_review_name_"+plain(name)
        return self.add(k,name.replace("_"," "),"proper","Proper name in Salusbury’s text.",form=self.reg.slots(plain(name).replace("_","")))

    def root(self,word,pos="NOUN",context=""):
        if word=="converse" and pos=="VERB":return "talk"
        if word=="count" and pos=="VERB":return "kjv_number"
        if re.fullmatch(r"gal_label_[a-z]{1,4}",word) and word not in self.lang.lexicon:
            return self.reg.sign(word.removeprefix("gal_label_").upper())
        if word=="slope":return "gal_phy_tilt" if pos=="VERB" else "gal_phy_tilt:ev"
        if word in ALIASES:
            targets=ALIASES[word].split()
            if all(t.partition(":")[0] in self.lang.lexicon for t in targets):return " ".join(targets)
        if word in self.lang.lexicon:return word
        if word.lower() in self.reg.names:return self.reg.names[word.lower()]
        if word.startswith("name_"):return self.name(word[5:].title())
        phy="gal_phy_"+word
        if phy in self.entries:return phy
        if word[:1].isupper() and word.lower() not in self.lang.lexicon:return self.name(word)
        k=self.reg.resolve(word.lower(),pos,context or word)
        if "gal_reading_" in k:self.missing[word]+=1
        return k

    def expression(self,text,context):
        pieces=[]
        for t in re.findall(r"[@#^]\d+(?:/\d+|o)?(?::[a-z]+)*|[A-Za-z_]+(?::[a-z]+)*|[^\w\s]",text):
            if t[0] in "@#^" and len(t)>1 and t[1].isdigit():
                quantity,*endings=t.split(":")
                val=quantity[1:].rstrip("o").split("/")
                word=self.reader.number(int(val[0]),"fraction" if len(val)>1 else "ordinal" if quantity.endswith("o") else "cardinal",
                        int(val[-1]) if len(val)>1 else 1,mode="digits" if quantity.startswith("#") else "words")
                pieces.append(self.inflect(word,endings))
            elif t[0].isalpha() or t[0]=="_":
                stem,_,ends=t.partition(":")
                tags=ends.split(":") if ends else []
                pos="VERB" if set(tags)&{"pr","pa","fu","imp","inf","cv","perf","pp","psv"} else "ADJ" if "m" in tags else "NOUN"
                mapped=self.root(stem,pos,context).split()
                mapped[-1]=self.inflect(mapped[-1],tags)
                pieces.extend(mapped)
            else:pieces.append(t)
        return " ".join(pieces)

    def inflect(self,word,tags):
        k,*base=word.split(":")
        marks=list(dict.fromkeys([*base,*tags]))
        return ":".join([k,*marks])

    def changed_slot(self,tok,phrase,context,trace,source):
        old,*tags=tok.split(":")
        replacement=self.expression(phrase,context).split()
        if not replacement:return ""
        if replacement==[old]:return tok
        last=replacement[-1].partition(":")[0]
        if last.startswith("gal_label_") or self.lang.lexicon[last]["pos"]=="proper":
            dative="inf" in tags and re.search(r"\bto\s+$",source[max(0,trace[1]-16):trace[1]],re.I)
            allowed={"a","d","g","loc","abl","ins","poss"}
            if not last.startswith("gal_label_"):allowed.update({"pl","m"})
            tags=[t for t in tags if t in allowed]
            if dative and not {"a","d","g"}.intersection(tags):tags.append("d")
        replacement[-1]=self.inflect(replacement[-1],tags)
        try:self.lang.compile(" ".join(replacement))
        except ValueError:
            # A fully expressed modal or participial correction supplies its own verbal ending.
            replacement=self.expression(phrase,context).split()
            nominal=[t for t in tags if t in {"a","d","g","loc","abl","ins","pl","poss","m"}]
            replacement[-1]=self.inflect(replacement[-1],nominal)
            self.lang.compile(" ".join(replacement))
        return " ".join(replacement)

    def literal_endings(self,tok,trace,source):
        key,*tags=tok.rstrip(":").split(":")
        ending=":" if tok.endswith(":") else ""
        entry=self.old.get(key)
        if not entry:return tok
        _,a,b,lemma,pos,rel=trace
        raw=source[a:b].casefold().strip(".")
        verbal={"pr","pa","fu","perf","pp","prog","fp","inf","cv","psv","cond","imp"}
        if not verbal.intersection(tags):return tok
        if entry["pos"]=="proper" or key.startswith("gal_label_"):
            keep=[t for t in tags if t not in verbal]
            if "inf" in tags and re.search(r"\bto\s+$",source[max(0,a-12):a],re.I) and not set(keep)&{"a","d","g"}:
                keep.append("d")
            return ":".join([key,*keep])+ending
        uninflected={"nevertheless","notwithstanding","besides","likewise","howbeit","forasmuch","therefore",
                     "however","perhaps","moreover","wherefore","whereas","hitherto","thereby","forthwith","undoubtedly"}
        if raw in uninflected and entry["pos"] in {"conjunction","adv","adverb","particle"}:
            return key+ending
        return tok

    def contextual(self,u,j,tok,trace):
        key=tok.partition(":")[0]
        s=self.source[u["sourceLine"]]
        _,a,b,lemma,pos,rel=trace
        raw=s[a:b].lower().rstrip(".")
        left,right=s[max(0,a-55):a].lower(),s[b:b+75].lower()
        line=u["sourceLine"]
        if key=="gait" and raw in {"pace","paces"}:
            if line in {2847,2851,2863,2871,5629,5633,5741}:return "gal_phy_pace_length"
            if "keep" in left or line in {2821,4281}:return "speed"
        if key=="locke_majority" and (raw=="bulk" or line==5557):
            return "greater:m size" if line==5557 else "size"
        if raw in {"chord","chords"} or (raw in {"cord","cords"} and (line==7601 or line==6223 and int(u["id"][-3:])>=25)):
            return "gal_phy_geometric_chord"
        if key=="occupy_euphemism" and raw in {"occupieth","occupied"}:return "fill"
        if key=="milton_concave":
            return "gal_phy_inward_curved" if line in {2777,2821,3417,4305,5271,6223} else "gal_phy_inner_spherical_surface"
        if key=="physic_correct" and raw.startswith("physick"):return "gal_phy_natural_philosophy"
        if key=="snout_boar" and raw=="neb":return "gal_phy_tip"
        if key=="gull_seabird" and raw=="gulls":return "fool"
        if key=="knit_yarn_stitches":
            return "joint" if raw=="knitting" and "shoulder" in right else "join"
        if key=="role_performance" and raw in {"roling","role"}:return "roll"
        if key=="earth" and raw=="earth":
            if u["id"] in {"gal.0511.004","gal.5283.005","gal.5463.002","gal.5467.004"}:return "gal_phy_planet_earth"
            if u["id"] in {"gal.0159.008","gal.5847.002","gal.5891.006","gal.5895.002"}:return "gal_phy_earth_element"
        if key=="crown_arrange" and raw.startswith("adjust"):return "gal_phy_fit_to_conditions"
        if key=="hobbes_compliance":
            if line in {2629,5415,6221}:return "place"
            return "gal_phy_fit_to_conditions"
        if key=="milton_astrological_aspect" and raw in {"aspect","aspects"}:
            if line in {5489,5729,5745,8029}:return "gal_phy_parallax"
            if line in {719,1251,1291,1473,5239,7305} and u["id"]!="gal.1291.013":
                return "gal_phy_celestial_configuration"
            return "appearance"
        if key=="flash" and raw in {"instant","instants"}:return "gal_phy_temporal_instant"
        if key=="fresh_vigour" and raw in {"novelty","novelties"}:
            if raw=="novelties" or u["sourceLine"] in {5283,5923,6173,6221,6275}:
                return "new:m thing"
            return "gal_phy_renewal"
        if raw in {"point","points"} and key in {"point","math_point"}:
            if u["id"] in {"gal.0069.001","gal.0159.005","gal.1657.005","gal.3417.003"}:
                return "subject"
            if u["id"]=="gal.4185.002":return "gal_phy_tip"
            if u["id"] in {"gal.1589.002","gal.1633.041"}:return "direction"
            if (re.match(r"\s+[A-Z]\b",s[b:b+24]) or
                    u["id"] in {"gal.0113.004","gal.0389.008","gal.5401.012","gal.5437.019","gal.6247.006","gal.6247.007"}):
                return "math_point"
        if key=="count" and (pos=="VERB" or raw in {"numbred","numbered","numbering"}):return "kjv_number"
        if key=="page" and raw in {"pag","page","pages"}:return "book_leaf"
        if raw in {"leo","scorpio","gemini"}:return "gal_phy_zodiac_"+raw
        if key=="math_perfectly":return "perfect:adv"
        if key=="math_probability":return "plausible:m reason" if raw.endswith("ies") else "likelihood"
        if key=="math_absolutely":return "gal_phy_without_qualification"
        if key=="math_universal":return "general:m principle" if raw=="universals" else "general"
        if key=="math_integrality":return "whole:ev"
        if key=="math_curvature":return "bend:ev"
        if key=="math_uniformity":return "gal_phy_unvarying:ev" if "motion" in left+right else "uniform:m quality"
        if key=="math_converse" and raw.startswith("convers") and raw!="conversion":return "talk"
        if key=="math_product" and raw.startswith("production"):return "gal_phy_engender:ev"
        if key=="america_dromio_world" and raw=="america":return "gal_review_america"
        if key=="top" and 2359<=u["sourceLine"]<=2515 and raw in {"top","tops"}:return "spinning_top"
        if key=="math_transverse":return "carry:psv" if raw=="transparted" else "milton_oblique"
        if key=="math_trace":return "gal_phy_trace_path"
        if key=="archery_shot":
            if re.search(r"\b(?:projects?|projections?|ball|bullet|arrows?|shaft|guns?|were|had|those two)\s+$",left):
                return "shoot:psv"
            if u["id"] in {"gal.1633.040","gal.2323.006","gal.2825.016","gal.2825.017","gal.2871.007"}:
                return "gal_phy_thrown_body"
            return "shoot:ev"
        if key=="square_measure":
            if u["sourceLine"]==1971:return "agree:pr"
            if u["sourceLine"]==2367:return "kjv_square:m"
            return "math_square"
        if key=="gal_radius" and raw=="spoke":return "speak"
        if key=="abstract_summary":
            if u["sourceLine"]==7911:return "separate"
            return "gal_phy_abstract_property:m" if raw in {"abstracted","abstact"} else "gal_phy_abstract_property"
        if key=="math_forego" and raw.startswith(("preced","preceed")):return "gal_phy_precede"
        if key=="math_forego" and raw=="foreslow":return "gal_phy_lose_speed"
        if key=="math_generate":
            if raw=="generability":return "gal_generable:ev"
            if raw=="generatings":return "gal_phy_generation"
            return "cause" if raw=="begat" else "gal_phy_engender"
        if key=="math_inequality":
            if u["sourceLine"] in {767,955,959}:return "gal_phy_uneven_shape"
            if u["sourceLine"] in {5391,5395,6093,6189,6231,7401,7403}:return "gal_phy_irregular_motion"
            return "difference"
        if key=="gal_sense_aristarchus_nbaicbigh":return "gal_review_aristarchus"
        if raw in {"carybdis","caribdis"}:return "gal_review_carybdis"
        if key=="gal_sense_scilla_nbcegbegg":return "gal_review_scylla"
        if key.startswith("gal_sense_sextant_"):return "gal_phy_astronomical_sextant"
        if key=="gal_sense_eb_nbdgdbbje" and raw=="eb":return "gal_label_eb"
        if key=="gal_sense_corps_naicbcfch":return "kjv_corpse"
        if key=="gal_sense_extern_nbaahefhi":return "outer"
        if key=="gal_sense_geranium_nbcgifedb" and u["sourceLine"]==655:return "milton_jasmine"
        if key=="gal_sense_som_nbdhadfaf" and raw=="som":return "some"
        if key=="gal_sense_habitation_naifiaiad" and u["sourceLine"] in {401,7011}:return "dwelling"
        if key=="gal_sense_draft_nbddhhcgi":return "draw:ev"
        if key=="gal_sense_unarmed_aaabecjbh" and u["sourceLine"] in {5915,7173}:return "gal_phy_magnet_fitting:neg:psv:m"
        if raw=="armed" and u["sourceLine"] in {5915,7173}:return "gal_phy_magnet_fitting:psv:m"
        if raw in {"verst","versed"}:return "gal_phy_versed"
        if raw in {"strait","straits","streight","streights"} and u["sourceLine"] in {551,587,1791,1807,6083,6123,6161,6239}:
            return "gal_phy_nautical_strait"
        if raw=="incident" and key=="math_incident" and re.match(r"\s+(?:solar\s+)?ray",right):
            return "gal_phy_incident_light"
        if re.fullmatch(r"ac+el+erat(?:e|ed|es|eth|ing|ion)",raw):
            return "gal_phy_gain_speed:ev" if raw.endswith("ion") else "gal_phy_gain_speed"
        if re.fullmatch(r"retard(?:ed|ing|ation|ment)?",raw):
            return "gal_phy_lose_speed:ev" if raw.endswith(("ation","ment")) else "gal_phy_lose_speed"
        if key=="duration_term":
            line=u["sourceLine"]
            if line in {151,699,1335,1473,2871,3039,3215,3239,3875,4011,5175,5589,5689,5729,5939,6983,8111}:
                return "word"
            if line in {1911,1927,1935,1939,3337,3353}:return "gal_phy_syllogistic_term"
            if line==1613:return "gal_phy_relatum"
            if line in {1079,1251,1291}:return "gal_phy_terminator"
            if line in {1235,4700,5409}:return "boundary" if u["id"]!="gal.5409.060" else "math_endpoint"
            if line in {3231,4892}:return "math_term"
            if line==6073:return "gal_phy_temporal_interval"
            if line==4511:return "end"
            return "math_endpoint"
        if key=="gal_sense_flake_nbbfajagg" and u["sourceLine"] in {5513,5585}:return "gal_phy_patch_of_light"
        if key=="gal_sense_artificially_aaabeafgg":
            return "skill with" if u["sourceLine"] in {2515,4433,5713} else "human:m art by"
        if key=="sphere":
            if raw in {"orb","orbe"} and re.search(r"\b(?:grand|great)\s+$",left):return "gal_phy_annual_orb"
            if raw=="globe" and re.search(r"\b(?:terrestrial|terraqueous|solar|lunar)\s+$",left):return "gal_phy_material_globe"
            if raw=="orb" and u["sourceLine"]==5609 and re.search(r"\bterrestrial\s+$",left):return "gal_phy_material_globe"
            if raw=="orb" and u["sourceLine"]==5383 and re.search(r"\bsolar\s+$",left):return "gal_phy_celestial_sphere"
        if key=="still" and re.search(r"\b(?:stand(?:s|eth|ing)?|stood|lie(?:s|th)?|lying|lyeth)\s+$",left):
            return "gal_phy_at_rest"
        if key=="compass_directions":
            if u["sourceLine"] in {147,489}:return "gal_phy_mariner_compass"
            if u["sourceLine"] in {5215,5529}:return "gal_phy_drawing_compass"
            if u["sourceLine"]==6177:return "around"
        if key in {"gal_sense_d_nbfajccch","gal_sense_p_nbegejbjh"} and raw in {"d","p"} and u["sourceLine"]!=4217:
            return "gal_label_"+raw
        if key=="gal_sense_adherence_nabcbciic" and u["sourceLine"]!=6377:return "gal_phy_adhesion"
        if key=="gal_sense_occidental_aaaicfdhf":return "set:ev" if raw=="occidual" else "west:m"
        if key=="gal_sense_orderly_nbadibjib":
            return "suitable:adv" if raw=="appositely" else "in order"
        if key=="gal_sense_insist_vaaibijhe" and u["sourceLine"] in {2597,5521}:return "gal_phy_subtended_angle"
        if key=="gal_sense_remit_vaccffaib":
            return "ascribe" if u["sourceLine"]==499 else "gal_phy_refer_judgment"
        if key=="gal_sense_ex_nbabjecdb":return "from"
        if key=="gal_sense_mixture_nbefigcfi":
            return "gal_phy_combined_motion" if u["sourceLine"] in {1947,4075,6093,6103,6121,6189,6271,7557} else "mix:ev"
        if key=="gal_sense_equilibrate_vaabdgiaa":
            return "equal" if u["sourceLine"] in {5401,5409,5437} else "gal_phy_balance_body"
        if key=="gal_sense_instrumental_aacicfhha":return "gal_phy_instrumental_observation"
        if key=="gal_sense_northwest_naifgebdj":return "gal_phy_northwest"
        if key.startswith("gal_sense_northern_") and raw=="northern":return "north:m"
        if key=="gal_sense_peirce_nbbccieig":return "pierce"
        if key=="gal_sense_dissonant_aabbgefgb":return "discord:m"
        if key=="gal_sense_boyle_nbaigadeh":return "boil"
        if key=="gal_sense_cooper_nbajajehb":return "gal_phy_cooper"
        if key=="gal_sense_cask_nbdhggfeh" and u["sourceLine"]==3835:return "gal_phy_cask"
        if key=="project" and raw in {"project","projects","projected"}:
            return "throw" if pos=="VERB" else "gal_phy_thrown_body"
        if key=="math_projection":
            if u["sourceLine"]==1079:return "gal_phy_cast_shadow"
            if u["sourceLine"] in {1621,1633,1743,1863,2187,2343}:return "gal_phy_thrown_body"
            return "gal_phy_bodily_projection"
        if key=="math_reciprocal":
            return "mutual" if u["sourceLine"]==759 else "gal_phy_rock_back_forth:m"
        if key=="gal_sense_irradiate_vaajcgjdc":
            return "gal_phy_light_surface" if raw=="irradiated" else "shine"
        if key=="gal_sense_accidental_nagighdef" or key=="gal_sense_accidental_aabddijaj":
            return "irregular" if raw=="accidentary" or u["sourceLine"]==5399 else "gal_phy_nonessential"
        if key=="gal_sense_accidentally_aaaaeafeh" and u["sourceLine"]!=5399:
            return "gal_phy_nonessential:adv"
        if key=="gal_sense_elongation_nafbddidj":
            return "gal_phy_recession" if u["sourceLine"]==3183 else "gal_phy_physical_distance"
        if key=="gal_sense_medium_nagcfeggj":
            return ("centre" if u["sourceLine"] in {139,151,359,401,405,7887}
                    else "gal_phy_surrounding_medium")
        if key in {"gal_sense_academic_aacfjjjdj","gal_sense_academic_najhfjagj"}:
            return "gal_phy_academy_member" if u["sourceLine"]==6275 else "gal_phy_academician"
        if key=="gal_sense_b_nabdejjei" and raw=="b":return "gal_label_b"
        if key=="gal_sense_prolonge_naeaajjcd":return "extend"
        if key=="gal_sense_chang_najeibfcd" and raw=="changeth":return "change:pr"
        if key=="gal_sense_agitation_nbeeadbah":
            return "discussion" if u["sourceLine"]==5399 else "gal_phy_physical_agitation"
        if key=="gal_sense_coexist_vacgaegbi":
            if u["sourceLine"] in {113,121}:return "meet"
            return "cooperate" if u["sourceLine"]==667 else "agree"
        if key=="gal_sense_enlighten_vaajjbdif" and u["sourceLine"]!=1343:
            if "sun" in left+right:return "gal_phy_light_surface"
        if key=="gal_sense_concurrence_nahbhggic":
            if u["sourceLine"] in {4407,7465}:return "gal_phy_joint_participation"
            if u["sourceLine"]==6267:return "cooperate:ev"
        if key=="pupil_student" and raw in {"pupil","pupils"}:return "gal_phy_eye_pupil"
        if key=="wood_grain" and raw=="grain":
            if u["sourceLine"]==5931:return "gal_phy_loose_grain"
            if u["sourceLine"]==6073:return "gal_phy_grain_weight"
            if u["sourceLine"] in {5537,5757}:return "kernel"
        if key=="rarity" and u["sourceLine"] not in {5911,6239}:return "gal_phy_rarefied_state"
        if key=="rare" and u["id"] in {"gal.5923.034","gal.7033.001"}:return "gal_phy_rarefied_material"
        if key=="rhetorical_period":
            return "end" if u["id"] in {"gal.4475.001","gal.6197.004"} else "gal_phy_period"
        if key=="gal_sense_irregularity_naahdhbii":
            return "gal_phy_uneven_shape" if u["sourceLine"] in {3445,3449} else "gal_phy_irregular_motion"
        if key=="gal_sense_secondary_naiecjijj" and u["sourceLine"]==6121:
            return "secondary_order" if u["id"]=="gal.6121.026" else "gal_phy_lesser_cause"
        if key=="limb":return "gal_phy_celestial_limb"
        if key=="milton_station":
            return "gal_phy_observing_site" if u["sourceLine"] in {4892,5729,5765} else "gal_phy_station"
        if key=="milton_conjunction":
            if u["sourceLine"]==667:return "gal_phy_pairing"
            if u["sourceLine"]==5923:return "gal_phy_adhesion"
            return "gal_phy_alignment"
        if key=="eclipse":
            if raw.startswith("occult"):return "hide" if pos=="VERB" else "gal_phy_loss_of_visibility"
            if pos=="NOUN":return "gal_phy_eclipse_event"
        if key in {"fig","math_scheme","math_diagram"}:return "gal_phy_diagram"
        if key=="milton_artificer" and raw in {"deorsùm","deorsum"}:return "down"
        if key=="kjv_ha" and raw in {"hath","has"}:return "have:pr"
        if key=="shin_body" and raw.startswith(("shin","shyn")) and raw not in {"shin","shins"}:return "shine"
        if key=="resound" and raw.startswith("reverberat"):return "gal_phy_reflect_light"
        if key in {"church_mass","gal_sense_masse_naafaaggj","mummy_preserved_substance"}:
            return "gal_phy_velocity_sum" if u["sourceLine"]==3763 else "gal_phy_material_mass"
        if key=="math_minor" and u["sourceLine"]==519:return "gal_phy_minor_premise"
        if key=="math_major":
            if u["sourceLine"]==519:return "gal_phy_major_premise"
            if raw=="major" and right.startswith(" part"):return "greater"
        if key=="moment":
            if u["sourceLine"] in {3517,3537,4115}:return "gal_phy_physical_moment"
            if u["sourceLine"] in {1975,3725,4139,4457,4879,5359,5609}:return "importance"
            if u["id"]=="gal.3761.014":return "degree"
            return "gal_phy_temporal_instant"
        if raw in {"second","seconds"} and (key=="second" or key.startswith("unta_ordinal_")):
            if re.match(r"\s+of (?:a |one |the )?degree\b",right):return "gal_arcsecond"
            if re.match(r"\s+of (?:a minute of )?(?:an? |the )?hour\b",right) or (
                    u["sourceLine"] in {2871,3585,3695,3827} and (raw=="seconds" or re.search(r"\b(?:in a|in one|a|one)\s*$",left))):
                return "gal_phy_time_second"
        if 4595<=u["sourceLine"]<=4975:
            if raw in {"m","min"} and key in {"verse_metre","minute"}:return "gal_arcminute"
            if raw in {"sec","seconds"} and key in {"second","seconds"}:return "gal_arcsecond"
            if raw in {"semid","semidiameter","semidiameters"}:return "gal_radius"
            if raw in {"grad","gr"} and not re.search(r"\bv\.\s*$",left) and key in {"milton_degree","math_grade"}:return "dam_degree"
            if raw.startswith("collation") and key=="bite":return "compare:ev"
        if key=="milton_quadrature" and re.search("sun|moon|venus|conjunc|planet",left+right):return "gal_phy_quadrature"
        if key=="gal_sense_cornish_nagjgbgib" and raw.startswith("cornish"):
            return "gal_phy_cornice" if "marble" in right else "gal_phy_projecting_rim"
        if key=="gal_sense_secondary_naiecjijj":return "gal_sense_secondary_aabifdegb"
        if key=="milton_opposition_aspect":
            if re.search(r"opposition of (?:the )?(?:air|water|medium)",s[a:a+45],re.I):return "resistance"
            if re.search("sun|moon|planet|zodiac|conjunc",left+right):return "gal_phy_opposition"
        if key=="that" and raw=="that" and (pos=="DET" and rel=="det" or
                pos=="PRON" and re.match(r"\s+of\b",right)):
            return "thatone"
        if key=="for" and raw=="for" and (pos in {"CCONJ","SCONJ"} and rel in {"cc","mark"}):
            return "because"
        if key=="ass" and raw in {"assert","asserteth","asserts"}:
            return "assert:pr"
        if key=="like" and raw.startswith("cornicular"):
            return "gal_phy_horned"
        if key=="like" and raw=="like" and (pos=="ADJ" or re.search(r"\b(?:the|in|of)\s*$",left)):
            return "gal_phy_similar"
        if key=="like" and raw=="like" and (right.startswith(" as") or pos=="ADP"):
            return "as"
        if key=="math_nullity":
            if re.match(r"\s+of (?:weight|operation|the vertue)",right):
                return "gal_phy_no_effect"
            return "gal_phy_probative_nullity"
        if key=="math_uniform" and re.search(r"motion|speed|velocity|course|revolution",left+right):
            return "gal_phy_unvarying"
        if key=="math_original" and pos=="NOUN" and re.search(r"nerve|rise|beginning|birth",left+right):
            return "origin"
        if key=="author_originator" and raw in {"authour","author","authours","authors"}:
            if re.search(r"\b(?:this|his|that|our|said|these)\s*$",left) or re.match(r"\s+of (?:the |this |that )?(?:book|treatise|discourse)",right):
                return "gal_phy_writer"
        if key=="locke_principle" and re.search(r"inter[nm]|intern|extern|motion|move|rest",left[-35:]+right[:38]) and not re.search(r"geometr|arithmetic|mathemat",left+right):
            return "gal_phy_active_principle"
        if key=="kjv_sole" and raw!="sole":return None
        if key=="kjv_quiver" and not raw.startswith("vibrat"):return None
        if key=="math_involution" and raw!="participation":return None
        if key=="math_sort" and pos=="VERB":return "arrange"
        if raw=="capricorn" and key=="kjv_goat":return "gal_phy_zodiac_capricorn"
        if raw=="cancer" and key!="gal_phy_zodiac_cancer":return "gal_phy_zodiac_cancer"
        if key=="math_de" and raw=="de":return "of"
        if key=="gal_sense_ad_nahceiiab" and raw=="ad":return "toward"
        if key=="gal_sense_e_nbfajceaj":
            return "be:pr" if re.search(r"\bi\.\s*$",left) else self.reg.sign("E")
        if raw=="i" and re.match(r"^\.?\s*e\.",right) and key=="i":return "that"
        if key.startswith("gal_sense_writ_") and re.search(r"\b(?:have|hath|had|has|was|is|were|been)\b",left[-35:]):return "write"
        if key=="math_principally" and raw=="primarily":return "first"
        if key=="math_local" and "motion" in right[:20]:return "place:m"
        if key=="math_allege":return "gal_phy_pose"
        if key=="math_accord" and raw in {"accord","accords"}:return "agree"
        if key=="math_elementary" and re.search("celestial|coelestial|terrestrial|world|bod|spher|element|heaven",left+right):return "gal_phy_elementary"
        if key=="kjv_elements_cosmos_peter" and re.search("water|earth|fire|air|heav|light|spher",left+right):return "gal_phy_element"
        if key=="gal_sense_angular_a" and raw=="angular":return "angle:m"
        if key=="kjv_convert" and raw.startswith("convinc"):return "persuade"
        if key=="gal_sense_facility_naddbfacd" and "astronom" in left:return "gal_phy_astronomical_facility"
        if key=="math_generate" and re.search("substance|corrupt|body|world|birth|animal",left+right):return "gal_phy_generation"
        if key=="gal_sense_acute_aaaaeehga" and "angle" in left[-30:]+right[:25]:return "gal_phy_acute_angle"
        if raw in {"maintainers","maintainer"}:return "gal_phy_proponent"
        if key=="right" and re.match(r"\s+(?:line|motion|course|ascent|descent)",right):return "straight"
        if key=="right" and re.match(r"\s+hand",right):return "gal_phy_right_side"
        if key=="rest" and re.search(r"\b(?:all the|the|amongst the|above the)\s*$",left) and not re.search("rest of (?:the )?(?:earth|globe|bod|mov)",s[a:a+35],re.I):return "remainder"
        if key=="rest" and (re.search(r"\b(?:at|in|perpetual|motion and|motion or|state of)\s*$",left) or right.startswith(" and motion")):return "gal_phy_stillness"
        if key=="place" and pos=="NOUN" and re.search(r"in (?:this|that|the|one|its|his|their) (?:same |former |proper )?$",left) and not re.search(r"text|book|passage|rank|office",left+right):return "gal_phy_region"
        if key=="math_point" and pos=="VERB":return "point"
        if key=="math_position" and (re.search(r"(?:his|my|this|their|our|contrary)\s*$",left) and re.search("opinion|doctrine|principle|argument|assert|author|hypothes|aristotle",left+right)):return "gal_phy_dispute_position"
        return FIXED.get(key)

    def idioms(self,u,trace,parts):
        s=self.source[u["sourceLine"]]
        lo,hi=u["sourceOffsets"]
        result=[]
        for pattern,meaning in IDIOMS:
            for m in re.finditer(r"\b(?:"+pattern+r")(?!\w)",s[lo:hi],re.I):
                a,b=lo+m.start(),lo+m.end()
                ids=[j for j,(_,x,y,*_) in enumerate(trace) if a<=x and y<=b]
                if pattern==r"v\.\s*gr?\.":
                    if not ids:continue
                elif len(ids)<2 or ids!=list(range(min(ids),max(ids)+1)):continue
                if any(not parts[j] for j in ids):continue
                parts[ids[0]]=self.expression(meaning,u["source"])
                for j in ids[1:]:parts[j]=""
                result.append([m[0],meaning])
        return result


if __name__=="__main__":
    ed=Editor()
    errors=[]
    for u in ed.units:
        if u["id"] in ed.manual:
            a,_=ed.manual[u["id"]]
            z=ed.expression(a,u["source"])
            try:ed.lang.compile(z)
            except ValueError as exc:errors.append((u["id"],z,str(exc)))
    print("Unresolved authored vocabulary",ed.missing)
    if errors or ed.missing:
        for uid,analysis,reason in errors:print(uid,analysis,reason)
        raise SystemExit(1)
