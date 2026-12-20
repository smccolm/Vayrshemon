"""Reproducible study renders with a cue ledger. All timings use samples at 24 kHz."""
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
from threading import Lock
import wave

import numpy as np
from scipy.signal import butter, sosfilt

from .direction import GROUPS, directions
from .expression import ExpressiveVoice, perform_groups
from .native import digest, require
from .pronunciation import decisions
from .score import score
from .voice import FILES, MIX, RATE, REVISION, Voice

# Original seven-note cadences. Times are measured from untrimmed source takes.
# Only the three calls and the two hum gestures receive pitch/duration editing.
# Entries give boundaries in seconds, MIDI pitch targets, local duration factors.
MUSIC = {
    "call1": ([.33,.58,.79,.985,1.405,1.655,1.87,2.17],
              [55,59,57,59,57,55,54], [1.35,2.10,1.45,1.22,1.15,1.7,1.7]),
    "call2": ([.39,.635,.84,1.05,1.5,1.765,1.98,2.31],
              [55,57,55,54,52,54,55], [1.35,2.10,1.75,1.16,1.13,1.7,1.7]),
    "call3": ([.428,.733,.966,1.18,1.665,1.93,2.165,2.58],
              [55,59,57,55,54,52,50], [1.35,2.1,1.75,1.3,1.25,1.75,1.8]),
    "hum1": ([.30,.686,.99,1.46], [57,59,55], [1.8,1.9,2.7]),
    "hum2": ([.30,.686,.99,1.46], [57,55,52], [1.85,2.2,3.2]),
}
# If a new runtime changes timing, require re-scoring before the fixed edits.
EXPECTED_SECONDS = {"call1": 2.825, "call2": 3.05, "call3": 3.375, "hum1": 5.525, "hum2": 5.525}
_PRAAT = Lock()


def _shape(x, name):
    import parselmouth as pm
    # Praat's overlap-add varies the unvoiced grains. Use a repeatable audio
    # seed for this operation only. No user or manuscript input enters the script.
    with _PRAAT:
        pm.praat.run("random_initializeWithSeedUnsafelyButPredictably (1907)")
        try:
            return _resynthesize(x, name, pm)
        finally:
            pm.praat.run("random_initializeSafelyAndUnpredictably ()")


def _resynthesize(x, name, pm):
    from parselmouth.praat import call
    require(pm.__version__ == "0.4.7", "Check pitch editor version")
    require(len(x) == round(RATE * EXPECTED_SECONDS[name]), "Timing changed, check score")
    times, notes, holds = MUSIC[name]
    a, b = round(times[0]*RATE), round(times[-1]*RATE)
    sound = pm.Sound(x[a:b], sampling_frequency=RATE)
    manipulation = call(sound, "To Manipulation", .005, 105, 425)
    pitch = call(manipulation, "Extract pitch tier")
    duration = call(manipulation, "Extract duration tier")
    call(pitch, "Remove points between", 0, sound.duration)
    for left, right, note, hold in zip(times[:-1], times[1:], notes, holds, strict=True):
        def when(f):
            return left - times[0] + (right-left)*f
        for f, inflection in [(.08,-.21), (.42,.09), (.67,.04), (.82,-.08)]:
            call(pitch, "Add point", when(f), 440 * 2**((note+inflection-69)/12))
        for f, ratio in [(.01,1), (.22,hold), (.72,hold), (.99,1)]:
            call(duration, "Add point", when(f), ratio)
    call([pitch, manipulation], "Replace pitch tier")
    call([duration, manipulation], "Replace duration tier")
    shaped = call(manipulation, "Get resynthesis (overlap-add)").values[0]
    return np.concatenate((shaped, x[b:]))


def _prepare(samples, take, *, trace=None):
    if take.contour:
        samples = _shape(samples, take.contour)
    elif take.trim:
        expected = { .401: 5.075, .33: 2.825, .39: 3.05, .428: 3.375 }
        require(len(samples) == round(expected[take.trim]*RATE), "Timing changed, check onset")
        samples = samples[round(take.trim*RATE):]
    require(np.isfinite(samples).all(), "Invalid audio after resynthesis")
    samples = sosfilt(butter(2, 65, btype="highpass", fs=RATE, output="sos"), samples)
    # Keep breaths and quiet releases. Trim only the surrounding model padding.
    active = np.flatnonzero(abs(samples) > .008 * np.max(abs(samples)))
    require(active.size > 0, "Empty take")
    if trace is not None:
        trace["trim"] = max(0,int(active[0])-1200)
    samples = samples[max(0, active[0]-1200):active[-1]+2880].copy()
    samples[:144] *= np.sin(np.linspace(0, np.pi/2, 144))**2
    samples[-960:] *= np.cos(np.linspace(0, np.pi/2, 960))**2
    rms = np.sqrt(np.mean(samples**2))
    return samples * (10**(take.gain_db / 20) / rms)


def render(book, card, voice=None):
    """Return a WAV byte string and JSON-compatible source cues. No filesystem writes."""
    takes = score(book, card)
    if card in GROUPS:
        performance = perform_groups(takes, card, voice if voice is not None else ExpressiveVoice())
    else:
        if voice is None:
            voice = Voice()
        performance = (_prepare(voice.synthesize(t.phones, t.speed), t) for t in takes)
    chunks = [np.zeros(round(.26*RATE))]
    cues, cursor = [], len(chunks[0])
    for take, x in zip(takes, performance, strict=True):
        cue = {
            "unit": take.unit.key, "unitSha256": digest(take.unit.text),
            "unitSpans": [asdict(span) for span in take.unit.spans],
            "scalarRange": [take.start, take.end],
            "sampleRange": [cursor, cursor+len(x)],
            "modelInput": take.phones, "speed": take.speed, "trimSeconds": take.trim,
            "relativeGainDb": take.gain_db, "contour": take.contour or None,
        }
        if take.intent:
            cue["intent"] = take.intent
        cues.append(cue)
        silence = np.zeros(round(take.gap*RATE))
        cursor += len(x) + len(silence)
        chunks.extend([x, silence])
    whole = np.concatenate(chunks)
    require(np.isfinite(whole).all() and np.max(abs(whole)) > 0, "Invalid master")
    pcm = np.rint(whole * (26000 / np.max(abs(whole)))).astype("<i2")
    output = BytesIO()
    with wave.open(output, "wb") as writer:
        writer.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        writer.writeframes(pcm.tobytes())
    audio = output.getvalue()
    receipt = {
        "format": "vayrshemon.speech.study.1", "study": card, "pronunciation": decisions(),
        "status": "Provisional synthetic performance for private listening",
        "bookSha256": book.sha256, "layout": book.layout,
        "engine": "Kokoro-82M-v1.0-ONNX", "revision": REVISION, "assets": FILES,
        "voiceMix": MIX, "rateHz": RATE, "samples": cursor, "samplePeak": int(max(abs(pcm))),
        "audioSha256": sha256(audio).hexdigest(), "cues": cues,
    }
    if any(t.contour for t in takes):
        receipt["pitchEditor"] = {"parselmouth": "0.4.7", "praat": "6.1.38", "seed": 1907}
    if card in GROUPS:
        receipt["expression"] = {"onnx": "1.23.2", "groups": directions(card)}
    return audio, receipt


def export(book, card, folder, voice=None):
    """Write new study files only. No file name is derived from manuscript contents."""
    audio, receipt = render(book, card, voice)
    dest = Path(folder)
    dest.mkdir(parents=True, exist_ok=True)
    wav, info = dest / (card + ".wav"), dest / (card + ".json")
    require(not wav.exists() and not info.exists(), "Choose an unused output folder")
    with wav.open("xb") as fh:
        fh.write(audio)
    with info.open("x", encoding="utf-8", newline="\n") as fh:
        json.dump(receipt, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return receipt
