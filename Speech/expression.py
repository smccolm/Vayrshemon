"""Phrase-level control of the pinned local acoustic model. No model files are rewritten."""
import sys
from hashlib import sha256

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.signal import butter, sosfilt

from .direction import groups
from .native import require
from .voice import LOCAL, RATE, PHRASE_LIMIT, Voice


CONNECTED = "connected-v1"
ORIGINAL = "original"
STOP_TIMING = (CONNECTED, ORIGINAL)
STOPS = frozenset("ptkbdɡ")


def stop_pairs(phones, stretch, timing, *, legato=False):
    """Mark adjacent final-stop and space tokens, including Kokoro's leading sentinel."""
    require(timing in STOP_TIMING, "Unknown stop timing")
    partner = np.arange(len(phones)+2,dtype=np.int64)
    center = np.zeros((1,len(partner)),dtype=np.float32)
    if timing==CONNECTED:
        for i,ch in enumerate(phones):
            if (legato and ch==" " and i>0 and i+1<len(phones)
                    and phones[i-1] not in ",.:;!?…—" and phones[i+1] not in ",.:;!?…—"):
                # The predictor can put an entire breath on the last phone
                # (especially ʧ), even when the space itself is quite short.
                # Reuse the graph's soft knee, protecting deliberate holds.
                if stretch[i]<=1:
                    partner[i:i+2] = i+1,i
                    center[0,i:i+2] = 4.25,2.4
                continue
            if (ch!=" " or i<2 or i+2>=len(phones) or phones[i-1] not in STOPS
                    or phones[i+1] not in STOPS or phones[i-2].isspace()
                    or phones[i+2].isspace() or np.any(stretch[i:i+3]!=1)):
                continue
            # Space at phones[i] follows symbol i in the one-based alignment.
            # Keep punctuation, explicit holds, and the incoming consonant intact.
            partner[i:i+2] = i+1,i
            center[0,i:i+2] = 2.5,2.25
    return partner,center


class ExpressiveVoice(Voice):
    def _model(self):
        location = str(LOCAL / "expression")
        if location not in sys.path:
            sys.path.append(location)
        import onnx
        from onnx import TensorProto, helper, numpy_helper
        require(onnx.__version__ == "1.23.2", "Check ONNX editing package")
        model = onnx.load_from_string(super()._model())
        graph = model.graph
        names = {node.name: i for i, node in enumerate(graph.node)}
        def node(name, op):
            require(name in names and graph.node[names[name]].op_type == op,
                    "Acoustic model changed, review expression controls")
            return graph.node[names[name]]

        def constant(name, array):
            graph.initializer.append(numpy_helper.from_array(array, name))

        graph.input.extend([
            helper.make_tensor_value_info("stretch", TensorProto.FLOAT, [1, "sequence_length"]),
            helper.make_tensor_value_info("inflection", TensorProto.FLOAT, [2, "sequence_length"]),
            helper.make_tensor_value_info("joinPartner", TensorProto.INT64, ["sequence_length"]),
            helper.make_tensor_value_info("joinCenter", TensorProto.FLOAT, [1, "sequence_length"]),
        ])
        # Work on the predictor's continuous frame estimates at native speed,
        # before pace, author controls, quantization and the acoustic alignment.
        prediction = node("/encoder/predictor/ReduceSum", "ReduceSum").output[0]
        durations = node("/encoder/Div", "Div")
        require(durations.input[0]==prediction and durations.input[1]=="speed",
                "Duration predictor changed")
        durations.input[0] = "connectedDuration"
        self.prediction = prediction
        graph.output.append(helper.make_tensor_value_info(prediction, TensorProto.FLOAT,
                                                          [1, "sequence_length"]))
        # A normal join is an identity. For outliers keep 20% of the excess
        # over the two reference lengths, never extending either token.
        constant("joinThreshold",np.float32(7.25))
        constant("joinReduction",np.float32(.8))
        constant("joinZero",np.float32(0))
        join = [
            helper.make_node("Gather",[prediction,"joinPartner"],["neighborDuration"],axis=1),
            helper.make_node("Add",[prediction,"neighborDuration"],["joinDuration"]),
            helper.make_node("Greater",["joinDuration","joinThreshold"],["longJoin"]),
            helper.make_node("Greater",["joinCenter","joinZero"],["markedJoin"]),
            helper.make_node("And",["longJoin","markedJoin"],["adjustJoin"]),
            helper.make_node("Sub",[prediction,"joinCenter"],["overCenter"]),
            helper.make_node("Relu",["overCenter"],["joinExcess"]),
            helper.make_node("Mul",["joinExcess","joinReduction"],["joinDelta"]),
            helper.make_node("Sub",[prediction,"joinDelta"],["shorterDuration"]),
            helper.make_node("Where",["adjustJoin","shorterDuration",prediction],["connectedDuration"]),
        ]
        # Duration scaling precedes rounding and the original minimum-duration clamp.
        old = durations.output[0]
        durations.output[0] = "unscaledFrames"
        alignment = node("/encoder/Cast_4", "Cast").output[0]
        clipped = node("/encoder/Clip", "Clip").output[0]
        graph.output.append(helper.make_tensor_value_info(clipped, TensorProto.FLOAT,
                                                          [1, "sequence_length"]))
        # The network's own alignment expands the two per-token curves. Follow
        # its 25 ms timing grid to the 12.5 ms pitch and energy predictions.
        constant("curveShape", np.array([1, 2, -1], dtype=np.int64))
        constant("curveScale", np.array([1, 1, 2], dtype=np.float32))
        ops = [
            helper.make_node("MatMul", ["inflection", alignment], ["aligned"]),
            helper.make_node("Reshape", ["aligned", "curveShape"], ["channels"]),
            helper.make_node("Resize", ["channels", "", "curveScale"], ["fine"],
                             mode="linear", coordinate_transformation_mode="half_pixel"),
            helper.make_node("AveragePool", ["fine"], ["smooth"], kernel_shape=[9],
                             pads=[4, 4], strides=[1], count_include_pad=0),
            helper.make_node("Split", ["smooth"], ["frequencyRatio", "energyShift"],
                             axis=1, num_outputs=2),
        ]
        for projection, op, control in (("F0", "Mul", "frequencyRatio"), ("N", "Add", "energyShift")):
            predictor = node(f"/encoder/{projection}_proj/Conv", "Conv")
            output = predictor.output[0]
            predictor.output[0] = projection + "Original"
            ops.append(helper.make_node(op, [predictor.output[0], control], [output]))
        at = names["/encoder/Squeeze"]
        for op in reversed(ops):
            graph.node.insert(at, op)
        graph.node.insert(names["/encoder/Round"], helper.make_node(
            "Mul", ["unscaledFrames", "stretch"], [old]))
        for op in reversed(join):
            graph.node.insert(names["/encoder/Div"],op)
        self.frames = clipped
        return model.SerializeToString()

    def perform(self, phones, speed, controls, *, timing=ORIGINAL, trace=None, phrased=False,
                legato=False):
        """One pass. Rows include model boundary tokens. Columns are duration,
        relative semitones, and energy change in the model's native units.
        Historical performances use original timing. New readings opt in at composition."""
        inputs = self._inputs(phones, speed, phrased=phrased)
        controls = np.asarray(controls, dtype=np.float32)
        require(controls.shape == (len(phones)+2, 3) and np.isfinite(controls).all(),
                "Invalid expression control dimensions or values")
        stretch, pitch, energy = controls.T
        require(np.all((stretch >= .55) & (stretch <= 2.8)) and
                np.max(abs(pitch)) <= 6 and np.max(abs(energy)) <= .9, "Unsafe expression range")
        partner,center = stop_pairs(phones,stretch,timing,legato=legato)
        inputs.update(stretch=stretch[None], inflection=np.stack((np.exp2(pitch/12), energy)),
                      joinPartner=partner,joinCenter=center)
        wave, frames, predicted = self.session.run(["waveform", self.frames, self.prediction], inputs)
        frames = frames.flatten().astype(int)
        require(len(frames) == len(phones)+2 and min(frames) > 0 and
                0 < wave.size == frames.sum() * (RATE//40) <= RATE*40
                and np.isfinite(wave).all() and np.max(abs(wave)) > .005,
                "Invalid audio or timing from expressive voice")
        edits = []
        for i in np.flatnonzero(partner>np.arange(len(partner))):
            pair = slice(i,i+2)
            before = np.maximum(1,np.rint(predicted[0,pair]/inputs["speed"])).astype(int)
            if not np.array_equal(before,frames[pair]):
                edits.append(dict(symbol=int(i),phones=phones[i-1:i+2],
                                  originalFrames=before.tolist(),frames=frames[pair].tolist()))
        if trace is not None and edits:
            trace.update(stopTiming=timing,stopJoins=edits)
        return wave.flatten().astype(np.float64),frames

    def synthesize(self, phones, speed):
        return self.perform(phones, speed, np.tile([1, 0, 0], (len(phones)+2, 1)))[0]


def controls(length, points, *, phrased=False):
    """Interpolate pitch, energy and duration. Keep boundary tokens neutral."""
    knots = np.asarray(points, dtype=float)
    require(knots.ndim == 2 and knots.shape[1] == 4 and len(knots) >= 2 and
            1 <= knots[0, 0] < knots[-1, 0] <= length <= (PHRASE_LIMIT if phrased else 128),
            "Invalid control positions")
    x = np.arange(length + 2).clip(knots[0, 0], knots[-1, 0])
    values = PchipInterpolator(knots[:, 0], knots[:, 1:], axis=0)(x)
    values[[0, -1]] = (0, 0, 1)
    return values[:, [2, 0, 1]]


def _cut(raw, phrase):
    start = phrase.start_ms * RATE // 1000
    end = phrase.end_ms * RATE // 1000
    require(0 <= start < end <= len(raw) and end-start > RATE//10, "Invalid phrase cut")
    wave = raw[start:end].copy()
    times, levels = zip(*phrase.levels, strict=True)
    require(times[0] == 0 and times[-1] <= phrase.end_ms - phrase.start_ms and
            max(map(abs, levels)) <= 6, "Invalid level curve")
    t = np.minimum(np.arange(len(wave)) * 1000 / RATE, times[-1])
    db = PchipInterpolator(times, levels)(t) + phrase.gain_db
    wave *= 10 ** (db / 20)
    wave[:144] *= np.sin(np.linspace(0, np.pi/2, 144))**2
    wave[-960:] *= np.cos(np.linspace(0, np.pi/2, 960))**2
    return wave


def perform_groups(takes, card, voice):
    """Decode together, then separate playback cues. Retain relative levels across cues."""
    require(hasattr(voice, "perform"), "This reading needs an ExpressiveVoice")
    highpass = butter(2, 65, btype="highpass", fs=RATE, output="sos")
    for group, text in groups(takes, card):
        wave, frames = voice.perform(text, group.speed, controls(len(text), group.knots))
        require(sha256(frames.astype("<i4").tobytes()).hexdigest() == group.timing_hash,
                "Model timing changed, check the phrase cuts")
        raw = sosfilt(highpass, wave)
        for phrase in group.phrases:
            yield _cut(raw, phrase)
