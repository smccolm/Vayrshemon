"""Listening studies. Author-specified barred vowels and provisional surroundings."""
from dataclasses import dataclass
import re

from .native import BREAK, Book, Unit, require
from .pronunciation import SPOKEN_WORD, canonical_joins, vowel
from .direction import GROUPS, groups

# Exact Thimfora slots, including boundaries. Stress marks are instructions for
# this acoustic model. They are not a transcription of an existing speaker.
WORDS = {
    "Yemsen’es": "jˈɛmsɛnɛs", "r×owya": "ɾ"+vowel(25,True)+"owja", "ne": "nɛ",
    "pelena": "pɛˈlɛnɑ", "Pelena": "pɛˈlɛnɑ", "ai": "ˈaɪ",
    "Levna’mç": "lˈɛvnɑm"+vowel(44), "gimËaÕowfu": "ɡimhwˈɑðowfu",
    "Ne’wéasem": "nɛwˈɨasɛm", "fçs’ne": "f"+vowel(44,True)+"snɛ", "ven": "vɛn",
    "Ni": "ni", "aÙz": "ˈɑŋz", "záline": "zˈɔlinɛ",
    "pal": "pˈɑl", "i": "i", "sevar": "sˈɛvɑɾ", "ni": "ni",
    "A": "ˈɑː", "a": "ˈɑː", "hÙ": "hˈŋː", "talvelnor": "tɑlvˈɛlnɔɾ",
    "pel’hÅ": "pɛlh"+vowel(5,True), "Ráel": "ɾˈɔɛl", "seÛe": "sˈɛʃɛ",
    "Thiril": "thiɾˈil", "jwënenplestenget": "ʤwˌynɛnplˈɛstɛnɡɛt",
    "vute": "vˈutɛ", "ma’vute": "mɑvˈutɛ",
    "Neksus": "nˈɛksus", "jelin": "ʤˈɛlin", "vëlin": "vˈylin", "nilin": "nˈilin",
}

# Letter unit, progressive locator and exact native text. Reject edits before
# applying performance timings. Every repeat must have its own source location.
CALL = "Pelena, ai pelena."
SPRING = "A a hÙ\u2028ai talvelnor pel’hÅ.\u2028Ráel seÛe."
HINE = (
    ("hinelullaby.1", "p6771.3", "Yemsen’es r×owya ne,\u2028pelena, ai pelena."),
    ("hinelullaby.3", "p6771.4", "Levna’mç gimËaÕowfu ne,\u2028pelena, ai pelena."),
    ("hinelullaby.5", "p6771.5", "Ne’wéasem fçs’ne ven.\u2028Ni aÙz záline,\u2028pal i sevar ni."),
    ("hinelullaby.8", "p6771.6", BREAK.join([CALL]*3)),
)
STANZAS = (("springbok.1", "p6873.3", SPRING), ("springbok.4", "p6873.4", SPRING))
CARDS = {
    "expressive": HINE,
    "spoken": HINE,
    "cadence": HINE,
    "cradle": STANZAS,
    "springbok": STANZAS,
    "commands": (("ch52.004", "p237.4", "Thiril jwënenplestenget vute."),
                 ("ch52.007", "p237.7", "Thiril jwënenplestenget ma’vute.")),
    "echo": (("ch51.002", "p233.2", "Neksus jelin."),
             ("ch51.003", "p233.3", "Neksus vëlin."),
             ("ch51.004", "p233.4", "Neksus nilin.")),
}


@dataclass(frozen=True)
class Take:
    unit: Unit
    start: int
    end: int
    phones: str
    speed: float
    gap: float
    gain_db: float = 0
    trim: float = 0
    contour: str = ""
    intent: str = ""


def phones(text):
    # A comma signals a short break within the vocable. Supply the stop before
    # the address without inserting any new text in the manuscript.
    pieces = []
    for m in re.finditer(r"[^\s.,]+|[.,]|\s+", text):
        word = canonical_joins(m[0])
        if word.isspace():
            pieces.append(" ")
        elif word in (".", ","):
            pieces.append(word)
        else:
            require(word in WORDS, f"No study pronunciation at scalar {m.start()}")
            if "’" in word:
                require(SPOKEN_WORD.fullmatch(WORDS[word]),"Keep host and clitic together")
            pieces.append(WORDS[word])
            if word in ("A", "a"):
                pieces.append(",")
            elif word == "hÙ":
                pieces.append(".")
    return "".join(pieces)


def _directed(units, card):
    spans = []
    for u in units:
        if u.text == HINE[-1][-1]:
            spans.extend((u, m.start(), m.end()) for m in re.finditer(r"[^\u2028]+", u.text))
        else:
            spans.append((u, 0, len(u.text)))
    parts = [(g, p) for g in GROUPS[card] for p in g.phrases]
    takes = []
    for i, ((u, start, end), (group, phrase)) in enumerate(zip(spans, parts, strict=True)):
        # A lighter secondary stress keeps the first vowel of pelena clear.
        line = phones(u.text[start:end]).replace(WORDS["pelena"], "pˌɛlˈɛnɑ")
        # Punctuation and stress control the model only. Preserve all source spans.
        if card == "expressive" and i == 4:
            line = line.replace(", ", " ").removesuffix(".") + "!"
        elif card == "expressive" and i == 5:
            line = line.replace("ˈaɪ", "aɪ")
        elif card == "cradle" and i == 1:
            line = line.replace("ː. ˈaɪ", "ː, aɪ")
        takes.append(Take(u, start, end, line, group.speed, phrase.gap_ms / 1000,
                          phrase.gain_db, intent=phrase.intent))
    list(groups(takes, card))  # check all offsets before any inference
    return takes


def score(book: Book, card: str):
    """Resolve and validate every unit before creating any audio."""
    require(card in CARDS, "Unknown study")
    units = []
    for uid, parallel, reference in CARDS[card]:
        key = uid if book.layout == "letter" else parallel
        unit = book.units.get(key)
        require(unit is not None and unit.text == reference,
                f"Study needs the matching native reading at {key}")
        units.append(unit)
    if card in GROUPS:
        return _directed(units, card)

    def whole(index, *args, **kwargs):
        u = units[index]
        return Take(u, 0, len(u.text), phones(u.text), *args, **kwargs)

    if card == "commands":
        return [whole(0, .78, .54), whole(1, .78, .54)]
    if card == "echo":
        return [whole(i, .78, .32) for i in range(3)]
    if card == "springbok":
        return [whole(0, .69, .64, contour="hum1"), whole(1, .69, .7, -1.6, contour="hum2")]
    takes = [whole(0, .75, .53), whole(1, .75, .66, trim=.401),
             whole(2, .745, .82, -0.5)]
    # The acoustic backend positions the accent just before the vowel for the
    # final, elongated calls. Keep the lexical stress on the same syllable.
    unit = units[-1]
    closing = {"Pelena": "pɛlˈɛnɑ", "pelena": "pɛlˈɛnɑ", "ai": "ˈaɪ"}
    for i, match in enumerate(re.finditer(r"[^\u2028]+", unit.text)):
        daughter, address, reply = match[0].split()
        line = (closing[daughter.rstrip(",")] + ", " + closing[address] +
                " " + closing[reply.rstrip(".")] + ".")
        takes.append(Take(unit, match.start(), match.end(), line,
                          [.79, .71, .64][i], [.45, .60, .72][i], [-.6, -1.9, -3.6][i],
                          [.33, .39, .428][i], f"call{i+1}" if card == "cadence" else ""))
    return takes
