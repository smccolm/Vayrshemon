"""Render the nine-note study with an unmodified Nishiren Gard AI DiffSinger v2.1 bank."""
from pathlib import Path
import hashlib
import json
import os
import sys
import zipfile

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".local" / "singing"
BANK = CACHE / "Nishiren.Diffsinger.v2.1.zip"
SHA = "138baf89820fc9084fc8b2313cb80b3f6ab0974009e2b3638646d7036f73a5c7"
RATE = 44100
HOP = 512
DT = HOP / RATE
BEAT = .354
START = .54
MELODY = [62, 64, 66, 69, 71, 69, 66, 64, 62]
BEATS = [0, 1, 2, 4, 6, 8.4, 9, 11, 12, 17]


def ort_runtime():
    local = ROOT / "Speech" / ".local"
    gpu = local / "gpu"
    libs = local / "gpu-libs" / "nvidia"
    bins = [libs / "cu13/bin/x86_64", libs / "cudnn/bin"]
    if os.name == "nt" and gpu.is_dir() and all(p.is_dir() for p in bins) and "--cpu" not in sys.argv:
        sys.path.insert(0, str(gpu))
        ort_runtime.handles = [os.add_dll_directory(str(p)) for p in bins]
        os.environ["PATH"] = os.pathsep.join([*map(str, bins), os.environ["PATH"]])
    sys.path.append(str(local / "packages"))
    import onnxruntime as ort
    return ort


class Voice:
    def __init__(self, seed):
        with BANK.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
                raise ValueError("Unexpected Nishiren v2.1 archive hash")
        self.bank = zipfile.ZipFile(BANK)
        self.ort = ort_runtime()
        self.ort.set_seed(seed)
        self.models = {}
        self.providers = ["CPUExecutionProvider"]
        if "--cpu" not in sys.argv and "CUDAExecutionProvider" in self.ort.get_available_providers():
            self.providers.insert(0, ("CUDAExecutionProvider", {
                "cudnn_conv_algo_search": "HEURISTIC", "use_tf32": 0}))
        print("Providers", self.providers, flush=True)

    def read(self, name):
        return self.bank.read("Nishiren Diffsinger v2.1/" + name)

    def run(self, model, **feed):
        if model not in self.models:
            so = self.ort.SessionOptions()
            so.intra_op_num_threads = 6
            so.log_severity_level = 3
            self.models[model] = self.ort.InferenceSession(
                self.read(model + ".onnx"), so, providers=self.providers)
        return self.models[model].run(None, feed)

    def cast(self, folder, colors):
        weights = np.stack(list(colors.values()), axis=1)
        assert weights.min() >= -1e-5 and np.allclose(weights.sum(1), 1)
        vectors = [np.frombuffer(self.read(f"{folder}/embeds/{mode}.emb"), "<f4") for mode in colors]
        return (weights @ np.stack(vectors)).astype(np.float32)[None]

    def tokens(self, folder, phones):
        vocab = json.loads(self.read(folder + "/phonemes.json"))
        langs = json.loads(self.read(folder + "/languages.json"))
        keys = [p if p in vocab else "en/" + p for p in phones]
        tokens = np.array([[vocab[p] for p in keys]], dtype=np.int64)
        ids = np.array([[langs[p.split("/")[0]] if "/" in p else 0 for p in keys]], dtype=np.int64)
        return dict(tokens=tokens, languages=ids)

    def interpret(self, plan, notes, on, colors):
        phones, dur = plan
        enc, _ = self.run("dspitch/linguistic", ph_dur=dur,
                          **self.tokens("dspitch", phones))
        frames = int(dur.sum())
        n_dur = np.diff(np.r_[0, np.rint(on / DT).astype(np.int64), frames])
        n_midi = np.array([[notes[0], *notes, notes[-1]]], dtype=np.float32)
        rest = np.zeros_like(n_midi, dtype=bool)
        rest[0, [0,-1]] = True
        pitch, = self.run("dspitch/pitch", encoder_out=enc, ph_dur=dur,
                          note_midi=n_midi, note_rest=rest, note_dur=n_dur[None],
                          pitch=np.full((1,frames),60,np.float32),
                          expr=np.ones((1,frames),np.float32),
                          retake=np.ones((1,frames),bool),
                          spk_embed=self.cast("dspitch", colors),
                          steps=np.array(16, dtype=np.int64))
        return pitch[0]

    def sing(self, plan, midi, colors, steps, velocity=1.0):
        phones, dur = plan
        pitch = midi[None].astype(np.float32)
        f0 = (440 * np.exp2((pitch - 69) / 12)).astype(np.float32)
        assert dur.sum() == pitch.size and np.all(dur > 0)
        enc, _ = self.run("dsvariance/linguistic", ph_dur=dur,
                          **self.tokens("dsvariance", phones))
        z = np.zeros_like(pitch)
        br, vo, te = self.run("dsvariance/variance", encoder_out=enc, ph_dur=dur,
                              pitch=pitch, breathiness=z, voicing=z, tension=z,
                              retake=np.ones((*pitch.shape, 3), dtype=bool),
                              spk_embed=self.cast("dsvariance", colors),
                              steps=np.array(12, dtype=np.int64))
        mel, = self.run("dsmain/acoustic", durations=dur, f0=f0, breathiness=br,
                        voicing=vo, tension=te, gender=z, velocity=z+velocity,
                        spk_embed=self.cast("dsmain", colors),
                        steps=np.array(steps, dtype=np.int64),
                        **self.tokens("dsmain", phones))
        y, = self.run("dsvocoder/gda_pc-hifigan", mel=mel, f0=f0)
        assert np.isfinite(y).all() and len(y[0]) == pitch.size * HOP
        return y[0]


# Notes use MIDI pitches. Durations and the points where harmony enters are in eighth notes.
LINES = {
    "la": (BEATS, MELODY),
    "moon": (BEATS, MELODY),
    "apple": ([0,2,3,5,6,9,11.15], [71,69,66,64,67,66]),
    "half": ([0,2,3,7.95,9,11,12,14,15,20.5], [69,71,74,73,71,69,66,64,62]),
}
PARTS = {
    "moon": [
        ([6,9,12,17.1], [62,61,57]),
        ([6,9,12,16.9], [55,57,50]),
        ([11.95,17.23], [54]),
    ],
    "apple": [
        ([0,3,6,11.3], [66,61,62]),
        ([0,3,6,11.38], [59,57,55]),
    ],
    "half": [
        ([0,3,9,12,14,15,20.55], [62,66,62,61,57,57]),
        ([0,3,6,9,12,15,20.39], [54,59,57,55,57,50]),
        ([3,6,9,12,14,15,20.72], [62,61,59,57,55,54]),
    ],
}


def score(line, on, backing):
    # Vowel attacks land on the beat. Subtract time for the preceding consonants.
    end = on[-1]
    events = [(0, "SP")]
    if backing:
        events.extend([(on[0]-.074, "m"), (on[0],"uw"), (end-.165, "m")])
    else:
        events.append((.12, "AP"))
        if line == "moon":
            a,b,c,d,e,f,g,h,i,j = on
            events += [(a,"ay"),(b-.068,"k"),(b,"ae"),(b+.166,"n"),
                       (c-.111,"s"),(c,"ih"),(d-.184,"ng"),(d-.060,"dh"),(d,"ax"),
                       (e-.128,"m"),(e,"uw"),(f-.113,"n"),(f,"ih"),(f+.079,"n"),
                       (g-.059,"t"),(g,"uw"),(h-.080,"y"),(h,"er"),(i-.115,"r"),
                       (i,"uw"),(j-.204,"m")]
        elif line == "apple":
            a,b,c,d,e,f,g = on
            events += [(a-.185,"s"),(a-.073,"l"),(a,"ay"),(b-.12,"s"),(b,"ih"),
                       (b+.198,"t"),(c-.084,"l"),(c,"ay"),(d-.084,"k"),(d,"ax"),
                       (e-.095,"n"),(e,"ae"),(f-.089,"p"),(f,"ax"),(g-.31,"ll")]
        elif line == "half":
            a,b,c,d,e,f,g,h,i,j = on
            events += [(a-.102,"hh"),(a,"ae"),(b-.163,"f"),(b,"er"),
                       (c-.109,"m"),(c,"iy"),(d,"ae"),(d+.177,"n"),(e-.086,"hh"),
                       (e,"ae"),(f-.155,"f"),(f,"er"),(g-.118,"y"),(g,"uw")]
        elif line == "la":
            for k in [0,1,2,3,4,6,7,8]:
                events.extend([(on[k]-.081, "l"), (on[k], "aa")])
        else:
            raise ValueError(line)
    events += [(end, "SP")]
    times, phones = zip(*events)
    dur = np.diff(np.rint(np.array([*times, end+.52]) / DT).astype(np.int64))
    if min(dur) < 1:
        raise ValueError(list(zip(phones, dur)))
    return phones, dur[None]


def curve(t, knots):
    return np.interp(t, *zip(*knots))


def ease(x):
    x = np.clip(x, 0, 1)
    return x*x*(3 - 2*x)


def phrasing(t, notes, on, seed):
    rng = np.random.default_rng(seed)
    p = np.full_like(t, float(notes[0]))
    p -= .84 * np.exp(-np.maximum(t-on[0]+.02,0)/.070)
    phase = 2*np.pi*(rng.uniform(4.95,5.48)*t + .063*np.sin(5.9*t) + rng.random())
    for k,(a,b) in enumerate(zip(on,on[1:])):
        u = t-a
        if k:
            interval = notes[k]-notes[k-1]
            width = min(.20, .127+.014*abs(interval), .56*(b-a))
            p += interval * ease((u+.65*width)/width)
            p -= .21 * np.sign(interval) * np.exp(-((u+.79*width)/.052)**2)
            p += .16 * np.sign(interval) * np.exp(-((u-.050)/.057)**2)
        # Wait for the pitch to settle. Leave short passing notes straight.
        amt = np.interp(b-a, [.40,.68,.9,1.4], [0,.12,.22,.26])
        p += amt*np.sin(phase)*ease((u-.147)/.37)*ease((b-t)/.14)
    p += gaussian_filter1d(rng.normal(0,.117,len(t)),3.3)
    p -= .55 * ease((t-on[-1]+.25)/.25)
    return p


def take(voice, line, backing=0, steps=18):
    beats, notes = PARTS[line][backing-1] if backing else LINES[line]
    on = np.array(beats)*BEAT+START
    phones = score(line, on, backing)
    t = np.arange(phones[1].sum()) * DT
    midi = phrasing(t, notes, on, 71+backing+5*list(LINES).index(line))
    if backing:
        soft = np.full_like(t,.74)
        colors = {"Soft":soft, "Sweet":1-soft}
    else:
        # Change vocal color as the phrase rises and let the last note open, then fade.
        apex = on[np.argmax(notes)]
        soft = curve(t, [(0,.52),(on[0]-.12,.5),(apex,.025),(on[-2],.5),
                         ((on[-2]+on[-1])/2,.33),(on[-1],.84)])
        emotional = .33 * np.exp(-((t-apex)/.86)**2)
        colors = {"Soft":soft, "Emotional":emotional, "Standard":1-soft-emotional}
        auto = voice.interpret(phones, notes, on, colors)
        weight = curve(t, [(on[0],.58),(on[-2],.57),(on[-2]+.22,.29),(on[-1],.21)])
        midi += weight * np.clip(auto-midi,-1.4,1.4)
    y = voice.sing(phones, midi, colors, steps, velocity=.995)
    name = f"{line}{backing}"
    print(name, round(len(y)/RATE, 3), "peak", abs(y).max(), flush=True)
    wavfile.write(CACHE/(name+".wav"), RATE, y)
    np.save(CACHE/(name+".npy"), midi)
    return y


if __name__ == "__main__":
    voice = Voice(293)
    for name in LINES:
        take(voice, name)
    for name, parts in PARTS.items():
        for index in range(len(parts)):
            take(voice, name, index+1)
