"""Measure the repeated dictionary paragraphs without constructing a text editor for each one.

Only simple left-aligned, exact-leading frames with default word breaks use this path.
Use the same Qt font, format runs, design metrics and break choices as Composition.shape.
Compare with full Composition on saved frames of each volume before accepting measurements.
"""

from bisect import bisect_right
from types import SimpleNamespace
from PySide6.QtCore import Qt, QTextBoundaryFinder
from PySide6.QtGui import QTextLayout, QTextOption, QTextCharFormat, QFont
from vayrshemon.frame import FrameSession, TRACKING, WORD_SPACING, BASELINE
from vayrshemon.session import SCALE, RUN
from vayrshemon.typesetting import boundaries, frame_rect
from tools import library_capitalization as lc


class Metrics:
    def __init__(self):
        self.checked = set()
        self.worker = None
        self.fast = True
        for p in lc.opts[1]:
            if (
                p["emergency"]
                or p["wrap"] != "word"
                or p["breakAfter"]
                or p["prohibitAfter"]
                or p["prohibitBefore"]
            ):
                self.fast = False

    def __call__(self, f, cfg, *, verify_bounds=False):
        st = f["content"]
        if not (
            self.fast
            and cfg
            and cfg["enabled"]
            and not cfg["optical"]
            and not cfg["grid"]["enabled"]
            and cfg["leadingDistribution"] == "after"
            and not cfg["paragraphs"]
            and all(p["alignment"] == "left" and not p["tabs"] for p in st["paragraphs"])
        ):
            return lc.measure(f, cfg, verify_bounds=verify_bounds)
        if self.worker is None:
            self.worker = FrameSession(lc.ROOT, lc.session.fonts, st, lc.session.checks, lc.opts[0])
        m = st["document"]
        worker = SimpleNamespace(
            doc=self.worker.doc,
            model=m,
            features=lc.opts[0],
            fonts=lc.session.fonts,
            style_features=st["styleFeatures"],
        )
        rect = frame_rect(f)
        attrs = {r["start"]: r for r in st["characters"]}
        formats = {}
        at = 0
        pos = 0
        out = []
        for b, p, t in zip(lc.blocks(f), st["paragraphs"], lc.texts(f), strict=True):
            if (
                not t
                or b["direction"] != "auto"
                or not t.isascii()
                and any(c in t for c in "\u2028\u00a0\u202f\u2060\ufeff\u200d")
                or len(t.encode("utf-16-le")) != len(t) * 2
            ):
                return lc.measure(f, cfg, verify_bounds=verify_bounds)
            first = b["runs"][0]["styleId"]
            line = next(v["lineHeight"] for v in m["styles"] if v["styleId"] == first)
            if line["mode"] != "exact":
                return lc.measure(f, cfg, verify_bounds=verify_bounds)
            height = int(line["microPoints"]) * SCALE / 1e6
            option = QTextOption(worker.doc.defaultTextOption())
            option.setTextDirection(Qt.LayoutDirection.LayoutDirectionAuto)
            option.setAlignment(Qt.AlignmentFlag.AlignLeft)
            option.setWrapMode(QTextOption.WrapMode.WrapAnywhere)
            shaped = QTextLayout(t, worker.doc.defaultFont(), self.worker.metrics_device)
            shaped.setTextOption(option)
            parts = []
            i = 0
            for r in b["runs"]:
                sz = len(r.get("sourceText", r.get("text", "")))
                if at + i not in attrs or attrs[at + i]["end"] != at + i + sz:
                    return lc.measure(f, cfg, verify_bounds=verify_bounds)
                v = attrs[at + i]["attributes"]
                key = (
                    r["styleId"],
                    r["languageId"],
                    r["type"],
                    v["tracking"],
                    v["wordSpacing"],
                    v["baseline"],
                )
                if key not in formats:
                    fmt = worker_fmt = FrameSession.format_for(worker, r)
                    font = fmt.font()
                    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, v["tracking"] * SCALE)
                    font.setWordSpacing(v["wordSpacing"] * SCALE)
                    fmt.setFont(font)
                    fmt.setBaselineOffset(v["baseline"])
                    for name, prop in [
                        ("tracking", TRACKING),
                        ("wordSpacing", WORD_SPACING),
                        ("baseline", BASELINE),
                    ]:
                        fmt.setProperty(prop, v[name])
                    formats[key] = worker_fmt
                fmt = QTextCharFormat(formats[key])
                fmt.setProperty(RUN, r["runId"])
                part = QTextLayout.FormatRange()
                part.start = i
                part.length = sz
                part.format = fmt
                parts.append(part)
                i += sz
            shaped.setFormats(parts)
            allowed = boundaries(t, QTextBoundaryFinder.BoundaryType.Line)
            graph = boundaries(t)
            widths = []
            pos += p["before"] * SCALE
            shaped.beginLayout()
            while (ln := shaped.createLine()).isValid():
                ln.setLineWidth(rect.width())
                start = ln.textStart()
                end = allowed[
                    max(bisect_right(allowed, start), bisect_right(allowed, start + ln.textLength()) - 1)
                ]
                columns = bisect_right(graph, end) - bisect_right(graph, start)
                ln.setNumColumns(columns)
                ln.setNumColumns(columns, max(rect.width(), ln.naturalTextWidth() + 1 / 64))
                widths.append(ln.naturalTextWidth() - rect.width())
                if verify_bounds and (
                    pos + ln.ascent() + ln.descent() > rect.height() + 0.08 or widths[-1] > 1.001
                ):
                    shaped.endLayout()
                    return lc.measure(f, cfg, verify_bounds=True)
                pos += height
            shaped.endLayout()
            out.append(
                (
                    len(widths) * height,
                    shaped.lineAt(0).ascent(),
                    shaped.lineAt(len(widths) - 1).descent(),
                    max(widths),
                )
            )
            at += len(t) + 1
            pos += p["after"] * SCALE
        sample = (f["name"], verify_bounds)
        if sample not in self.checked:
            real = lc.measure(f, cfg, verify_bounds=verify_bounds)
            if not all(abs(a - b) < 1e-6 for v, w in zip(real, out, strict=True) for a, b in zip(v, w)):
                self.fast = False
                print(
                    "Using full composition",
                    f["frameId"],
                    [(v, w) for v, w in zip(real, out) if v != w][:1],
                    flush=True,
                )
                return real
            self.checked.add(sample)
        return out
