"""Slow cross-edition render regression. Writes no books, caches or audio files."""
from hashlib import sha256
import json
from time import perf_counter

from .native import ROOT, open_book, require
from .direction import GROUPS
from .expression import ExpressiveVoice
from .render import render
from .verify import verify
from .voice import HERE, Voice


def rehearse():
    before = perf_counter()
    voice = Voice()
    results = {"scope": "CPU only, one local run. Timings are observations, not service limits.",
               "loadVoiceSeconds": round(perf_counter()-before, 3), "books": []}
    before = perf_counter()
    expressive = ExpressiveVoice()
    results["loadExpressiveVoiceSeconds"] = round(perf_counter()-before, 3)
    for name, cards in [("Poetic Anthology", ["spoken", "cadence", "springbok", *GROUPS]),
                        ("Comprehensive Vayrshemon Grammar", ["commands", "echo"])]:
        paths = []
        for layout in ("Four-Column Progressive Edition", "Letter Print Edition"):
            path, = (ROOT / "Saves" / (name + " - " + layout)).glob("*.vay")
            paths.append(path)
        parallel, letter = map(open_book, paths)
        book = {"work": name, "parallel": parallel.sha256, "letter": letter.sha256, "renders": []}
        for card in cards:
            result = verify(letter, card, HERE / "Listening")
            start = perf_counter()
            generated, _ = render(parallel, card, expressive if card in GROUPS else voice)
            result["renderSeconds"] = round(perf_counter()-start, 3)
            require(generated == (HERE / "Listening" / (card + ".wav")).read_bytes(),
                    f"Cross-edition waveform mismatch for {card}")
            result["identicalWav"] = True
            book["renders"].append(result)
        for path, source in zip(paths, [parallel, letter], strict=True):
            require(sha256(path.read_bytes()).hexdigest() == source.sha256, "Changed source")
        book["unchangedBooks"] = True
        results["books"].append(book)
    return results


if __name__ == "__main__":
    print(json.dumps(rehearse(), ensure_ascii=False, indent=2))
