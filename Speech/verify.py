"""Verify study deliverables independently of inference or any audio device."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import wave

import numpy as np

from .native import digest, require
from .pronunciation import decisions
from .direction import GROUPS, directions
from .score import score
from .voice import FILES, MIX, RATE, REVISION


def verify(book, card, folder):
    takes = score(book, card)
    receipt = json.loads((Path(folder) / (card + ".json")).read_bytes())
    raw = (Path(folder) / (card + ".wav")).read_bytes()
    require(receipt["format"] == "vayrshemon.speech.study.1" and
            receipt["bookSha256"] == book.sha256 and receipt["study"] == card and
            receipt["layout"] == book.layout, "Source or edition mismatch")
    require(receipt["pronunciation"] == decisions(),"Pronunciation revision mismatch")
    require(receipt["revision"] == REVISION and receipt["assets"] == FILES
            and receipt["voiceMix"] == MIX, "Different study voice")
    require(sha256(raw).hexdigest() == receipt["audioSha256"], "Recording checksum mismatch")
    with wave.open(BytesIO(raw), "rb") as f:
        require((f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getnframes())
                == (1, 2, RATE, receipt["samples"]) and receipt["rateHz"] == RATE, "Wave format")
        pcm = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype(np.int32)
    require(len(pcm) == receipt["samples"] and 0 < np.max(abs(pcm)) == receipt["samplePeak"]
            < 32767, "Unexpected PCM levels or length")
    cues = receipt["cues"]
    require(len(cues) == len(takes), "Cue count")
    if card in GROUPS:
        require(receipt.get("expression") == {"onnx": "1.23.2", "groups": directions(card)},
                "Expression score mismatch")
        phrases = [p for group in GROUPS[card] for p in group.phrases]
        for cue, phrase in zip(cues, phrases, strict=True):
            a, b = cue["sampleRange"]
            require(cue.get("intent") == phrase.intent and
                    b-a == (phrase.end_ms - phrase.start_ms)*RATE//1000, "Directed cue mismatch")
    cursor = round(.26*RATE)
    for cue, take in zip(cues, takes, strict=True):
        a, b = cue["sampleRange"]
        require(cursor == a < b <= len(pcm) and np.max(abs(pcm[a:b])) > 100,
                "Empty or out-of-order cue")
        require(cue["unit"] == take.unit.key and cue["unitSha256"] == digest(take.unit.text)
                and cue["unitSpans"] == [vars(s) for s in take.unit.spans]
                and cue["scalarRange"] == [take.start, take.end]
                and cue["modelInput"] == take.phones and cue["speed"] == take.speed
                and cue["trimSeconds"] == take.trim and cue["relativeGainDb"] == take.gain_db
                and cue["contour"] == (take.contour or None), "Score mismatch")
        cursor = b + round(take.gap*RATE)
        require(not pcm[b:cursor].any(), "Unexpected audio in planned gap")
    require(cursor == len(pcm) and not pcm[:round(.26*RATE)].any(), "Unexpected tail or opening")
    return {"card": card, "seconds": round(len(pcm)/RATE, 3), "cues": len(cues),
            "audioSha256": receipt["audioSha256"]}
