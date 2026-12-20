"""Apply verified print copy edits to cached performances without rewriting audio evidence."""
from functools import lru_cache
from pathlib import Path

from ..native import require
from .catalog import EDITION, LEDGER, PAIR, checked

FILE = Path(__file__).with_name("written.json")
CHECKSUM = "45003279301eeecc32b8b6da2b9ed68dc17db1fdacf6e855ea784bf52d738354"


@lru_cache(maxsize=1)
def amendments():
    data = checked(FILE,CHECKSUM)
    require((data["letter"],data["progressive"],data["ledger"])==(EDITION,PAIR,LEDGER),
            "Written edition mismatch")
    return data["changes"]


def apply_case(text, edits, *, original=False):
    """Offsets count back from the end so an excerpt ending the unit works too."""
    if not edits:
        return text
    chars = list(text)
    for distance,before,after in edits:
        if distance>len(chars):
            continue
        require(chars[-distance] in (before,after),"Different text at a reviewed initial")
        chars[-distance] = before if original else after
    return "".join(chars)


def display_rows(rows):
    changes = amendments()
    for row in rows:
        change = changes.get(row["key"])
        if not change:
            continue
        for field in ("native","gloss"):
            row[field] = apply_case(row[field],change.get(field))
        for distance,page in change.get("pages",()):
            if distance<=len(row["words"]):
                row["words"][-distance]["page"] = page
    return rows


def scoring_gloss(row):
    # The original directions use lexical capitals to identify possible names.
    # Sentence initials in the reading columns must not add performance accents.
    return apply_case(row["gloss"],amendments().get(row["key"],{}).get("gloss"),original=True)
