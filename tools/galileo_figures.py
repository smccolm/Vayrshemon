"""File the original engraved plates and calculation leaves cited in the text."""
from hashlib import sha256
import json
import subprocess
from PIL import Image
from tools.galileo_source import BOOK,CACHE,WORK,PLATES,FIGURES,FORMULAS,ROOT

def make():
    witness=ROOT/"Inputs/Sources/Thomas Salusbury - Mathematical Collections and Translations/Tome I - 1661 illustrated facsimile.djvu"
    folder=BOOK/"Source figures"
    folder.mkdir(parents=True,exist_ok=True)
    items=[]
    leaves=sorted(set(PLATES.values())|set(FIGURES.values())|set().union(*FORMULAS.values())|{15,55,227,263,264})
    missing=[n for n in leaves if not (CACHE/f"scan-{n}.rgba").exists()]
    if missing:
        subprocess.run(["node",str(CACHE/"scan.mjs"),*map(str,missing)],cwd=ROOT,check=True)
    for n in leaves:
        role=next((f"Dialogue {d} plate" for d,p in PLATES.items() if p==n),None)
        role=role or {15:"Historical title",55:"Greek marginal note",227:"Florentine measures",263:"Restored folio 236",264:"Restored folio 237"}.get(n)
        role=role or ("Diagram" if n in FIGURES.values() else "Calculation")
        p=CACHE/f"scan-{n}.rgba"
        size=json.loads(p.with_suffix(".json").read_bytes())
        img=Image.frombytes("RGBA",size,p.read_bytes()).convert("RGB")
        dest=folder/f"{n:03} - {role}.png"
        if not dest.exists():
            img.save(dest,compress_level=5)
        with Image.open(dest) as again:
            assert again.size==img.size and again.convert("RGB").tobytes()==img.tobytes()
        items.append(dict(scanLeaf=n,role=role,file=dest.name,pixels=size,sha256=sha256(dest.read_bytes()).hexdigest()))
    (WORK/"facsimile-register.json").write_text(json.dumps(dict(source=str(witness.relative_to(ROOT)),
        sha256=sha256(witness.read_bytes()).hexdigest(),leaves=items),indent=1),"utf8")
    print(len(items),"facsimiles verified pixel for pixel")

if __name__=="__main__":
    make()
