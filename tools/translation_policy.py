"""Rules for new translations, applied before layout and again to reopened material.

Historical witnesses and inputs stay immutable. These functions work on the
edition's display copy and analyses. Do not run them on licensed literal excerpts
in the historical archive.
"""

from collections import Counter
from pathlib import Path
import json
import re
import unicodedata

PRODUCTION_NOTICE = re.compile(
    r"^\s*(?:\[\s*)?figure\s+in\s+the\s+printed\s+edition\.?\s*(?:\])?\.?\s*$", re.I
)
BANNED = re.compile(r"[\[\]¶]")


def display(text):
    if PRODUCTION_NOTICE.fullmatch(text):
        return ""
    text = re.sub(r"(?i)\[\s*figure\s+in\s+the\s+printed\s+edition\.?\s*\][ \t]*", "", text)
    return re.sub(r"¶[ \t]*", "", text).translate(str.maketrans("[]", "()")).strip()


def check_display(item):
    for col in ("source", "text", "gloss", "analysis", "transliteration"):
        if col in item:
            v = item[col]
            if BANNED.search(v) or re.search(r"\bfigure\s+in\s+the\s+printed\s+edition\b", v, re.I):
                raise ValueError((item.get("id"), col, "unremoved production mark"))
            if col in ("source", "text", "gloss") and not v.strip():
                raise ValueError((item.get("id"), col, "empty reading"))


def folded(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if c.isalpha())


def check_name(entry, aliases=()):
    roman = folded(entry["roman"])
    if not roman or roman in {folded(v) for v in (entry["label"], *aliases)}:
        raise ValueError(("Name needs an independent native form", entry["label"], entry["roman"]))


def validate_edition(units, lex):
    chart = json.loads(
        (Path(__file__).resolve().parents[1] / "data/orthography/chart-transcription.json").read_bytes()
    )["letters"]
    slots = {chr(row[j]) for row in chart for j in (1, 2)} | set("0123456789ÀÁ")
    names = {k for k, e in lex.items() if e["pos"] == "proper"}
    for k in names:
        check_name(lex[k])
    counts = Counter()
    for u in units:
        check_display(u)
        bad = {c for c in u["text"] if c.isalpha() and c not in slots}
        if bad:
            raise ValueError((u["id"], "foreign alphabet in the native column", bad))
        for k in names.intersection(u["keys"]):
            aliases = re.findall(r"[^\W\d_]+", u["source"])
            check_name(lex[k], aliases)
        counts.update(k for k in u["keys"] if k in names)
    return counts
