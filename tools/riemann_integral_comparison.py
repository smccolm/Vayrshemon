"""Read a marked mathematical term in English context before comparing its native sense."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import re
import sqlite3
import time
from urllib.request import ProxyHandler, Request, build_opener

from tools.riemann_local_comparison import CHECKS, MODEL, REVISION, digest
from tools.riemann_source import CACHE, SOURCE_SHA, WORK


INSTRUCTIONS = """Read the marked English occurrence of [integral] or [integrals] as a mathematician. Give just one letter. A = integral of a function or form against a measure, on a path or space, or a construction explicitly using that integration. I = integrality: integer, lattice, integral model, integral over a ring, integral schemes or domains. ? = both senses are discussed, or the supplied context really does not determine the choice. Examples: 'the [integral] at zero has residue three' A; 'the coefficient is [integral] at zero' I; 'the [integral] of its norm' A; 'an [integral] norm of a vector in the lattice' I. Decide the marked occurrence only. The preceding and following English sentences give context."""
CONTROLS = [
    ("A", "The orbital [integral] converges absolutely."),
    ("I", "A uniformizer power makes the entries [integral]."),
    ("I", "Its [integral] overring is finite as a module."),
    ("A", "In this [integral] substitute the negative of the variable."),
    ("I", "The cover is geometrically [integral] over each residue field."),
    ("A", "Dominated convergence shows that the [integral] is finite."),
    ("I", "A field element [integral] at every finite place lies in the integer ring."),
    ("A", "Convergence in local [integral] means convergence in the local L1 norm."),
    ("I", "The characteristic polynomial has [integral] coefficients."),
    ("A", "Its contour [integral] vanishes even when the coefficients are integral."),
    ("I", "Its contour integral vanishes even when the coefficients are [integral]."),
    ("I", "The map is [integral] if on affine charts the algebra is integral over the base ring."),
]


MODULUS_GUIDE = """Read the single marked [modulus] in this mathematical passage in its context. Answer C for a modulus of congruences, a finite level, an ideal or integer that defines residue classes or a ray character. V for the absolute value, magnitude, or pointwise size of a number, variable, function, character value, or eigenvalue. H for the positive modular character or Jacobian factor of an action on Haar measure, including its half-power in normalized induction. T for a modulus of continuity such as a function bounding oscillation with distance. O for another or genuinely indeterminate use. For |z| choose V, for the prime-power conductor modulus choose C. A bound 'at most one in modulus' uses V. Distinguish taking the magnitude of a function being integrated from an actual change-of-measure factor. Integration alone does not supply such a factor. Select only the marked occurrence. Read the adjacent sentences for the intended referents."""
MODULUS_CONTROLS = [
    ("C","Enlarge the [modulus] until the Dirichlet character factors through its units."),
    ("V","Each complex embedding of this root has [modulus] one."),
    ("H","In normalized induction the inducing character is multiplied by the half [modulus] of the parabolic."),
    ("V","The [modulus] of the contour integrand has an integrable majorant."),
    ("C","Keep only residue classes prime to the [modulus]."),
    ("H","Under translation on this subgroup Haar measure changes by its [modulus]."),
    ("T","The same [modulus] of continuity bounds oscillation on every ball."),
    ("V","Take its squared [modulus] before integrating against Haar measure."),
    ("C","A common [modulus] for the ray class characters contains their conductors."),
    ("H","This quotient measure transforms by the inverse [modulus] of the stabilizer."),
    ("T","Equicontinuity on the compact set gives a common [modulus] of continuity."),
    ("C","Any positive multiple of the conductor can serve as its [modulus]."),
]


def run(port, jobs, term="integral"):
    instructions = MODULUS_GUIDE if term=="modulus" else INSTRUCTIONS
    tests = MODULUS_CONTROLS if term=="modulus" else CONTROLS
    pattern = "modulus" if term=="modulus" else "integrals?"
    options = ("C","V","H","T","O") if term=="modulus" else ("A","I","?")

    method = digest(instructions + json.dumps(tests) + MODEL + REVISION + "/marked-frame/one-letter-v1")
    endpoint = f"http://127.0.0.1:{port}/v1/chat/completions"
    opener = build_opener(ProxyHandler({}))

    def read(prompt):
        # Mark the local syntactic frame explicitly when the same spelling is
        # used twice in one sentence with different meanings.
        focus = re.search(r"\[" + pattern + r"\]", prompt, re.I)
        before = re.findall(r"[\w’-]+", prompt[:focus.start()])[-3:]
        after = re.findall(r"[\w’-]+", prompt[focus.end():])[:3]
        prompt += "\nClassify this occurrence only: " + " ".join([*before, focus[0], *after])
        body = dict(model="local-editor", temperature=0, max_tokens=3, cache_prompt=True, grammar="root ::= " + " | ".join(json.dumps(option) for option in options),
                    messages=[dict(role="system", content=instructions), dict(role="user", content=prompt)])
        request = Request(endpoint, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        for attempt in range(4):
            try:
                with opener.open(request, timeout=360) as reply:
                    text = json.load(reply)["choices"][0]["message"]["content"].strip()
                return text if text in options else options[-1]
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(2)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        controls = [dict(expected=expected, source=source, reading=reading)
                    for (expected, source), reading in zip(tests, pool.map(read, [s for _, s in tests]), strict=True)]
        (CHECKS / f"{term}-context-controls.json").write_text(json.dumps(dict(method=method, controls=controls),
                                                                         ensure_ascii=False, indent=2) + "\n", "utf8")
        if not all(c["reading"] == c["expected"] for c in controls):
            raise ValueError(controls)
        with gzip.open(WORK / "ledger.json.gz", "rt", encoding="utf8") as stream:
            ledger = json.load(stream)
        assert ledger["sourceSha256"] == SOURCE_SHA
        units = ledger["units"]
        rows = []
        for idx, u in enumerate(units):
            src = u["source"]
            for occurrence in re.finditer(r"\b" + pattern + r"\b", src, re.I):
                context = [x["source"] for x in units[max(0, idx-1):idx+2] if x["id"] != u["id"] and x["chapter"] == u["chapter"]]
                mark = src[:occurrence.start()] + "[" + occurrence.group() + "]" + src[occurrence.end():]
                prompt = "Nearby: " + " / ".join(context)[:440] + "\nRead: " + mark
                rows.append((u["id"], occurrence.start(), digest(src), digest(prompt), prompt))
        with sqlite3.connect(CACHE / f"{term}-context.sqlite3") as db:
            db.execute("CREATE TABLE IF NOT EXISTS decisions(id TEXT, offset INTEGER, source TEXT, input TEXT, method TEXT, answer TEXT, PRIMARY KEY(id,offset,source,input,method))")
            seen = set(db.execute("SELECT id,offset,source,input FROM decisions WHERE method=?", (method,)))
            pending = [r for r in rows if r[:4] not in seen]
            for k in range(0, len(pending), jobs*5):
                batch = pending[k:k+jobs*5]
                for row, answer in zip(batch, pool.map(read, [r[4] for r in batch]), strict=True):
                    db.execute("INSERT OR REPLACE INTO decisions VALUES(?,?,?,?,?,?)", (*row[:4], method, answer))
                db.commit()
                print(k + len(batch), "of", len(pending), flush=True)
            results = {(i, o, s, h): answer for i, o, s, h, answer in db.execute(
                        "SELECT id,offset,source,input,answer FROM decisions WHERE method=?", (method,))}
            out = CHECKS / f"{term}-context-readings.jsonl.gz"
            with gzip.open(out.with_suffix(".part"), "wt", encoding="utf8") as f:
                for i, o, s, h, _ in rows:
                    f.write(json.dumps(dict(id=i, offset=o, sourceSha256=s, contextSha256=h, method=method,
                                            independentReading=results[i, o, s, h])) + "\n")
            out.with_suffix(".part").replace(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=19637)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--term",choices=["integral","modulus"],default="integral")
    options = parser.parse_args()
    run(options.port, options.jobs, options.term)
