"""Local semantic retrieval for listening notes. No remote inference or executable prompts."""
from functools import lru_cache
from hashlib import sha256
import re
import sys
import unicodedata

import numpy as np

from ..native import require
from ..voice import LOCAL

REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
BASE = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/" + REVISION
ASSETS = {
    "onnx/model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    "vocab.txt": "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3",
}

# Reversible suggestions, never permanent pronunciation decisions.
EXAMPLES = {
    "softer": ("too loud", "she sounds too loud here", "she sounds like she is shouting",
               "make this quieter", "bring the volume down", "that word jumps out too much",
               "softer please", "tone down the volume"),
    "louder": ("too quiet", "I can barely hear her", "raise the volume","she sounds too quiet here",
               "her voice fades away", "make it louder", "the ending is too soft to hear"),
    "slow": ("too fast", "she rushes this line", "this line sounds rushed", "give this more time", "slow her down",
             "please give her time to say the words", "she sounds hurried", "she seems in a hurry"),
    "brisk": ("too slow", "this is dragging", "she takes forever to finish",
              "speed it up", "speak a bit faster"),
    "lower": ("too high pitched", "her voice is too high", "she sounds squeaky", "lower her pitch", "too shrill"),
    "higher": ("her pitch is too low", "pitch it higher", "raise her pitch", "voice is too deep"),
    "linger": ("the next line comes in too soon", "pause longer after this",
               "leave more room after she finishes", "give her time to breathe after this"),
    "closer": ("pause after this is too long", "too much silence after this line",
               "start the next line sooner", "shorten the gap"),
    "gentle": ("make her sound more gentle", "she sounds too harsh", "more tender and reassuring",
               "a warmer and more comforting voice", "this sounds too stern", "soothe the child",
               "she could sound kinder", "say it like a mother comforting a child"),
    "alive": ("monotonous", "too robotic", "give this line more expression", "flat intonation",
              "the delivery is mechanical", "these calls all sound robotic",
              "it sounds exactly like the last one"),
    "review": ("wrong pronunciation", "she mispronounced a word", "wrong vowel", "I hear a hiss",
               "missing a syllable", "the accent is wrong", "clipping or distortion", "wrong language",
               "this sounds wrong", "clicking noise", "I don't know", "the words have changed"),
}


def checked(name):
    raw = (LOCAL / "feedback" / name.split("/")[-1]).read_bytes()
    require(sha256(raw).hexdigest() == ASSETS[name], "Unexpected feedback model checksum")
    return raw


def pieces(text, vocab):
    # English listening notes only. Never apply this normalization to Vayrshemon.
    normalized = unicodedata.normalize("NFD", text.lower().replace("’", "'"))
    normalized = "".join(c for c in normalized if not unicodedata.combining(c))
    ids = [vocab["[CLS]"]]
    for word in re.findall(r"[^\W_]+|[^\w\s]|_", normalized):
        parts, i = [], 0
        while i < len(word):
            for j in range(min(i+100, len(word)), i, -1):
                item = ("" if i == 0 else "##") + word[i:j]
                if item in vocab:
                    parts.append(vocab[item])
                    i = j
                    break
            else:
                parts = [vocab["[UNK]"]]
                break
        ids.extend(parts)
    return ids + [vocab["[SEP]"]]


class Listener:
    def __init__(self):
        location = str(LOCAL / "packages")
        if location not in sys.path:
            sys.path.append(location)
        import onnxruntime as ort
        require(ort.__version__ == "1.32.0", "Unexpected speech runtime")
        ort.disable_telemetry_events()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3
        self.model = ort.InferenceSession(checked("onnx/model.onnx"), options,
                                          providers=["CPUExecutionProvider"])
        self.vocab = {w: i for i, w in enumerate(checked("vocab.txt").decode().splitlines())}
        self.examples = [(key, line) for key, lines in EXAMPLES.items() for line in lines]
        self.vectors = self.encode([line for _, line in self.examples])

    def encode(self, texts):
        rows = [pieces(s, self.vocab) for s in texts]
        length = max(map(len, rows))
        require(length <= 192, "Long note reserved for agent review")
        ids = np.array([row + [0]*(length-len(row)) for row in rows], dtype=np.int64)
        mask = (ids != 0).astype(np.int64)
        values, = self.model.run(None, dict(input_ids=ids, attention_mask=mask,
                                            token_type_ids=np.zeros_like(mask)))
        vectors = (values * mask[:, :, None]).sum(1)
        return vectors / np.maximum(1e-10, np.linalg.norm(vectors, axis=1, keepdims=True))

    def interpret(self, note):
        scores = self.vectors @ self.encode([note])[0]
        best = {}
        for (key, example), score in zip(self.examples, scores, strict=True):
            if key not in best or score > best[key][0]:
                best[key] = (float(score), example)
        top, other = sorted(best, key=lambda k: -best[k][0])[:2]
        score, example = best[top]
        # Abstain for contradictions, specific pronunciation work and uncertain matches.
        difficult = re.search(r"\b(?:not|never|except|only|but|without|instead|\w+n['’]t|"
                              r"pronoun\w*|pronunciation|syllable|vowel|consonant|click|"
                              r"hiss|word|pitchy|first|second|third|speaker)\b", note, re.I)
        suggest = top != "review" and score >= .51 and score-best[other][0] >= .075 and not difficult
        return dict(model="all-MiniLM-L6-v2", revision=REVISION,
                    operation=top if suggest else "review", nearest=example,
                    similarity=round(score, 4), margin=round(score-best[other][0], 4))


@lru_cache(maxsize=1)
def listener():
    return Listener()


def interpret(note):
    try:
        return listener().interpret(note)
    except (OSError, ValueError, ImportError, RuntimeError) as error:
        return dict(operation="review", reason=str(error)[:160])


if __name__ == "__main__":
    from ..fetch_voice import install
    install(BASE, ASSETS, LOCAL / "feedback")
