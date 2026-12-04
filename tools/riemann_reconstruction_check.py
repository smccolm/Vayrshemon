"""Compare each blind English reconstruction with the supplied passage in both directions."""
import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path
import sqlite3
import time

from tools.riemann_source import CACHE, WORK


def run(device, threads, follow):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.set_num_threads(threads)
    weights = CACHE / "entailment"
    tokenizer = AutoTokenizer.from_pretrained(weights, local_files_only=True, use_fast=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        weights, local_files_only=True, use_safetensors=True,
        torch_dtype=torch.float16 if device == "cuda" else torch.float32,
    ).to(device).eval()
    method = sha256(Path(__file__).read_bytes() + (weights / "model.safetensors").read_bytes()).hexdigest()
    labels = model.config.id2label
    def compare(pairs):
        left, right = map(list, zip(*pairs))
        enc = tokenizer(left + right, right + left, padding=True, return_tensors="pt")
        if enc.input_ids.shape[1] > 512:
            raise ValueError("The complete pair exceeds the classifier's context")
        with torch.inference_mode():
            probs = model(**enc.to(device)).logits.float().softmax(-1).cpu().tolist()
        scores = [{labels[i]:round(x, 5) for i, x in enumerate(row)} for row in probs]
        return list(zip(scores[:len(left)], scores[len(left):], strict=True))

    controls = [
        ("The map sends the kernel to zero.", "The kernel is sent to zero by the map.", True),
        ("The order of the group is four.", "The group has four elements.", True),
        ("Every positive coefficient is finite.", "All positive coefficients are finite.", True),
        ("The subgroup need not be normal.", "The subgroup must be normal.", False),
        ("The height divides the degree.", "The degree divides the height.", False),
        ("Two points remain fixed.", "Three points remain fixed.", False),
        ("The norm is at most two.", "The norm is strictly less than two.", False),
        ("The value is necessarily nonzero.", "The value is zero.", False),
    ]
    measured = compare([(s, t) for s, t, _ in controls])
    check = [dict(source=s, reconstruction=t, equivalent=eq, sourceToReconstruction=a,
                  reconstructionToSource=b) for (s,t,eq),(a,b) in zip(controls,measured,strict=True)]
    path = WORK / "Editorial review" / "Checks" / "reconstruction-entailment-controls.json"
    path.write_text(json.dumps(dict(method=method, controls=check,
        interpretation="Diagnostic probabilities. The inversion and inequality controls test limits of this classifier."),
        ensure_ascii=False, indent=2)+"\n","utf8")
    with gzip.open(WORK / "ledger.json.gz", "rt", encoding="utf8") as stream:
        english = {u["id"]:u["source"] for u in json.load(stream)["units"]}
    with sqlite3.connect(CACHE / "second-reader.sqlite3", timeout=60) as inp, sqlite3.connect(
        CACHE / "reconstruction-entailment.sqlite3", timeout=60
    ) as dst:
        dst.execute("CREATE TABLE IF NOT EXISTS comparisons (id TEXT, source TEXT, gloss TEXT, back TEXT, method TEXT, result TEXT, PRIMARY KEY(id,source,gloss,back,method))")
        existing = set(dst.execute("SELECT id,source,gloss,back FROM comparisons WHERE method=?", (method,)))
        offset=0
        while True:
            found=list(inp.execute("SELECT rowid,id,source,gloss,result FROM evidence WHERE rowid>? ORDER BY rowid LIMIT 480",(offset,)))
            if not found:
                if not follow:break
                time.sleep(20)
                continue
            pending=[]
            for offset,uid,s,g,raw in found:
                back=json.loads(raw)["independentEnglish"]
                key=(uid,s,g,sha256(back.encode("utf8")).hexdigest())
                if key not in existing:
                    assert sha256(english[uid].encode("utf8")).hexdigest()==s,uid
                    pending.append((key,english[uid],back))
            pending.sort(key=lambda item:len(item[1])+len(item[2]))
            for start in range(0,len(pending),20):
                batch=pending[start:start+20]
                results=compare([(s,back) for _,s,back in batch])
                for (key,_,_), (forward,reverse) in zip(batch,results,strict=True):
                    result=dict(sourceToReconstruction=forward,reconstructionToSource=reverse)
                    dst.execute("INSERT OR REPLACE INTO comparisons VALUES (?,?,?,?,?,?)",(*key,method,json.dumps(result)))
                    existing.add(key)
                dst.commit()
            if pending: print(len(existing), "bidirectional reconstructions compared",flush=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--device",choices=["cuda","cpu"],default="cpu")
    parser.add_argument("--threads",type=int,default=6)
    parser.add_argument("--follow",action="store_true")
    options=parser.parse_args()
    run(options.device,options.threads,options.follow)
