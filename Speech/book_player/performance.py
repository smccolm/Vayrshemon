"""Direct the complete work in manuscript order before splitting work between renderers."""
from collections import Counter
from dataclasses import dataclass, replace
from math import sin, pi
import re

from ..engine import phrasing
from ..native import require
from .gloss import align
from .phrasing import LIGHT, READINGS, direction
from .written import scoring_gloss


# Word numbers belong to the pinned native passage, including its clitics.
# One setting for the delivery, then specific turns of pitch, energy and vowel duration.
LANDMARKS = {
    "pl.00073.001": (.806, "Let the light drain away. Make darkness itself the revelation.",
        {3:(1.6,.1,1.08),9:(.4,.1,1.12),10:(2.1,.08,1.28),13:(.4,-.04,1.09),14:(-2.5,-.19,1.32)}),
    "pl.00117.001": (.835, "Turn the question of defeat into defiance. The second loss is refused.",
        {5:(1.25,.05,1),6:(1.9,.09,1.14),7:(2.75,.23,1.21),8:(-.9,.12,1.22),
         10:(1.75,.12,1.14),14:(-.85,.14,1.16),17:(2.3,.2,1.15),20:(-1.8,.05,1.18)}),
    "pl.00276.001": (.822, "Gather certainty through the repetitions of rule. Put the choice on better.",
        {3:(1.9,.13,1.18),16:(.9,.06,1.06),21:(1.55,.14,1.12),26:(-1.1,.03,1.12),
         28:(-1.8,.1,1.19),30:(2.05,.19,1.23),31:(2.65,.22,1.22),33:(.5,-.02,1.1),35:(-2.4,-.06,1.24)}),
    "pl.00833.001": (.793, "Lift the eye from the throne to the scale of the riches beneath it.",
        {0:(1.7,.08,1.21),2:(2.2,.15,1.18),5:(.8,.02,1.04),7:(1.3,.06,1.12),9:(2.35,.13,1.15)}),
    "pl.00844.001": (.818, "Call the council to attention. Widen each title before pressing the claim.",
        {0:(1.3,.12,1.12),2:(1.9,.17,1.17),3:(2.35,.16,1.23),9:(-1.65,.03,1.14),11:(1.65,.13,1.16)}),
    "pl.01926.001": (.792, "Call out to light. Draw closer with each return of the word.",
        {0:(2.4,.16,1.24),1:(1.15,.05,1.06),2:(3.1,.18,1.35),7:(1.7,.05,1.17),
         14:(1.3,.02,1.19),20:(.4,-.09,1.24),31:(1.95,.1,1.19),32:(-.8,-.11,1.13)}),
    "pl.02767.001": (.823, "Search for an escape in the first question. Make the second Hell an admission.",
        {0:(1.5,.11,1.23),1:(-1.4,-.11,1.12),5:(2.45,.14,1.13),8:(-1.65,-.11,1.25),
         15:(1.25,.06,1.14),17:(-1.1,-.09,1.15),18:(-2.6,-.17,1.36),20:(-1.9,-.17,1.22)}),
    "pl.02802.001": (.804, "Give up hope, fear and remorse in successive steps. Turn sharply to evil.",
        {1:(1.35,.04,1.12),2:(1.8,.09,1.17),6:(.65,-.02,1.12),7:(.1,-.07,1.19),
         8:(-.65,-.1,1.12),9:(-1.8,-.16,1.24),14:(2.2,.2,1.27),16:(-1.75,.08,1.27)}),
    "pl.03349.001": (.768, "Carry Eve's delight from the breath of morning to dew and soft rain.",
        {0:(1.7,.03,1.23),1:(.5,-.08,1.14),4:(2.15,.1,1.25),7:(1.25,.02,1.11),
         10:(2.35,.09,1.21),24:(1.4,.03,1.16),28:(1.85,.05,1.16),33:(-1.2,-.15,1.23)}),
    "pl.03773.001": (.761, "Move from a hand touching hers to a whispered invitation to wake.",
        {1:(.3,-.11,1.12),9:(-1.25,-.13,1.17),11:(-.8,-.15,1.16),14:(-1.6,-.2,1.18),
         15:(1.85,.03,1.32),17:(1.15,-.02,1.25),18:(-.55,-.13,1.15)}),
    "pl.03777.001": (.798, "The second invitation opens out into the fields and their morning light.",
        {0:(2.65,.11,1.25),1:(1.55,.06,1.12),2:(2.2,.16,1.16),5:(.85,.04,1.12),7:(1.45,.06,1.2)}),
    "pl.05269.001": (.894, "Send the call down the ranks. The repeated imperative must carry farther.",
        {0:(1.9,.21,1.11),1:(1.1,.13,1.04),2:(3.25,.28,1.26),3:(1.65,.19,1.1),5:(-.8,.12,1.16)}),
    "pl.06017.001": (.793, "Open space between day and night. Return to the lights with assurance.",
        {3:(2.8,.18,1.21),7:(1.4,.11,1.16),8:(1.85,.08,1.14),9:(-1.55,-.05,1.2),
         23:(2.1,.11,1.14),32:(1.25,.06,1.17),37:(-1.85,-.1,1.23)}),
    "pl.06840.001": (.785, "Recognize likeness in two parallel gestures and then see the person.",
        {0:(.8,.03,1.11),2:(1.65,.06,1.17),3:(1.05,.04,1.11),5:(2.15,.09,1.22),
         6:(-.75,-.07,1.22),9:(1.8,.04,1.23)}),
    "pl.07824.001": (.821, "Quicken her reach. Let the two small actions give way to the weight of the earth.",
        {3:(.85,.03,1.01),7:(1.7,.12,1.09),9:(2.2,.12,.94),11:(1.45,.13,.92),
         13:(-.85,.01,1.23),14:(-2.45,-.09,1.35),15:(-1.3,.07,1.19),24:(-1.4,-.14,1.23),29:(-2.2,-.17,1.26)}),
    "pl.07945.001": (.783, "Let praise falter into disbelief. Ask how twice with less strength the second time.",
        {0:(2.3,.1,1.25),5:(1.6,.09,1.16),22:(.4,-.08,1.15),25:(2.65,.14,1.2),
         26:(-1.2,-.11,1.15),28:(.6,-.11,1.22),30:(-2.1,-.17,1.27),35:(-1.9,-.16,1.24)}),
    "pl.09035.001": (.813, "Adam turns his pain into a question for his maker. Press the repeated requests.",
        {6:(-1.6,-.11,1.16),8:(2.1,.14,1.17),11:(.8,.02,1.16),12:(-1.25,-.09,1.15),
         17:(2.7,.17,1.2),20:(-1.45,-.08,1.14),29:(1.3,-.03,1.2)}),
    "pl.09701.001": (.771, "Eve asks to leave, then names the familiar places with increasing reluctance.",
        {1:(2.6,.15,1.22),4:(-1.7,-.1,1.18),6:(1.9,.06,1.18),9:(2.35,.02,1.33),
         12:(.3,-.1,1.24),15:(-1.55,-.12,1.26),20:(-.75,-.13,1.18),39:(1.55,.01,1.19)}),
    "pl.10851.001": (.812, "Let wonder grow on the return of goodness, then find light in the darkness.",
        {1:(1.65,.11,1.13),2:(2.2,.12,1.17),3:(2.6,.16,1.19),4:(3.1,.18,1.23),
         9:(-1.1,-.07,1.1),14:(1.55,.08,1.16),24:(-1.3,-.08,1.15),26:(2.3,.12,1.21)}),
    "pl.11029.001": (.794, "Look back once. Allow the tears, then gather enough strength to go.",
        {1:(1.5,.08,1.14),4:(.65,-.02,1.11),18:(-1.4,-.05,1.15),28:(-1.65,-.17,1.32),34:(.25,-.06,1.12)}),
    "pl.11034.001": (.763, "Open the world before them. Join the two hands and slow the last steps out of Eden.",
        {0:(2.25,.14,1.25),1:(1.4,.04,1.13),6:(.65,-.06,1.16),9:(1.8,.06,1.17),
         12:(-.65,-.08,1.17),14:(.45,-.03,1.25),17:(-1.15,-.09,1.29),18:(-.8,-.1,1.23),
         20:(.75,-.07,1.34),22:(-1.35,-.14,1.2),23:(-1.85,-.16,1.22),24:(-2.4,-.19,1.3)}),
}


HEADINGS = {"heading","argument_heading","colophon","booktitle"}
CONNECTORS = LIGHT | frozenset("over under among upon against than by because since within before after".split())
PRONOUNS = frozenset("i he she they we it you be".split())
TURNS = frozenset("but yet though rather although now then instead therefore thus".split())
DARK = frozenset("death despair loss lose tear grief sorrow sorrowful misery darkness fall fear weep woe".split())
BRIGHT = frozenset("light heaven joy glorious glory bright rise rejoice delight morning shine praise".split())
INTIMATE = frozenset("love beloved heart dear sweet gentle fair tender soft whisper embrace rest sleep".split())
NEGATE = frozenset("no not never none nothing".split())


@dataclass(frozen=True)
class Beat:
    row: int
    word: int
    root: str
    grammar: str
    mark: str
    light: bool
    proper: bool

    @property
    def imperative(self):
        return "(imp." in self.grammar


def sentences(rows):
    sentence = []
    for i,row in enumerate(rows):
        for j,w in enumerate(row["words"]):
            if sentence and w["sentence"]:
                yield sentence
                sentence = []
            span = w["glossRange"]
            gloss = row["gloss"][slice(*span)].strip('“”"‘’.,!?:; ') if span else ""
            root = gloss.split("(")[0].casefold()
            text = row["native"][slice(*w["nativeRange"])].rstrip("”»)")
            if not span:
                root = "native/"+text.casefold()
            mark = text[-1] if text and text[-1] in phrasing.PAUSE else ""
            # Give an isolated pronoun, a negation or the host of a clitic its full time.
            linked = "’" in text or "'" in text
            weak = not linked and not w["terminal"] and (
                root in CONNECTORS or (root in PRONOUNS and not mark and not w["sentence"]))
            sentence.append(Beat(i,j,root,gloss,mark,weak,gloss[:1].isupper() and root!="i"))
    if sentence:
        yield sentence


def beats(sentence):
    """Group by syntax before the acoustic model assembles its context windows."""
    group = []
    for word in sentence:
        if group and ((word.root in TURNS and len(group)>=4)
                      or (len(group)>=8 and word.root in ("and","or","who","which","when"))
                      or (len(group)>=12 and not group[-1].light)):
            yield group
            group = []
        group.append(word)
        if word.mark:
            yield group
            group = []
    if group:
        yield group


def direct(sentence, specs):
    """A line spans printed passages and renderer cuts. Use position in the thought,
    the grammatical action and audible returns to shape local accents."""
    groups = list(beats(sentence))
    heard = Counter()
    question = sentence[-1].mark=="?"
    for k,group in enumerate(groups):
        progress = k/max(1,len(groups)-1)
        strong = [w for w in group if not w.light]
        if not strong:
            strong = [group[-1]]
        ends = group[-1].mark in phrasing.FINAL
        turn = group[0].root in TURNS
        def priority(w):
            return (3.4*w.imperative + 2.3*(w.root in NEGATE) + 1.6*w.proper
                    + 1.45*(w.root in DARK|INTIMATE|BRIGHT) + 1.2*("(neg." in w.grammar)
                    + .7*(w==strong[-1]) + .95*("-" in w.root)
                    + .6*("(pst." in w.grammar or "(prs." in w.grammar)
                    - .85*(w.root in PRONOUNS) - .75*bool(heard[w.root]))
        peak = max(strong,key=priority)
        for pos,w in enumerate(group):
            spec = specs[w.row]
            if w not in strong:
                spec["light"].append(w.word)
                continue
            u = pos/max(1,len(group)-1)
            # The breath rises towards an accent and descends over the sentence.
            pitch = .35 + .75*sin(pi*u) - .9*progress - .5*u
            energy = .015 - .048*progress
            hold = .97
            if w==peak:
                pitch += 1.35
                energy += .105
                hold += .17
            if w==strong[0] and turn:
                pitch += .85
                energy += .08
            if w.root in DARK:
                pitch -= 1.45
                energy -= .065
                hold += .085
            elif w.root in INTIMATE:
                pitch += .24
                energy -= .09
                hold += .08
            elif w.root in BRIGHT:
                pitch += .72
                energy += .035
            if w.imperative:
                pitch += .78
                energy += .13
                hold += .09
            if heard[w.root] and w.root not in PRONOUNS:
                # The listener already knows the word. An insistent call presses
                # it again, an echo gives ground to the new material that follows.
                press = w.imperative or turn or w.root in NEGATE
                pitch += .95 if press else -.78
                energy += .065 if press else -.06
                hold += .05 if press else -.045
            if w==strong[-1]:
                if ends:
                    pitch = .46*pitch + (1.9 if question else -1.72)
                    energy -= .095
                    hold += .10
                elif group[-1].mark in (";",":"):
                    pitch -= .65
                    hold += .085
                elif k+1<len(groups):
                    pitch += .48
            if question and w==strong[0] and k==0:
                pitch += .65
            spec["accents"][w.word] = (round(min(3.55,max(-3.3,pitch)),3),
                                        round(min(.32,max(-.29,energy)),3),
                                        round(min(1.4,hold),3))
            heard[w.root] += 1


def directions(rows, *, milton=True):
    if milton:
        rows = [dict(row,gloss=scoring_gloss(row)) for row in rows]
    specs = [dict(mode="expressive",verse=r["kind"]=="verse",starts=r["words"][0]["sentence"],
                  light=[],accents={},continuous=True) for r in rows]
    for sentence in sentences(rows):
        direct(sentence,specs)
    seen = Counter()
    for row,spec in zip(rows,specs,strict=True):
        key = row["key"]
        if milton and key in READINGS:
            yield direction(row,"expressive")
            continue
        words = row["words"]
        points = spec["accents"]
        if row["kind"] in HEADINGS:
            returns = seen[row["native"]]
            seen[row["native"]] += 1
            closing = row["kind"]=="colophon"
            rate = .755 if closing else .782 if returns else .768
            intent = ("Settle the close of the book." if closing else
                      "Ease the familiar heading into a new opening." if returns else
                      "Give the heading room before beginning the account.")
            points[0] = (-.8 if returns else 1.55,.055,1.1)
            points[len(words)-1] = (-1.8 if closing else .45 if returns else 1.2,.02,1.18)
            spec["heading"] = True
        elif milton and key in LANDMARKS:
            rate,intent,turns = LANDMARKS[key]
            require(max(turns)<len(words),"Changed landmark")
            points.update(turns)
        else:
            calls = "(imp." in row["gloss"]
            question = "?" in row["native"]
            close = words[-1]["terminal"]
            intimate = bool(set(re.findall("[a-z]+",row["gloss"].casefold())) & INTIMATE)
            rate = .876 if row["kind"]=="argument" else .826
            if calls:
                rate += .032
                intent = "Bring the address forward and leave room for the answer."
            elif question:
                rate -= .008
                intent = "Build the question through the last strong vowel."
            elif intimate:
                rate -= .034
                intent = "Ease the pace and bring the listener closer."
            elif words[0]["sentence"]:
                intent = "Establish the thought. Let its verbs and images lead."
            else:
                intent = "Continue the preceding thought through the change of passage."
            rate += (.012 if not words[0]["sentence"] else 0) - (.014 if close else 0)
        spec["light"] = [j for j in spec["light"] if j not in points]
        spec.update(intent=intent,speed=round(rate,3),
                    accents=[dict(word=j,pitch=p,energy=e,hold=h) for j,(p,e,h) in sorted(points.items())])
        if milton and key=="pl.05162.001":
            # At full context the model swallows the final ly. A breath
            # after faderchet keeps the coming proposal and pronoun together.
            spec.update(breaths=[32],intent="Finish the remedy at the semicolon. Carry the proposal through ly.")
        yield spec


def prepare_scores(book, rows, plans):
    """Retain the reviewed readings and require one-to-one segmental identity."""
    align(rows)
    marks = str.maketrans("","","ˈˌ")
    for row,plan,spec in zip(rows,plans,directions(rows),strict=True):
        unit = book.units[row["key"]]
        if "reading" in row:
            unit = replace(unit,text=row["reading"])
        cues,controls = phrasing.score(unit,spec)
        before = []
        for cue in plan["cues"]:
            phones = cue["modelInput"]
            if phones.endswith(".") and not cue["native"].rstrip("”»)").endswith("."):
                phones = phones[:-1]
            before.extend(phones.translate(marks).split())
        after = " ".join(c["modelInput"] for c in cues).translate(marks).split()
        require(before==after and len(after)==len(row["words"]), "Pronunciation changed at "+unit.key)
        plan.update(cues=cues,directions=controls,phrasing=spec)
        plan["recipe"].update(phrasing=spec,directions=[])
        if not plan["recipe"].get("reading"):
            plan["recipe"].pop("reading",None)

