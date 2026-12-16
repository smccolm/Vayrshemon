"""Contextual definitions for the book vocabulary. The reader receives no proposed modern dictionary senses."""

from collections import defaultdict
from tools.bacon_literary import read, process
from tools.bacon_source import CACHE

TASK = """Gloss each target word in the specific context of Francis Bacon's Advancement of Learning. Give the shortest precise definition in plain modern English, typically 3 to 7 simple words. Use the sense in 1605. Some spellings in the extracts differ from the modernized label, some are translated from Latin. Preserve part of speech (start a verb with 'to'). Avoid repeating the target, examples, comments, punctuation, technical terms and metaphors. Use very common words. For proper names identify the bearer accurately or say 'a name in the text'. Output one short definition per item in order, no numbering."""


def readings():
    folder = CACHE / "review-draft"
    lex = read(folder / "used-vocabulary.json.gz")
    by = defaultdict(list)
    for x in read(folder / "ledger.json.gz")["units"]:
        for k in set(x["keys"]):
            if k.startswith("bac_sense_"):
                by[k].append(x)
    items = {}
    for k, rows in sorted(by.items()):
        e = lex[k]
        anchor = e["label"][: max(3, len(e["label"]) - 2)]

        def quality(x):
            return (anchor not in x["source"].lower(), abs(len(x["source"].split()) - 21))

        refs = sorted(rows, key=quality)[:2]
        parts = [e["label"] + " (" + e["pos"] + ")"]
        for x in refs:
            parts.append(x["source"])
            if anchor not in x["source"].lower():
                parts.append(x["gloss"])
        items[k] = " | ".join(parts)[:580]
    return process("sense-context", TASK, items, 42, 9)


if __name__ == "__main__":
    readings()
