"""Offline playback index made only from matched cards and their verified receipts."""
import json
from pathlib import Path

from .native import ROOT, open_book
from .score import CARDS, score
from .verify import verify
from .voice import RATE


def index(anthology, grammar, folder):
    roman = json.loads((ROOT / "data/language/archaic-kjv-285/orthography.json")
                       .read_bytes())["romanBySlot"]
    roman["é"] = "u\u0307"
    result = {}
    for card in CARDS:
        book = grammar if card in ("commands", "echo") else anthology
        verify(book, card, folder)
        receipt = json.loads((Path(folder) / (card + ".json")).read_bytes())
        result[card] = []
        for take, cue in zip(score(book, card), receipt["cues"], strict=True):
            text = take.unit.text[take.start:take.end].replace("\u2028", "\n")
            entry = dict(start=cue["sampleRange"][0]/RATE,
                         end=cue["sampleRange"][1]/RATE, native=text,
                         roman="".join(roman.get(ch, ch) for ch in text))
            if take.intent:
                entry["intent"] = take.intent
            result[card].append(entry)
    return result


def script(data):
    return "const recordings = " + json.dumps(data, ensure_ascii=True, indent=2) + ";\n"


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("anthology")
    parser.add_argument("grammar")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    data = index(open_book(args.anthology), open_book(args.grammar), args.folder)
    with (args.folder / "cues.js").open("x", encoding="utf8", newline="\n") as output:
        output.write(script(data))
