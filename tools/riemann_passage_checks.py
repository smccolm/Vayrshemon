"""Independent linguistic checks for the source and literal construction gloss.

Run with transformers and torch. Only public classifier weights belong in CACHE.
Results are diagnostic measurements, independent of the editorial decision ledger.
"""
import argparse
import gzip
from hashlib import sha256
import json
import re

from tools.riemann_source import CACHE, SOURCE_SHA, WORK

CHECKS = WORK / "Editorial review" / "Checks"
MODELS = {"pos": "vblagoje/bert-english-uncased-finetuned-pos",
          "entailment": "cross-encoder/nli-deberta-v3-base"}


def gloss_words(gloss):
    # Preserve logical and morphological operators which don't have their own root.
    def features(m):
        tags = m[1].replace(".", "").split(",")
        translations = {"may":"may", "can":"can", "cond":"would", "should":"should",
                        "must":"must", "fut":"will", "pass":"passive", "imp":"imperative"}
        return " " + " ".join(translations[t] for t in tags if t in translations)
    return " ".join(re.sub(r"\(([^()]*)\)",features,gloss).replace(" · "," ").split())


def run(which, device=None, threads=None):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoModelForTokenClassification, AutoTokenizer

    model_path = CACHE / which
    tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True, use_fast=True)
    model_type = AutoModelForTokenClassification if which=="pos" else AutoModelForSequenceClassification
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    if threads is not None:
        torch.set_num_threads(threads)
    dtype = torch.float16 if device=="cuda" else torch.float32
    model = model_type.from_pretrained(model_path,local_files_only=True,use_safetensors=True,
                                        torch_dtype=dtype).to(device).eval()
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as stream:
        ledger=json.load(stream)
    assert ledger["sourceSha256"]==SOURCE_SHA
    units=sorted(ledger["units"],key=lambda u:len(u["source"])+(len(u["gloss"]) if which=="entailment" else 0))
    labels=model.config.id2label
    CHECKS.mkdir(parents=True,exist_ok=True)
    dest = CHECKS / (which+".jsonl.gz")
    stage = dest.with_suffix(".part")
    weights_hash=sha256((model_path/"model.safetensors").read_bytes()).hexdigest()
    previous={}
    if which=="entailment" and dest.is_file():
        with gzip.open(dest,"rt",encoding="utf8") as old:
            meta=json.loads(next(old))
            if meta["model"]==MODELS[which] and meta["weightsSha256"]==weights_hash and meta["sourceSha256"]==SOURCE_SHA:
                previous={(r["id"],r["glossSha256"]):r for r in map(json.loads,old)}
    total=0
    with torch.inference_mode(), gzip.open(stage,"wt",encoding="utf8",compresslevel=3) as out:
        def write(obj):
            out.write(json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n")
        write(dict(model=MODELS[which],weightsSha256=weights_hash,
                   sourceSha256=SOURCE_SHA, purpose="Independent diagnostic; no automatic approval of passages."))
        for start in range(0,len(units),40):
            batch=units[start:start+40]
            if previous:
                missing=[]
                for u in batch:
                    key=(u["id"],sha256(u["gloss"].encode()).hexdigest())
                    if key in previous:
                        write(previous[key])
                        total+=1
                    else:
                        missing.append(u)
                batch=missing
                if not batch:continue
            sources=[u["source"] for u in batch]
            if which=="pos":
                enc=tokenizer(sources,padding=True,return_offsets_mapping=True,return_tensors="pt")
                offsets=enc.pop("offset_mapping").tolist()
                words=[enc.word_ids(i) for i in range(len(batch))]
            else:
                glosses=[gloss_words(u["gloss"]) for u in batch]
                enc=tokenizer(sources+glosses,glosses+sources,padding=True,return_tensors="pt")
            assert enc.input_ids.shape[1]<=512, batch[-1]["id"]
            probs=model(**enc.to(device)).logits.float().softmax(dim=-1).cpu()
            if which=="pos":
                conf, classes = probs.max(-1)
                for i,u in enumerate(batch):
                    seen=set()
                    tokens=[]
                    for j,(word,(a,b)) in enumerate(zip(words[i], offsets[i])):
                        if word is None or word in seen: continue
                        seen.add(word)
                        end=j+1
                        while end<len(words[i]) and words[i][end]==word:end+=1
                        tokens.append([a,offsets[i][end-1][1],labels[classes[i,j].item()],round(conf[i,j].item(),3)])
                    write({"id":u["id"],"p":u["sourceParagraph"],"offset":u["sourceOffsets"][0],"tokens":tokens})
            else:
                for i,u in enumerate(batch):
                    record={"id":u["id"],"glossSha256":sha256(u["gloss"].encode()).hexdigest()}
                    for key,row in (("sourceToGloss",probs[i]),("glossToSource",probs[len(batch)+i])):
                        record[key]={labels[j]:round(v,4) for j,v in enumerate(row.tolist())}
                    write(record)
            total+=len(batch)
            if total%4000==0:print(which,total,flush=True)
    assert total==len(units)
    stage.replace(dest)
    print(which,total,"written",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=MODELS)
    parser.add_argument("--device",choices=["cpu","cuda"])
    parser.add_argument("--threads",type=int)
    options=parser.parse_args()
    run(options.mode,options.device,options.threads)

