"""Construct independently checkable native alternatives for each historical passage."""
from collections import Counter,defaultdict
import gzip
import json
import re
from tools.galileo_revision import Editor,letters,plain,table
from tools.galileo_review import *
from tools.galileo_source import SYNTAX
from tools.galileo_register_choices import proposals,match_input
from tools.galileo_distinctions import CHOICES,rows as distinguished
from tools.galileo_recast import bank,for_editor
from tools.galileo_working import save

CANDIDATES=CACHE/"editorial-candidates.json.gz"
# The construction can consume more English than the source token at its anchor.
# Its separate components cannot each be judged as a translation of the anchor.
COMPOUND_READINGS={
    ("of","it"),("in","it"),("straight","line"),("and","other"),("so","far"),
    ("by","which"),("of","which"),("where","towards"),("with","it"),("i","seem"),
    ("backward","motion"),("as","well"),("that","to"),("mountain","quality"),
    ("again","take"),("circle","turn"),("false","argument"),("before","name"),
    ("half","day"),("half","night"),
}
MORPH={"present":"pr","pres":"pr","pst":"pa","past":"pa","fut":"fu","future":"fu","pass":"psv","passive":"psv",
       "active":"","plural":"pl","sg":"","sing":"","part":"m","adj":"m","acc":"a","gen":"g","dat":"d",
       "ability":"can","possib":"may","necessary":"must","necess":"must","impv":"imp","infinitive":"inf",
       "participle":"m","agent":"ag","nom":"","noun":"","verb":"","subj":"","subjunctive":"cond","conditional":"cond",
       "comparative":"","superlative":"","negation":"neg","pf":"perf","prs":"pr","ger":"cv","reflx":"refl",
       "sgn":"","nominal":"ev","conj":"","advly":"adv","negate":"neg","not":"neg",
       "dative":"d","accusative":"a","genitive":"g","locative":"loc","ablative":"abl",
       "instrumental":"ins","nominative":"","reflexive":"refl","necessity":"must"}
PREFERRED={"am":"be","is":"be","are":"be","was":"be","were":"be","been":"be","being":"be","has":"have","had":"have",
           "does":"do","did":"do","me":"i:a","we":"wepl","us":"wepl:a","he":"he","him":"he:a","her":"she:a",
           "our":"wepl:g","their":"they:g","his":"he:g","your":"you:g","its":"it:g","thou":"thou","thee":"thou:a",
           "than":"than","who":"who","themselves":"they:refl","she":"she","of":"of","not":"not","cannot":"can not",
           "caused":"cause","neither":"neither","didst":"do","earthly":"earthly","certainly":"certain:adv"}


def signatures(ed,complete):
    con=database()
    matched=known(con,"native_sense")
    changes={}
    roots={}
    rulings={h:(target,note) for h,old,label,target,note in table("galileo_dictionary_rulings.tsv")}
    for site,g,alt,context in proposals(complete):
        sig=(g[0],g[2],alt["label"],alt["definition"])
        if digest(sig) in rulings:
            target,note=rulings[digest(sig)]
            if target!="retain":changes[site]=(target,note)
            continue
        if sig not in roots:
            cand,v=match_input(ed,g,alt)
            if cand and digest(v) not in matched and complete:raise ValueError("incomplete dictionary comparison")
            chosen=matched.get(digest(v),0)
            if chosen:
                roots[sig]=cand[chosen-1]
            else:
                label=alt["label"].strip()
                root="gal_rev_"+(plain(label)[:45] or "sense")+"_"+letters(g[2]+" "+alt["definition"])
                pos={"PROPN":"proper","VERB":"verb","ADJ":"modifier","ADV":"adverb"}.get(g[2],"noun")
                roots[sig]=ed.add(root,label,pos,alt["definition"])
        changes[site]=(roots[sig],alt["definition"])
    return changes


def alternate_features(ed,key,tags):
    valid=set(ed.lang.suffix)|set(ed.lang.prefix)
    features=[]
    for raw in tags:
        t=MORPH.get(raw,raw)
        if t and t not in valid:raise ValueError("Unrecognized grammatical ending "+raw)
        if t and t not in features:features.append(t)
    if key in {"wepl","they","you"}:features=[t for t in features if t!="pl"]
    if "adj" in features and "m" in features:features.remove("adj")
    if any(t in features for t in ("imp","inf","cv")):
        features=[t for t in features if t not in {"pr","pa","fu","pp","prog","pprog","fp","gn"}]
    front=[t for t in features if t in {"psv","refl","caus","rec","neg","can","may","should","must","cond","perf"}]
    return list(dict.fromkeys(front+[t for t in features if t not in front]))


class Candidates:
    def __init__(self,complete):
        self.ed=Editor()
        self.changes=signatures(self.ed,complete)
        con=database()
        self.blind=known(con,"blind")
        self.comp=known(con,"comparison")
        self.recasts=known(con,"recast")
        dis=known(con,"authored_distinctions")
        self.dis={}
        for uid,j,k,item in distinguished():
            h=digest(item)
            if h not in dis:
                if complete:raise ValueError("missing occurrence ruling")
            else:self.dis[uid,j]=(CHOICES[k][dis[h]][0],CHOICES[k][dis[h]][1])
        self.complete=complete
        lems=defaultdict(Counter)
        with gzip.open(SYNTAX,"rt",encoding="utf8") as file:
            for line in file:
                for sent in json.loads(line)[1]:
                    for w,l,p,*_ in sent:lems[w.lower()][l.lower()]+=1
        self.lemma={w:c.most_common(1)[0][0] for w,c in lems.items()}

    def base(self,u):
        ed=self.ed;id_=u["id"]; old=TOKEN.findall(u["analysis"])
        parts=list(old);trace=ed.trace.get(id_)
        rulings=[]
        if trace:
            slots_by_span=defaultdict(list)
            for token,lo,hi,*_ in trace:
                slots_by_span[lo,hi].append(token.partition(":")[0])
            protected={span for span,words in slots_by_span.items() if tuple(words) in COMPOUND_READINGS}
            for i,t in enumerate(old):
                if t.split(":")[0] not in ed.old:continue
                site=id_,i+1
                decision=self.dis.get(site)
                target=ed.contextual(u,i+1,t,trace[i])
                if target:reason="Contextual reading of “"+ed.source[u["sourceLine"]][trace[i][1]:trace[i][2]]+"”."
                elif tuple(trace[i][1:3]) in protected or (
                        t.partition(":")[0]=="gal_fixedstar" and
                        re.match(r"\s+stars?\b",ed.source[u["sourceLine"]][trace[i][2]:],re.I)):continue
                elif decision:
                    target,reason=decision
                elif site in self.changes:target,reason=self.changes[site]
                if target:
                    new=ed.changed_slot(t,target,u["source"],trace[i],ed.source[u["sourceLine"]])
                    if new!=t:
                        parts[i]=new
                        rulings.append([i+1,t,new,reason])
            idioms=ed.idioms(u,trace,parts)
            for i,t in enumerate(old):
                if parts[i]!=t:continue
                new=ed.literal_endings(t,trace[i],ed.source[u["sourceLine"]])
                if new!=t:
                    parts[i]=new
                    rulings.append([i+1,t,new,"The source name, figure letter or connective does not take a finite verb ending here."])
        else:idioms=[]
        text=" ".join(p for p in parts if p)
        manual=ed.manual.get(id_)
        if manual:text=ed.expression(manual[0],u["source"])
        return text,parts,rulings,idioms,(manual[1] if manual else None)

    def recast(self,u,parts,draft,lex=None):
        ed=self.ed
        source_lex=ed.old if lex is None else lex
        vocabulary,encoded=bank(u,source_lex)
        printed_numbers=defaultdict(list)
        for alias,key in vocabulary.items():
            if key.startswith("unta_") and source_lex[key]["label"].isdigit():
                printed_numbers[source_lex[key]["label"]].append(alias)
        old=TOKEN.findall(u["analysis"])
        native=defaultdict(list)
        for j,raw in enumerate(encoded):
            if raw.partition(":")[0] in vocabulary and parts[j]:
                native[raw.partition(":")[0]].append(parts[j])
        by_source=defaultdict(list)
        for j,t in enumerate(ed.trace.get(u["id"],[]) if lex is None else []):
            if parts[j] and t[4] in {"VERB","NOUN","ADJ","ADV","PROPN"} and t[0].partition(":")[0] in ed.old:
                word=ed.source[u["sourceLine"]][t[1]:t[2]].lower().strip(" .,")
                by_source[word].append(parts[j]);by_source[t[3]].append(parts[j])
        consumed=Counter();out=[]
        endings=set(ed.lang.suffix)|set(ed.lang.prefix)|set(MORPH)
        def join_ending(match):
            return ":"+match[1] if match[1] in endings else match[0]
        draft=re.sub(r"(?<=\w)\s+:([a-z_]+)\b",join_ending,draft.lower())
        # A bare grammatical tag following punctuation has no host word.
        if any(m[1] in endings for m in re.finditer(r"(?<!\w):([a-z_]+)\b",draft)):
            raise ValueError("Inflection without a lexical host")
        for match in re.finditer(r"[\w]+(?:[:][a-z_]+)*|[^\s\w]",draft):
            term=match[0]
            if term in {".",",",";",":","?","(",")","[","]","—"}:
                out.append(term)
                continue
            w,_,suffix=term.partition(":")
            if w.isdigit() and len(printed_numbers.get(w,[]))==1:
                w=printed_numbers[w][0]
            if w in {"a","an","the"} and w not in vocabulary:continue
            if w in {"-","'","’",'"','*'}:continue
            if w=="!":out.append(".");continue
            if not w or w.isdigit() or not w.replace("_","").isalpha():raise ValueError("Unbound sign or numeral "+term)
            tags=suffix.split(":") if suffix else []
            candidates=native.get(w,[])
            if candidates:
                entry=candidates[min(len(candidates)-1,consumed[w])]
                consumed[w]+=1
                # Keep every stem of a corrected multiword sense. The recast supplies its outer inflections.
                sequence=entry.split()
                final=sequence[-1].split(":")[0]
            else:
                seq=PREFERRED.get(w)
                if not seq and w in by_source:
                    seq=by_source[w][0].split(":")[0]
                if not seq:
                    lemma=self.lemma.get(w,w)
                    pos="VERB" if set(tags)&{"pr","pa","fu","imp","psv","cv","inf"} else "ADJ" if "m" in tags else "NOUN"
                    if w.startswith(("fig_","qty_")):raise ValueError("Unbound reference "+w)
                    if "_" in w and not w.startswith("name_") and not ed.reg.known_form(w,pos) and w not in ed.lang.lexicon:
                        if w in ALIAS_FOR_RECAST:seq=ed.expression(ALIAS_FOR_RECAST[w],u["source"])
                        else:seq=ed.expression(w.replace("_"," "),u["source"])
                    else:seq=ed.root(lemma if lemma!=w and not ed.reg.known_form(w,pos) else w,pos,u["source"])
                sequence=seq.split()
                final,*extra=sequence[-1].split(":")
                tags=extra+tags
            if "gal_reading_" in " ".join(sequence):raise ValueError("Unidentified new root "+term)
            marks=alternate_features(ed,final,tags)
            sequence[-1]=":".join([final,*marks])
            out.extend(sequence)
        analyzed=" ".join(out)
        compiled=ed.lang.compile(analyzed)
        old_numbers=Counter(k for k in u["keys"] if k.startswith("unta_"))
        new_numbers=Counter(k for k in compiled["keys"] if k.startswith("unta_"))
        # A candidate cannot silently change, lose or duplicate an original Unta reading.
        corrected_keys=ed.lang.compile(" ".join(parts))["keys"]
        base_nums=Counter(k for k in corrected_keys if k.startswith("unta_"))
        if new_numbers not in (old_numbers,base_nums):raise ValueError("quantity correspondence")
        for prefix in ("gal_label_","gal_facsimile","gal_formulaomitted","gal_illegibletext"):
            if Counter(k for k in corrected_keys if k.startswith(prefix))!=Counter(k for k in compiled["keys"] if k.startswith(prefix)):
                raise ValueError("source identification")
        if len(compiled["keys"])<max(1,.52*len(u["keys"])) or len(compiled["keys"])>2*len(u["keys"])+3:
            raise ValueError("unwarranted contraction or expansion")
        return analyzed

    def passage(self,i,u):
        ed=self.ed; direct=literal(u); blind=self.blind.get(digest(blind_input(u,ed.old)))
        c=self.comp.get(digest(comparison_input(ed.units,i,ed.old,blind))) if blind and not direct else None
        if self.complete and (not blind or not(direct or c)):raise ValueError(("unreviewed",u["id"]))
        base,parts,rulings,idioms,manual=self.base(u)
        ed.lang.compile(base)
        alternate=None;rejected=None
        if c and c["action"]=="amend" and not manual:
            draft=self.recasts.get(digest(for_editor(u,ed.old,blind,c["reason"])))
            if not draft and self.complete:raise ValueError(("missing recast",u["id"]))
            if draft:
                try:alternate=self.recast(u,parts,draft)
                except (ValueError,KeyError,IndexError) as exc:rejected=str(exc)
        return dict(id=u["id"],base=base,variant=alternate,blind=blind,comparison=c or direct,
                    contextual=rulings,idioms=idioms,authored=manual,declinedVariant=rejected)

ALIAS_FOR_RECAST={"rotation_axis":"gal_phy_axial_line","right_angle":"hobbes_right_angle","visible_disk":"gal_phy_apparent_disk",
    "fixed_star":"gal_fixedstar","circular_motion":"round:m motion","straight_line":"straight:m line","world_system":"gal_worldsystem"}


def prepare(complete=True):
    builder=Candidates(complete)
    result=[builder.passage(i,u) for i,u in enumerate(builder.ed.units)]
    ed=builder.ed
    needed={k for r in result for s in (r["base"],r["variant"]) if s for k in ed.lang.compile(s)["keys"]}
    lex={k:dict(ed.lang.lexicon[k],label=ed.lang.glosses.get(k,k)) for k in needed}
    target=CANDIDATES if complete else CACHE/"candidate-preview.json.gz"
    parallel={margin:indexes.split(",") for margin,indexes,_,_ in table("galileo_parallel_readings.tsv")}
    import os
    temporary=target.with_name(f".{target.stem}-{os.getpid()}.json.gz")
    save(temporary,dict(units=result,lexicon=lex,numbers=ed.reader.nums,complete=complete,
                        dictionaryRulings=table("galileo_dictionary_rulings.tsv"),parallelPassages=parallel))
    temporary.replace(target)
    print(len(result),"source passages;",sum(bool(r["variant"]) for r in result),"alternative constructions")


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--partial",action="store_true")
    args=p.parse_args();prepare(not args.partial)
