"""Repeatable anthology evidence. This audit cannot certify a voice."""
from collections import Counter, defaultdict
import json
from time import perf_counter

from .native import BREAK, ROOT, open_book, require


def anthology(progressive, letter):
    start = perf_counter()
    parallel = open_book(progressive)
    middle = perf_counter()
    printed = open_book(letter)
    loaded = perf_counter()
    require(parallel.layout == "parallel" and printed.layout == "letter",
            "Expected progressive and Letter editions in that order")
    working = progressive.parent / "Working"
    ledger = json.loads((working / "ledger.json").read_bytes())["units"]
    spreads = json.loads((working / "page-index.json").read_bytes())["spreads"]
    ids = {f"p{s['leftPage']}.{i}": uid for s in spreads for i, uid in enumerate(s["unitIds"], 1)}
    require(list(parallel.units) == list(ids) and list(ids.values()) == [u["id"] for u in ledger],
            "Progressive page order or alignment mismatch")
    require(len(set(ids.values())) == len(ids), "Duplicate ledger ID")
    for unit, record in zip(parallel.units.values(), ledger, strict=True):
        require(unit.text == record["text"], f"Native text mismatch at {unit.key}")
    works = json.loads((working / "works.json").read_bytes())
    titles = [w["id"] for w in works]
    set_ids = set(titles)
    reading = [u for u in ledger if u["id"].split(".")[0] in set_ids]
    order = [u["id"] for u in reading]
    require([u[:-6] for u in order if u.endswith(".title")] == titles, "Work order")
    require([i for i in printed.units if i.split(".")[0] in set_ids] == order, "Print order")
    chart = json.loads((ROOT / "data/orthography/chart-transcription.json").read_bytes())
    letters = {chr(code): row[0] for row in chart["letters"] for code in row[1:3]}
    digits = {chr(row[1]) for row in chart["numerals"]}
    marks = set(" ’.,;:?-…·\n" + BREAK)
    counts, exceptions = Counter(), defaultdict(list)
    breaks = lines = fragments = 0
    for record in reading:
        uid = record["id"]
        target = printed.units[uid]
        require(record["text"] == target.text, f"Letter edition disagrees at {uid}")
        fragments += len(target.spans) > 1
        if uid.rsplit(".", 1)[-1].isdigit():
            lines += target.text.count(BREAK) + 1
            breaks += target.text.count(BREAK)
        for offset, ch in enumerate(target.text):
            if ch in letters:
                counts[letters[ch]] += 1
            elif ch not in marks and ch not in digits:
                exceptions[uid].append({"offset": offset, "scalar": f"U+{ord(ch):04X}"})
    return {
        "scope": "Written anthology only. Counts do not imply pronunciation approval.",
        "progressive": {"sha256": parallel.sha256, "pages": parallel.pages,
                        "unitsCheckedAgainstTwinAndLedger": len(ids)},
        "letter": {"sha256": printed.sha256, "pages": printed.pages,
                   "unitHashesCheckedIncludingNavigation": len(printed.units)},
        "works": len(titles), "commonUnitsIncludingTitlesAndDates": len(order),
        "commonUnitsCrossingPages": fragments, "bodyUnits": lines - breaks,
        "nativeBodyLines": lines, "internalVerseBreaks": breaks,
        "letterOccurrencesByOrdinalIncludingTitlesAndDates": {
            str(n): counts[n] for n in range(1, 48)},
        "unclassifiedScalarsByUnit": dict(exceptions),
        "oneRunSecondsIncludingValidation": {"progressive": round(middle-start, 3),
                                             "letter": round(loaded-middle, 3)}
    }
