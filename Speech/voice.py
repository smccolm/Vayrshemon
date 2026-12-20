"""Offline, fixed-revision acoustic adapter. One instance per rendering worker."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from .native import require

HERE = Path(__file__).resolve().parent
LOCAL = HERE / ".local"
RATE = 24000
REVISION = "1939ad2a8e416c0acfeecc08a694d14ef25f2231"
BASE = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/" + REVISION
FILES = {
    "onnx/model.onnx": "8fbea51ea711f2af382e88c833d9e288c6dc82ce5e98421ea61c058ce21a34cb",
    "tokenizer.json": "77a02c8e164413299b4b4c403b14f8e0e1c1b727db4d46a09d6327b861060a34",
    "voices/af_heart.bin": "d583ccff3cdca2f7fae535cb998ac07e9fcb90f09737b9a41fa2734ec44a8f0b",
    "voices/bf_isabella.bin": "3754352c4aaa46d17f27654ab7518d65b62ad6163a0f55a5f4330c2da2c4e94f",
    "voices/af_nicole.bin": "cd2191ab31b914ed7b318416b0e4440fdf392ddad9106a060819aa600a64f59a",
}
MIX = {"af_heart": .43, "bf_isabella": .29, "af_nicole": .28}


def checked(name):
    buf = (LOCAL / "voice" / Path(name).name).read_bytes()
    require(sha256(buf).hexdigest() == FILES[name], f"Unexpected asset hash for {name}")
    return buf


PHRASE_LIMIT = 256
_gpu = False
_dll_dirs = []


def enable_cuda():
    """Only called on explicit request in a fresh rendering worker."""
    import os
    global _gpu
    if _gpu:
        return
    require("onnxruntime" not in sys.modules, "Choose a render device before loading the voice")
    runtime = LOCAL/"gpu"
    require((runtime/"onnxruntime"/"capi"/"onnxruntime_providers_cuda.dll").is_file(),
            "Install the project GPU runtime or use CPU preparation")
    libs = LOCAL/"gpu-libs"/"nvidia"
    dirs = [libs/"cu13"/"bin"/"x86_64",libs/"cudnn"/"bin"]
    require(all(d.is_dir() for d in dirs), "Missing local CUDA libraries")
    sys.path.insert(0,str(runtime))
    _dll_dirs.extend(os.add_dll_directory(str(folder)) for folder in dirs)
    os.environ["PATH"] = os.pathsep.join([*(str(folder) for folder in dirs),os.environ["PATH"]])
    _gpu = True


def encode(phones, vocabulary, *, phrased=False):
    limit = PHRASE_LIMIT if phrased else 128
    require(0 < len(phones) <= limit and "$" not in phones, "Invalid study phrase length or marker")
    for offset, phone in enumerate(phones):
        require(phone in vocabulary, f"Unsupported model symbol U+{ord(phone):04X} at {offset}")
    return [0, *(vocabulary[ch] for ch in phones), 0]


class Voice:
    def _model(self):
        return checked("onnx/model.onnx")

    def __init__(self):
        import numpy as np
        location = str(LOCAL / "packages")
        if location not in sys.path:
            sys.path.append(location)
        import onnxruntime as ort
        require(ort.__version__ == "1.32.0", "Check pinned runtime")
        self.vocab = json.loads(checked("tokenizer.json"))["model"]["vocab"]
        self.styles = sum(np.frombuffer(checked(f"voices/{name}.bin"), dtype="<f4")
                          .reshape(510, 256) * weight for name, weight in MIX.items())
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        ort.disable_telemetry_events()
        providers = ["CPUExecutionProvider"]
        if _gpu:
            options.intra_op_num_threads = 2
            options.log_severity_level = 3
            providers.insert(0,("CUDAExecutionProvider",dict(use_tf32=0,cudnn_conv_algo_search="HEURISTIC")))
        self.session = ort.InferenceSession(self._model(), options,providers=providers)
        if _gpu:
            require(self.session.get_providers()[0]=="CUDAExecutionProvider","GPU initialization failed")
            self.session.disable_fallback()

    def _inputs(self, phones, speed, *, phrased=False):
        import numpy as np
        ids = encode(phones, self.vocab, phrased=phrased)
        require(.60 <= speed <= 1.15, "Speed outside study range")
        return {
            "input_ids": np.array([ids], dtype=np.int64),
            "style": self.styles[len(phones)-1][None, :],
            "speed": np.array([speed], dtype=np.float32),
        }

    def synthesize(self, phones, speed):
        import numpy as np
        wave = self.session.run(["waveform"], self._inputs(phones, speed))[0].flatten()
        require(0 < wave.size <= RATE*32 and np.isfinite(wave).all() and
                np.max(abs(wave)) > .005, "Invalid or silent output")
        return wave.astype(np.float64)
