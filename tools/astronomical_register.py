"""Install the source-cited Galileo vocabulary alongside the mathematical register."""
import json
from pathlib import Path

PACKAGE=Path(__file__).resolve().parents[1]/"data/language/astronomical-prose"


def load_into(language,package=PACKAGE):
    package=Path(package)
    entries=json.loads((package/"lexicon.json").read_bytes())["entries"]
    rules=json.loads((package/"grammar.json").read_bytes())["rules"]
    for key,new in entries.items():
        old=language.lexicon.get(key)
        if old:
            if any(old.get(field)!=new[field] for field in ("form","pos")):
                raise ValueError("Conflicting astronomical reading for "+key)
            if old.get("meaning")!=new["meaning"] and not (
                    old.get("meaning") in new.get("previousMeanings",[]) and
                    (old.get("example",{}).get("passage","").startswith("gal.") or
                     (old.get("origin")==new.get("origin")=="Galileo working edition" and
                      old.get("label")==new["label"]))):
                raise ValueError("Conflicting astronomical reading for "+key)
    for key,entry in entries.items():
        language.lexicon[key]={**language.lexicon.get(key,{}),**entry}
        language.glosses[key]=entry["label"]
    return rules
