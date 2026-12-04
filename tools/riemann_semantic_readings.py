"""Read the English against the literal construction gloss with a local language model.

The resulting paraphrases and proposed corrections are evidence for the editor.
Each reading is bound to the exact source, gloss, instructions and model.
"""
import argparse
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import time

from tools.riemann_source import CACHE, SOURCE_SHA, WORK

MODEL = "Qwen/Qwen2.5-7B-Instruct"
MODEL_DIR = CACHE / "semantic-reader"
CHECKS = WORK / "Editorial review" / "Checks"
BACKTRANSLATE = """You are an interlinear translator. Reconstruct the whole mathematical statement in plain English solely from its word-by-word gloss. No original English is available. Preserve every constraint, argument and action, including strength, negation and operand order. The gloss often uses subject-object-verb order. acc. marks the object, gen. possession, mod. a modifier, pl. plural, pass. passive voice, prs.simple. a statement, imp. a command, irr. conditional. For example 'x(acc.) · by · y · divide(imp.)' means 'Divide x by y.' 'some' means some; 'each' means every. Bare 'can' expresses possibility; 'not' negates. Answer with the reading only."""
INSTRUCTIONS = """Compare each English mathematical passage with its literal Vayrshemon construction gloss. Both are supplied. The gloss uses subject-object-verb order, omits articles, and labels inflections. acc. marks an object, gen. possession, mod. a modifier, pl. plural, pass. passive, prs.simple. a statement, imp. a command, irr. conditional. Numerals may be written as digits. Preserve quantifiers, operands, exponents, distinctions between terms, scope, argument roles and force. A reordering or synonymous description that preserves meaning is valid. Ignore the truth of the author's mathematical assertions.
An independent reconstruction of the gloss is supplied. Compare it to the original in BOTH directions. If they differ, inspect the gloss itself to decide which reading its words support. In particular, "all", "some", "any" and "exactly one" have different force. A modifier directly preceding a noun applies to that noun. An explicitly marked imp. is an imperative. Never assume the supplied original and gloss agree. On one line begin = and give a short, concrete English reading of the gloss if it preserves the source. Otherwise begin ! and name the exact semantic error and its correction. Use at most 24 words. Do not give background."""


def digest(value):
    return sha256(value.encode("utf8")).hexdigest()


def model_revision():
    metadata = MODEL_DIR / ".cache/huggingface/download/config.json.metadata"
    return metadata.read_text("utf8").splitlines()[0]


def examples():
    return [
        ("equal", "Divide the norm by the square of the degree.",
         "norm(acc.) · by · square · of · degree · divide(imp.)."),
        ("different", "Divide the norm by the square of the degree.",
         "square · of · degree(acc.) · by · norm · divide(imp.)."),
        ("equal", "The character cannot vanish on a unit.",
         "character · not · on · unit · vanish(can,prs.simple.)."),
        ("different", "The character cannot vanish on a unit.",
         "character · on · unit · vanish(can,prs.simple.)."),
        ("equal", "Choose the least prime above the bound.",
         "least(mod.) · prime · above · bound · choose(imp.)."),
        ("different", "Each vector has norm one.",
         "some · vector · norm · 1 · have(prs.simple.)."),
        ("different", "The eigenvalue is at most one half.",
         "eigenvalue · at least · 1/2 · be(prs.simple.)."),
        ("different", "The trace is the sum of the diagonal entries.",
         "trace · product · of · diagonal(mod.) · entry(pl.) · be(prs.simple.)."),
        ("equal", "A nonzero coefficient determines the sign.",
         "nonzero(mod.) · coefficient · sign(acc.) · determine(prs.simple.)."),
        ("different", "The kernel vanishes if the determinant is a unit.",
         "kernel · vanish(prs.simple.) · only if · determinant · unit · be(prs.simple.)."),
    ]


def run(batch_size, controls_only, limit):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" else torch.float32
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(MODEL_DIR, local_files_only=True, torch_dtype=dtype,
                                                 attn_implementation="sdpa").to(device).eval()
    revision = model_revision()
    method = digest(Path(__file__).read_text("utf8") + MODEL + revision)

    @torch.inference_mode()
    def generate(task, contents, max_tokens, demonstrations=()):
        prompts = [tokenizer.apply_chat_template([
            {"role":"system","content":task},
            *demonstrations,
            {"role":"user","content":content},
        ],tokenize=False,add_generation_prompt=True) for content in contents]
        inputs = tokenizer(prompts, return_tensors="pt", padding=True).to(device)
        generated = model.generate(**inputs, do_sample=False, max_new_tokens=max_tokens,
                                   pad_token_id=tokenizer.pad_token_id)
        readings = tokenizer.batch_decode(generated[:,inputs.input_ids.shape[1]:], skip_special_tokens=True)
        return [r.strip().replace("\n"," ") for r in readings]

    def read(batch):
        grammar_demo=({"role":"user","content":"greatest(mod.) · integer · below · height · take(imp.)."},
                      {"role":"assistant","content":"Take the greatest integer below the height."})
        back=generate(BACKTRANSLATE,[u["gloss"] for u in batch],128,grammar_demo)
        comparison_demo=(
            {"role":"user","content":"Original: All primes divide the index.\nIndependent English reading: A prime divides the index.\nConstruction gloss: some · prime · index(acc.) · divide(prs.simple.)."},
            {"role":"assistant","content":"! The gloss requires only one prime; the original requires every prime."},
            {"role":"user","content":"Original: Take the longest vector.\nIndependent English reading: Take the longest vector.\nConstruction gloss: longest(mod.) · vector(acc.) · take(imp.)."},
            {"role":"assistant","content":"= Take a vector of maximal length."})
        compared=generate(INSTRUCTIONS,["Original: "+u["source"]+"\nIndependent English reading: "+r+
                          "\nConstruction gloss: "+u["gloss"] for u,r in zip(batch,back,strict=True)],56,comparison_demo)
        return [(r,b) for r,b in zip(compared,back,strict=True)]

    controls = [dict(expected=tag,source=source,gloss=gloss) for tag,source,gloss in examples()]
    for control, (result, back) in zip(controls,read(controls),strict=True):
        control["reading"]=result
        control["independentEnglish"]=back
        control["matched"]=result.startswith("=" if control["expected"]=="equal" else "!")
        print(control["expected"],back,"|",result,flush=True)
    check = dict(model=MODEL,revision=revision,method=method,controls=controls)
    CHECKS.mkdir(parents=True, exist_ok=True)
    (CHECKS/"semantic-controls.json").write_text(json.dumps(check,ensure_ascii=False,indent=1)+"\n","utf8")
    if controls_only:
        return
    # False alarms are retained with their original text for review. A reader
    # that accepts the inverted operand order, sign, quantifier or inequality
    # cannot discriminate the meanings involved in the full comparison.
    if any(not c["matched"] for c in controls[:7] if c["expected"]=="different"):
        raise ValueError("Semantic comparison missed a controlled alteration")

    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as stream:
        ledger=json.load(stream)
    assert ledger["sourceSha256"]==SOURCE_SHA
    units=ledger["units"]
    connection = sqlite3.connect(CACHE/"semantic-readings.sqlite3")
    connection.execute("CREATE TABLE IF NOT EXISTS readings (id TEXT, source TEXT, gloss TEXT, method TEXT, result TEXT NOT NULL, PRIMARY KEY (id,source,gloss,method))")
    cache = {(i,s,g):r for i,s,g,r in connection.execute("SELECT id,source,gloss,result FROM readings WHERE method=?", (method,))}
    keys = {u["id"]:(u["id"],digest(u["source"]),digest(u["gloss"])) for u in units}
    pending = [u for u in units if keys[u["id"]] not in cache]
    if limit is not None:
        pending = pending[:limit]
    pending.sort(key=lambda u:len(u["source"])+len(u["gloss"]))
    since=time.monotonic()
    for start in range(0,len(pending),batch_size):
        batch=pending[start:start+batch_size]
        for u, (comparison, back) in zip(batch,read(batch),strict=True):
            key=keys[u["id"]]
            result=json.dumps({"assessment":comparison,"independentEnglish":back},ensure_ascii=False)
            connection.execute("INSERT OR REPLACE INTO readings VALUES (?,?,?,?,?)", (*key,method,result))
            cache[key]=result
        connection.commit()
        if start//batch_size%20==0:
            print(f"{min(start+batch_size,len(pending))}/{len(pending)} additional passages in {time.monotonic()-since:.1f}s",flush=True)
    connection.close()
    if all(key in cache for key in keys.values()):
        dest=CHECKS/"semantic-readings.jsonl.gz"
        stage=dest.with_suffix(".part")
        with gzip.open(stage,"wt",encoding="utf8") as out:
            out.write(json.dumps(dict(model=MODEL,revision=revision,method=method,sourceSha256=SOURCE_SHA,
                                      backtranslationInstructions=BACKTRANSLATE,instructions=INSTRUCTIONS),ensure_ascii=False)+"\n")
            for u in units:
                ident,source,gloss=keys[u["id"]]
                out.write(json.dumps(dict(id=ident,chapter=u["chapter"],sourceSha256=source,glossSha256=gloss,
                                          **json.loads(cache[(ident,source,gloss)])),ensure_ascii=False)+"\n")
        stage.replace(dest)
        print(f"Wrote {len(units)} passage comparisons",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--batch-size",type=int,default=32)
    parser.add_argument("--controls-only",action="store_true")
    parser.add_argument("--limit",type=int)
    options=parser.parse_args()
    run(options.batch_size,options.controls_only,options.limit)
