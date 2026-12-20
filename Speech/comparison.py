"""Direct excerpts and acoustic measurements of the three closing addresses."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import wave

import numpy as np

from .native import open_book, require
from .verify import verify
from .voice import LOCAL, RATE

CLIPS = {"spoken": "first-calls", "expressive": "three-calls"}


def excerpt(raw, receipt, first):
    """Return a PCM-identical suffix starting up to 200 ms before a selected cue."""
    require(sha256(raw).hexdigest() == receipt["audioSha256"], "Wrong recording")
    cues = receipt["cues"]
    require(0 <= first < len(cues), "Missing cue")
    previous = cues[first-1]["sampleRange"][1] if first else 0
    start = max(previous, cues[first]["sampleRange"][0] - RATE//5)
    output = BytesIO()
    with wave.open(BytesIO(raw), "rb") as src, wave.open(output, "wb") as dst:
        src.setpos(start)
        dst.setparams(src.getparams())
        dst.writeframes(src.readframes(src.getnframes()-start))
    return output.getvalue(), start


def measure(samples, cue):
    # Measure the finished PCM independently of the controls sent to the model.
    if str(LOCAL / "packages") not in sys.path:
        sys.path.append(str(LOCAL / "packages"))
    import parselmouth as pm
    a, b = cue["sampleRange"]
    x = samples[a:b].astype(float)/32768
    pitch = pm.Sound(x, sampling_frequency=RATE).to_pitch(.005, 105, pitch_ceiling=425)
    f0 = pitch.selected_array["frequency"]
    voiced = f0[f0 > 0]
    require(len(voiced) > 10, "Insufficient voicing")
    return {
        "sourceScalarRange": cue["scalarRange"], "sourceSampleRange": [a, b],
        "cueSeconds": (b-a)/RATE,
        "rmsDbFS": round(float(10*np.log10(np.mean(x**2))), 2),
        "voicedMedianHz": round(float(np.median(voiced)), 1),
        "pitchPeakTimeInCue": round(float(pitch.xs()[np.argmax(f0)]), 3),
    }


def compare(book, folder):
    folder = Path(folder)
    clips, results = {}, {}
    for card, name in CLIPS.items():
        verify(book, card, folder)
        raw = (folder / (card + ".wav")).read_bytes()
        receipt = json.loads((folder / (card + ".json")).read_bytes())
        clip, start = excerpt(raw, receipt, 3)
        with wave.open(BytesIO(raw), "rb") as f:
            samples = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
        clips[name] = clip
        results[name] = {
            "master": card, "masterSha256": receipt["audioSha256"],
            "startSampleInMaster": start, "clipSha256": sha256(clip).hexdigest(),
            "calls": [measure(samples, c) for c in receipt["cues"][3:]],
        }
    return clips, results


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("anthology")
    parser.add_argument("recordings", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audio, report = compare(open_book(args.anthology), args.recordings)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in audio.items():
        with (args.output / (name + ".wav")).open("xb") as f:
            f.write(data)
    with (args.output / "calls.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
