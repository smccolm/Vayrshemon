"""Edition-specific study links. Only the in-memory display rows are annotated."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from warnings import warn

from .gloss import restore_groups

EDITION = "f6e41d1f60e45e2c8acfb6c3bd1e369ee6d68e852d9549702ad213665a0076d0"
INDEX = Path(__file__).with_name("canterbury-ranges.json.gz")
# Same definition as tools.chaucer_source.WORD. Playback requires no source archive.
TOKEN = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*|\d+º?")
SLOT = re.compile(r"[^·\s](?:[^·]*[^·\s])?")


def signature(native, gloss, source):
    return sha256("\0".join((native,gloss,source)).encode("utf8")).hexdigest()[:24]


def apply_row(row, record, previous=None):
    """Expand one reviewed construction to all of its spoken components."""
    expected, indices, counts = record
    if signature(row["native"],row["gloss"],row["source"]) != expected:
        return False
    words = row["words"]
    slots = list(SLOT.finditer(row["gloss"]))
    tokens = list(TOKEN.finditer(row["source"]))
    counts = counts or [1]*len(indices)
    if (len(indices)!=len(slots) or len(counts)!=len(slots) or sum(counts)!=len(words)
            or any(n<0 for n in counts) or any(j is not None and j>=len(tokens) for j in indices)):
        return False
    # A few Latin clauses continue on the next line. Use only the exact
    # preceding words recorded by the editor, within the same chapter.
    first = min((j for j in indices if j is not None),default=0)
    if first<0:
        if previous is None or previous["chapter"]!=row["chapter"]:
            return False
        before = list(TOKEN.finditer(previous["source"]))
        if -first>len(before):
            return False
        lead = previous["source"][before[first].start():]+"\n"
        combined = list(TOKEN.finditer(lead+row["source"]))
        expanded = [list(combined[j-first].span()) if j is not None else None
                    for j,n in zip(indices,counts) for _ in range(n)]
        row["sourceWithLead"] = lead+row["source"],expanded
    ranges = []
    for slot,j,count in zip(slots,indices,counts):
        for _ in range(count):
            words[len(ranges)]["glossRange"] = list(slot.span())
            ranges.append(list(tokens[j].span()) if j is not None and j>=0 else None)
    row["sourceRanges"] = ranges
    return True


def attach(rows):
    try:
        with gzip.open(INDEX,"rt",encoding="utf8") as stream:
            index = json.load(stream)
        if index["edition"]!=EDITION or len(index["passages"])!=len(rows):
            raise ValueError("Canterbury study index does not match this edition")
    except (OSError, EOFError, KeyError, ValueError) as exc:
        warn(f"Using general English matching for Canterbury. {exc}")
        return restore_groups(rows)
    previous = None
    for row,record in zip(rows,index["passages"]):
        if apply_row(row,record,previous):
            previous = row
        else:
            restore_groups([row])
            previous = None
    return rows
