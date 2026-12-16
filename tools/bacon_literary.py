"""Resume source-independent readings and compare each against the original in context."""

import json, gzip, re, time, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.request import Request, build_opener, ProxyHandler
from tools.bacon_source import CACHE, BOOK, ROOT, WORK
from tools.galileo_review import TAGS, LOCAL, digest

ARCHIVE = ROOT / "Saves/Archive/Previous editions/Before Bacon literary review" / BOOK.name
OLD = ARCHIVE / "Working"


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as f:
            return json.load(f)
    return json.loads(path.read_bytes())


def old():
    return read(OLD / "ledger.json.gz")["units"], read(OLD / "used-vocabulary.json.gz")


def ask(prompt, batch, limit):
    n = len(batch)
    schema = dict(
        type="object",
        properties={"readings": dict(type="array", items={"type": "string"}, minItems=n, maxItems=n)},
        required=["readings"],
    )
    content = "\n".join(f"{i + 1}. {v}" for i, v in enumerate(batch))
    body = dict(
        messages=[dict(role="system", content=prompt), dict(role="user", content=content)],
        temperature=0,
        seed=147,
        stream=False,
        max_tokens=limit * n + 20,
        response_format={"type": "json_schema", "json_schema": {"name": "reading", "schema": schema}},
    )
    token = (CACHE / "reader-key").read_text().strip()
    req = Request(
        LOCAL,
        json.dumps(body).encode(),
        {"Content-Type": "application/json", "Authorization": "Bearer " + token},
    )
    try:
        with build_opener(ProxyHandler({})).open(req, timeout=360) as r:
            msg = json.load(r)["choices"][0]
        out = json.loads(msg["message"]["content"])["readings"]
        if len(out) != n or any(not s.strip() for s in out):
            raise ValueError(out)
        return out
    except Exception:
        if n == 1:
            if limit < 170:
                return ask(
                    prompt + " Use one short phrase of at most forty English words. End it promptly.",
                    batch,
                    182,
                )
            raise
        i = n // 2
        return ask(prompt, batch[:i], limit) + ask(prompt, batch[i:], limit)


def process(phase, prompt, items, limit=92, batch=6):
    path = CACHE / (phase + ".jsonl")
    saved = {}
    if path.exists():
        for l in path.read_text("utf8").splitlines():
            if l.strip():
                k, h, result = json.loads(l)
                saved[k] = (h, result)
    pending = [
        (k, digest([prompt, v]), v) for k, v in items.items() if saved.get(k, [""])[0] != digest([prompt, v])
    ]
    print(phase, len(pending), "of", len(items), "pending", flush=True)

    def work(job):
        for attempt in range(3):
            try:
                return ask(prompt, [s for k, h, s in job], limit)
            except Exception as exc:
                if attempt == 2:
                    raise
                print("Retry", job[0][0], repr(exc)[:170], flush=True)
                time.sleep(3)

    with path.open("a", encoding="utf8") as f, ThreadPoolExecutor(12) as pool:
        groups = [pending[i : i + batch] for i in range(0, len(pending), batch)]
        jobs = {pool.submit(work, g): g for g in groups}
        for index, j in enumerate(as_completed(jobs)):
            try:
                results = j.result()
            except Exception as exc:
                print("Review gap", jobs[j][0][0], repr(exc)[:90], flush=True)
                continue
            for (k, h, _), value in zip(jobs[j], results, strict=True):
                saved[k] = (h, value)
                f.write(json.dumps([k, h, value], ensure_ascii=False) + "\n")
            f.flush()
            if index % 24 == 0:
                print(phase, len(saved), flush=True)
        for k, v in items.items():
            h = digest([prompt, v])
            if saved.get(k, [""])[0] == h:
                continue
            value = ask(prompt + " A single independent passage. Keep the answer brief.", [v], 160)[0]
            f.write(json.dumps([k, h, value], ensure_ascii=False) + "\n")
            f.flush()
            saved[k] = (h, value)
    return {k: saved[k][1] for k in items}


BLIND = (
    """Reconstruct the meaning of each numbered Vayrshemon passage in English, using just the given morphemes, endings and disambiguating senses. These are fragments from a philosophical book. Preserve imagery, force, numbers and logic. Retain even strange meanings implied by wrong word senses. Do not complete a fragment, guess the author or explain. Give one short plain English string for each in order, without numbers or commentary. """
    + TAGS
)
COMPARE = (
    """You are a literary copy editor comparing each passage from Francis Bacon's 1605 Advancement of Learning to its Vayrshemon construction and a blind English reading. Check the construction (C) against the source (S), using the back-translation (B) as a clue only. The old spelling, abrupt fragments, ellipses, note notices and unusual native word order are intentional. Check imagery, word senses, roles, argument, modality, negatives, quantities, and tone. A source 'then' can mean 'than'. Return one concise sentence per passage. Start with '=' and name a specific preserved detail if sound. Otherwise start with '!' and state exactly what should be corrected, including the intended sense. Do not cite problems confined to B when C is right. Use under 22 words each, in order. """
    + TAGS
)


def compact(u, lex, senses=True):
    out = []
    hints = {}
    for t in u["analysis"].split():
        k, _, ending = t.partition(":")
        if k not in lex:
            out.append(t)
            continue
        e = lex[k]
        label = e["label"]
        out.append(label + (":" + ending if ending else ""))
        if (
            senses
            and e["pos"] != "proper"
            and not k.startswith("unta_")
            and (k.startswith(("bac_", "kjv_", "gal_", "milton_", "hobbes_", "math_")) or "_" in k)
        ):
            gloss = e["meaning"].split('; "')[0]
            if len(gloss) > len(label) + 5:
                hints[label] = gloss[:75]
    return " ".join(out) + (" ~ " + "; ".join(k + "=" + v for k, v in hints.items()) if hints else "")


def run():
    units, lex = old()
    blind = process("blind", BLIND, {u["id"]: compact(u, lex) for u in units}, 90, 6)
    process(
        "comparison",
        COMPARE,
        {
            u["id"]: "S " + u["source"] + " | C " + compact(u, lex, False) + " | B " + blind[u["id"]]
            for u in units
        },
        78,
        6,
    )


if __name__ == "__main__":
    run()
