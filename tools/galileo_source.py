"""Keep Salusbury's English and parse a separate, spelling-normalized reading."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import re
from tools import riemann_source as parser
from tools.riemann_language import wordnet

ROOT = Path(__file__).resolve().parents[1]
TITLE = "Dialogue Concerning the Two Chief World Systems"
PUBLIC_BOOK = ROOT / "Saves" / (TITLE + " - Four-Column Progressive Edition")
BOOK = Path(os.environ["VAYRSHEMON_GALILEO_STAGE"])/PUBLIC_BOOK.name if os.environ.get("VAYRSHEMON_GALILEO_STAGE") else PUBLIC_BOOK
WORK = BOOK / "Working"
CACHE = ROOT / ".local/galileo-dialogue"
SOURCE = ROOT / "Inputs/Sources" / ("Galileo Galilei - " + TITLE + ".txt")
SOURCE_SHA = "f8837ac836bd4ee5a10888681757c012c54e1d2bf31d076287389a4d376514bf"
SECTIONS = {0:"Title", 1:"Historical title page", 15:"Dedication", 21:"Author’s introduction",
            39:"First Dialogue", 1353:"Second Dialogue", 4483:"Third Dialogue",
            6001:"Fourth Dialogue", 6301:"Index"}
CUES = {"salv":"Salviati", "savl":"Salviati", "salviatus":"Salviati", "sagr":"Sagredo",
        "simp":"Simplicius", "simpl":"Simplicius"}
SYNTAX = CACHE / "syntax.jsonl.gz"
PLATES={1:115,2:276,3:407,4:454}
FIGURES={5237:325,5393:338,5793:383,5797:387}
# A range includes both faces when a long division or its explanation crosses the leaf.
FORMULAS={4892:(298,),4894:(298,),4896:(298,299),4902:(299,),4906:(300,),
          4910:(300,301),4914:(301,),4932:(303,),4936:(303,304),4940:(304,),
          4944:(304,305),4948:(305,),4952:(305,306),4954:(306,),4958:(306,),
          4962:(306,307),4966:(307,),4972:(307,308),4976:(308,),4980:(308,309),
          4996:(309,),5073:(315,316),5077:(316,),5081:(316,),5085:(316,317),
          5089:(317,),5093:(317,)}

@lru_cache(None)
def passage_readings():
    table={}
    for j,line in enumerate((WORK/"passage-readings.txt").read_text("utf8").splitlines(),1):
        if line.strip():
            n,source,analysis=line.split(" | ")
            table.setdefault(int(n),[]).append((source,analysis,"reading"+''.join(chr(97+int(d)) for d in str(j))))
    return table

def inventory():
    assert sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_SHA
    section = "Title"
    speaker = None
    for line, text in enumerate([TITLE] + SOURCE.read_text(encoding="utf-8-sig").splitlines()):
        if not text.strip():
            continue
        if line in SECTIONS:
            section = SECTIONS[line]
            speaker = None
        cue = CUES.get(text.lower().rstrip("., ")) if 39 <= line < 6301 else None
        if cue:
            speaker = cue
        yield dict(line=line, source=text, chapter=section, speaker=speaker, cue=cue)
        if line==0:
            yield dict(line=9000,source="Galileo Galilei",chapter=section,speaker=None,cue=None)
        if line==4359:
            witness=WORK/"Salusbury folios 236-237.txt"
            for j,restored in enumerate(witness.read_text("utf8").splitlines(),1):
                cue=CUES.get(restored.lower().rstrip("., "))
                if cue:speaker=cue
                yield dict(line=10000+j,source=restored,chapter=section,speaker=speaker,cue=cue,
                           witness="Salusbury 1661, folio "+("236" if j<=5 else "237"))

def pairs(text):
    return {w.split("=")[0]:w.split("=")[1] for w in text.split()}


@lru_cache(maxsize=1)
def marginal_spans():
    result={}
    for r in inventory():
        s=r["source"]
        stack=[]
        spans=[]
        for sign in re.finditer(r"[\[\]]",s):
            if sign[0]=="[":
                stack.append((sign.start(),bool(re.match(r"\[\s*Note\s*:",s[sign.start():],re.I))))
            elif stack:
                start,is_note=stack.pop()
                if is_note:spans.append((start,sign.end()))
        assert not any(note for _,note in stack),r["line"]
        if spans:result[r["line"]]=spans
    return result


def note_voice(u):
    """Describe the relation of an aligned passage to the printed margin."""
    a,b=u["sourceOffsets"]
    sections=marginal_spans().get(u["sourceLine"],())
    if any(lo<=a and b<=hi for lo,hi in sections):return "Marginal note"
    if any(lo<b and a<hi for lo,hi in sections):return "Includes a marginal note"
    return ""

SPELLING = pairs("""
&=and onely=only hath=has doth=does saith=says shew=show shewn=shown sheweth=shows
goeth=goes goest=go commeth=comes lyeth=lies lieth=lies seeth=sees maketh=makes
carrieth=carries trieth=tries flie=fly thou=thou thee=thee thy=thy ye=you
streight=straight neer=near neerer=nearer neerest=nearest thorow=through
coelestial=celestial coelestiall=celestial systeme=system systemes=systems
salviatus=Salviati sagredus=Sagredo galilaeus=Galileo galileus=Galileo
gailaeus=Galileo ptolomy=Ptolemy ptolomey=Ptolemy ptolome=Ptolemy
ptolomaick=Ptolemaic ptolomaean=Ptolemaic copernick=Copernican
salv=Salviati savl=Salviati sagr=Sagredo simp=Simplicius simpl=Simplicius
ecliptick=ecliptic zodiack=zodiac authour=author authours=authors dayes=days
alwayes=always knowledg=knowledge lesse=less glasse=glass wayes=ways easie=easy
errour=error errours=errors phaenomena=phenomena phaenomenon=phenomenon
superiour=superior inferiour=inferior alledged=alleged alledge=allege alledg=allege
neverthelesse=nevertheless unlesse=unless finde=find minde=mind mixt=mixed
opacous=opaque vertue=virtue satisfie=satisfy whil=while whilest=whilst
moneths=months monethly=monthly extream=extreme extreamly=extremely
perswade=persuade perswaded=persuaded encrease=increase encreasing=increasing
encreaseth=increases substractions=subtractions substraction=subtraction
phylosophy=philosophy phylosophers=philosophers philosophate=philosophize
mathematicks=mathematics geographick=geographic peripatetick=Peripatetic
peripateticks=Peripatetics mathematick=mathematical academick=academic
conceipt=conceit exactnesse=exactness propension=inclination aequinoctial=equinoctial
aequilibrium=equilibrium antient=ancient peece=piece cleer=clear imployed=employed
judg=judge orbe=orb reasonings=reasonings summe=sum habitude=relation
visive=visual observators=observers sectators=followers diversitie=diversity
generable=generable ingenerable=ingenerable concludent=conclusive projicient=thrower
tardity=slowness streights=straits suddain=sudden soever=soever aswell=as_well
semi-diameter=semidiameter yeer=year yeers=years neerly=nearly suddainly=suddenly
tvscany=Tuscany linceus=Lincean lyncaeus=Lincean interlocvtors=interlocutors
mdclxi=1661 semi=semi reasone=reason vpon=upon vnto=unto vnder=under
iupiter=Jupiter alway=always rayes=rays physicks=physics ballance=balance
equinoctiall=equinoctial philosophicall=philosophical phylosophical=philosophical
shewes=shows shews=shows shewing=showing shewed=showed encyclopedie=encyclopedia
reflexion=reflection refractions=refractions mens=men's earths=Earth's moons=moons
""")

@lru_cache(None)
def vocabulary():
    return wordnet()

@lru_cache(None)
def normal(word):
    low = word.lower().replace("ſ","s").replace("vv","w")
    if low in SPELLING:
        return SPELLING[low].replace("_"," ")
    known = vocabulary()
    if low in known:
        return low
    if low.endswith("eth") and len(low)>4:
        stem = low[:-3]
        for base in (stem, stem+"e", stem[:-1] if stem[-1:]==stem[-2:-1] else ""):
            if base in known:
                return base+("es" if base.endswith(("ch","sh","ss","x")) else "s")
    if low.startswith("v") and "u"+low[1:] in known:
        return "u"+low[1:]
    candidates = [low.replace("ick","ic"),low.replace("phylos","philos"),
                  low.replace("joyn","join"),low.replace("persw","persu"),
                  low.replace("nesse","ness"),low.replace("moneth","month")]
    if low.endswith(("all","full","nesse","nde","mme")) and len(low)>4:
        candidates.append(low[:-1])
    for val in candidates:
        if val != low and (val in known or val.rstrip("s") in known):
            return val
    return low

def normalize(text):
    # For each normalized character retain the interval it occupies in the transcription.
    out, offsets = [], []
    pattern = r"〈[^〉]+〉|[0-9•]+/[0-9•]+|\d+¼|\d+(?:gr\.?|m\.)(?![a-z])|[a-zA-Z]+['’][dt]\b|[A-Za-zÀ-ÿ]+|&|."
    for m in re.finditer(pattern,text):
        raw = m[0]
        if raw.startswith("〈"):
            val = {"〈 math 〉":"formulaomitted", "〈 in non-Latin alphabet 〉":"untranscribedscript",
                   "〈2 pages missing〉":"twomissingpages","〈1 page duplicate〉":"duplicatedpage"}.get(raw,"illegibletext")
        elif "/" in raw and raw!="/" or raw.endswith("¼") and raw[0].isdigit() or re.fullmatch(r"\d+(?:gr\.?|m\.)",raw):
            val="numeralexpression"
        elif re.fullmatch("[A-Za-z]+['’][dt]",raw):
            val=raw[:-2]+("d" if raw[:-2].endswith("e") else "ed")
        elif raw == "&" or raw.isalpha():
            val = normal(raw)
            if raw.istitle() and val.islower() and val not in vocabulary():
                val = val.capitalize()
        else:
            val = raw
        out.append(val)
        offsets.extend([(m.start(), m.end())] * len(val) if val!=raw else [(a,a+1) for a in range(m.start(),m.end())])
    return "".join(out), offsets

def parse_row(row):
    src=row["source"];n=row["line"];sentences=[]
    def prose(start,end):
        if not src[start:end].strip():return
        norm,offsets=normalize(src[start:end])
        for sent in parser.parse({"p":n,"parse":norm}):
            for t in sent:
                t[6],t[7]=start+offsets[t[6]][0],start+offsets[t[7]-1][1]
            sentences.append(sent)
    cursor=0
    for original,_,token in passage_readings().get(n,[]):
        a=src.index(original,cursor)
        prose(cursor,a)
        cursor=a+len(original)
        sentences.append([[token,token,"X","FW",0,"root",a,cursor]])
    prose(cursor,len(src))
    return sentences

def parse_all():
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = list(inventory())
    with ProcessPoolExecutor(12,initializer=parser.setup_parser) as pool, gzip.open(SYNTAX.with_suffix(".tmp"),"wt",encoding="utf8") as f:
        for row, sentences in zip(rows,pool.map(parse_row,rows,chunksize=4),strict=True):
            f.write(json.dumps([row["line"],sentences],ensure_ascii=False,separators=(",",":"))+"\n")
    SYNTAX.with_suffix(".tmp").replace(SYNTAX)
    print(len(rows),"source and title rows parsed")

if __name__ == "__main__":
    parse_all()
