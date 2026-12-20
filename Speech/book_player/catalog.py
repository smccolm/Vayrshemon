"""Read both Paradise Lost editions once, then plan in manuscript order."""
from dataclasses import replace
from hashlib import sha256
import json
import re
from tempfile import TemporaryDirectory

from tools.unta_language import cardinal
from ..native import ROOT, digest, require, open_book
from ..engine import composition as music
from ..engine.api import Engine, manuscript, source

BOOK = "Paradise Lost - Letter Print Edition/Paradise Lost.vay"
FIRST_EDITION = "f9f7b44f7450aaa06374f62afc96da8cd04a49ba3c5fac25d8595d5ef731a022"
EDITION = "14bc05290f0f2e7b936b95351749399e4663a89d8d72d68b88349499779fdc8f"
SCORE_EDITIONS = {FIRST_EDITION, EDITION}
COMPANION = "Paradise Lost - Four-Column Progressive Edition"
PAIR = "8a9eebb1dbba4a030aa099fa8803af831e6fbfca02964c7bc71f318292da1d03"
LEDGER = "49e2ecd92855924bab719d7694b4b90f9ec2057bf5f9bd9f903005b5b3f1d7b8"
UNTA = "85415451b0b4863b2ba9e16d583119980098481c7bc2816a60996052e5b23de9"
# Only applied to these spellings in the pinned edition. Keep the manuscript
# and the separate, provisional synthesis spelling in the score receipt.
NAMES = {"Sultān":"SultÅn", "Gehēna":"Geh×na", "Chīnsßlumun":"ÑÝnsßlumun",
         "Kserksēs":"Kserks×s", "Megēra":"Meg×ra", "ŧh":"Õ"}
HEADINGS = {"heading", "booktitle", "argument_heading", "colophon"}

# These five revised initials would otherwise lose a case-sensitive "ai"
# reading or add stress to "ven". Only the synthesis spelling uses the
# recorded form. Other, originally uppercase occurrences retain their sound.
RECORDED_INITIALS = {
    "pl.02717.001":("Ven","ven"), "pl.02736.001":("Ai","ai"),
    "pl.03304.001":("Ven","ven"), "pl.03311.001":("Ven","ven"),
    "pl.03721.001":("Ven","ven"),
}


def checked(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f"Edition changed · {path.name}")
    return json.loads(raw)


def spelling(unit, numbers):
    if unit.key in numbers:
        item = numbers[unit.key]
        require(unit.text == f"Govis {item['form']}.", "Unexpected Unta heading")
        return "Govis " + cardinal(item["value"]) + "."
    text = unit.text
    if unit.key in RECORDED_INITIALS:
        written,spoken = RECORDED_INITIALS[unit.key]
        require(text.startswith(written+" "),"Check the revised initial")
        text = spoken+text[len(written):]
    for written, spoken in NAMES.items():
        text = text.replace(written, spoken)
    return text


def score(cues, kind, starts, seen):
    """Don't resolve the pitch or take a sentence pause at a production cut."""
    directions = []
    for i, cue in enumerate(cues):
        text = cue["native"].rstrip("”»)")
        phones = cue["modelInput"]
        terminal = text.endswith((".", "!", "?", "…"))
        question = text.endswith("?")
        first = starts if not i else cues[i-1]["native"].endswith((".", "!", "?"))
        if kind in HEADINGS:
            speed, gap, lift, finish = .77, 760, 1.35, -1.6
            intent = "Give the heading space before the change of register."
        elif terminal:
            speed, gap = (.82 if kind == "verse" else .86), 465
            lift, finish = (1.65, 1.9) if question else (1.1, -1.85)
            intent = "Leave the question open." if question else "Settle the completed thought."
        else:
            gap = 270 if text.endswith((";", ":")) else 145 if text.endswith(",") else 65
            speed, lift, finish = (.85 if kind == "verse" else .89), 1.15, .45
            intent = "Carry the unfinished thought into the next phrase."
        stresses = [j+1 for j, c in enumerate(phones) if c == "ˈ"]
        n = len(phones)
        peak = stresses[0] if stresses else n//3
        onset = .65 if first else -.25
        if text in seen:
            onset, lift, peak = -.8, 2.15, stresses[-1] if stresses else 2*n//3
            speed -= .035
            intent += " On the return, ease the familiar opening and stress the close."
        seen.add(text)
        knots = [[1, onset, 0, 1], [min(n-1,max(2,peak)), lift, .06, 1.04],
                 [n, finish, -.06, 1.07 if terminal else 1]]
        directions.append(dict(cue=i, intent=intent, speed=round(speed,3), gapMs=gap,
                               knots=knots if n > 2 else None))
    return directions


def map_words(unit, parallel, previous, kind):
    boundaries, offset = [], 0
    for span in unit.spans:
        offset += span.end - span.start
        boundaries.append((offset, span.page))
    words = list(re.finditer(r"\S+", unit.text))
    glosses = list(re.finditer(r"[^·]+", parallel.gloss))
    aligned = len(glosses) == len(words)
    items = []
    for j, word in enumerate(words):
        page = next(p for end,p in boundaries if word.start() < end)
        mark = None
        if aligned:
            g = glosses[j]
            mark = [g.end()-len(g[0].lstrip()), g.start()+len(g[0].rstrip())]
        end = word[0].rstrip("”»)").endswith((".", "!", "?", "…"))
        items.append(dict(nativeRange=list(word.span()), glossRange=mark, page=page,
                          sentence=previous, terminal=end))
        previous = end
    if kind in HEADINGS:
        items[-1]["terminal"] = True
    return items


def build(*, expressive=False):
    base = ROOT/"Saves"/COMPANION
    ledger = checked(base/"Working/ledger.json", LEDGER)["units"]
    numbers = {r["unit"]: r for r in checked(base/"Working/unta-readings.json", UNTA)
               if r["notation"] == "digits"}
    with TemporaryDirectory() as temp:
        engine = Engine(temp)
        require(BOOK in engine.call("books", {"query":"Paradise Lost"})["books"], "Missing Letter edition")
        require(engine.call("page", dict(book=BOOK,page=5))["bookSha256"] == EDITION, "Edition changed")
        book = manuscript(BOOK)
        other = open_book(base/(COMPANION+".vay"))
        require(other.sha256 == PAIR and len(other.units) == len(ledger) == 1993, "Companion changed")
        body = [u for k,u in book.units.items() if not k.startswith(("nav/", "aid/"))]
        require([u.key for u in body] == [r["id"] for r in ledger[2:]], "Body coverage changed")
        rows, plans, seen, chapters = [], [], set(), []
        for unit, parallel, entry in zip(body, list(other.units.values())[2:], ledger[2:], strict=True):
            require(unit.text == parallel.text == entry["text"] and parallel.source == entry["source"]
                    and parallel.gloss == entry["gloss"], f"Unpaired passage {unit.key}")
            chapter, kind = entry["chapter"], entry["kind"]
            opening = not chapters or chapter != chapters[-1]
            if opening:
                chapters.append(chapter)
            paragraph = opening or not entry["continuesParagraph"] or rows[-1]["kind"] != kind
            starts = paragraph or rows[-1]["words"][-1]["terminal"]
            words = map_words(unit, parallel, starts, kind)
            row = dict(key=unit.key, chapter=chapter, kind=kind, native=unit.text, words=words,
                       progressive=dict(page=parallel.spans[0].page,unit=parallel.key),
                       paragraph=paragraph, gloss=parallel.gloss, source=parallel.source)
            spoken = spelling(unit, numbers)
            if spoken != unit.text:
                require(len(spoken.split()) == len(words), "Reading changed word coverage")
                row["reading"] = spoken
                cues = music.segment(replace(unit, text=spoken))
                plan = source("Paradise Lost", book, cues)
                plan["original"] = dict(native=unit.text,unitSha256=digest(unit.text),reading=spoken)
                # Synthesis offsets refer to the reading. The display and page
                # anchors always use the original word spans.
            else:
                plan = engine.call("plan",dict(book=BOOK, first=unit.key, expectedBook=EDITION))
            directions = score(plan["cues"],kind,starts,seen)
            plan["recipe"] = dict(book=BOOK,expectedBook=EDITION,first=unit.key,count=1,
                                  directions=directions, reading=row.get("reading"))
            rows.append(row)
            plans.append(plan)
        overrides = {r["key"] for r in rows if "reading" in r}
        require(len(chapters)==12 and set(RECORDED_INITIALS)<=overrides and
                len(overrides-RECORDED_INITIALS.keys())==24, "Check readings")
        if expressive:
            from .performance import prepare_scores
            prepare_scores(book,rows,plans)
        return rows, plans
