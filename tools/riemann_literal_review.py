"""Check exact lexical and inflectional correspondences in short clauses and headings."""
from collections import Counter
from functools import lru_cache
import gzip
import json
import re

from tools.riemann_clause_comparison import sentences_for
from tools.riemann_source import SOURCE_SHA, WORK
from tools.riemann_local_comparison import digest
from tools.riemann_language import RES

ALIASES={
    "that_object":"that", "defined_rule":"rule", "infinitesimal_thickness":"thickness",
    "zero_of_function":"zero", "root_of_unity":"root of unity", "indexed_family":"family",
    "absolute_value":"absolute value", "finite_part":"finite part","test_function":"test function",
    "number_field":"number field","real_part":"real part","half_plane":"half plane",
    "lie_algebra":"lie algebra","for_every":"for every","for_all":"for all","at_most":"at most",
    "at_least":"at least","inner_product":"inner product","degree_of_a_polynomial":"degree",
    "cutoff_transition":"transition","act_on":"act","algebraic_cancellation":"cancel",
    "isolate":"extract","prescribed_signature_coefficient":"signature coefficient",
    "have":"have","wepl":"we","damei_correct":"correct","divide":"divide",
}
NUMBER_NAMES=("zero","one","two","three","four","five","six","seven","eight","nine","ten","eleven","twelve")
ORDINALS=("zeroth","first","second","third","fourth","fifth","sixth","seventh","eighth","ninth","tenth","eleventh","twelfth")
MODAL_TAGS={"imp","gn","fu","perf","pp","pa"}
COMMANDS=set("""add adjoin allow apply average bound calculate call cancel choose combine compare compute consider
construct count define denote divide equip evaluate extend fix form forget give group identify impose include index
insert integrate invert keep label let lift make mark move multiply name normalize number obtain pair place project
put raise read recall remove repeat replace restrict retain return separate set solve split subtract sum suppose take
test use verify write""".split())


def target_word(token,occurrences=None):
    key,*features=token.split(":")
    if occurrences and key in occurrences:
        return [(occurrences[key],features)]
    if key in (".",",","?"):return [(key,features)]
    if "/" in key or "'" in key:return []
    n=re.fullmatch(r"unta_(cardinal|ordinal)_([a-j]+)_over_b(?:_digits)?",key)
    if n:
        val=int(n[2].translate(str.maketrans("abcdefghij","0123456789")))
        return [(("ord" if n[1]=="ordinal" else "num")+str(val),features)]
    if key.startswith("unta_"):return []
    if key=="it" and features==["g"]:return [("its",[])]
    if key=="it" and features==["pl","g"]:return [("their",[])]
    if key=="it" and features==["pl"]:return [("they",[])]
    key=key.removeprefix("math_").removeprefix("name_")
    label=ALIASES.get(key,key)
    # Compound headwords whose English spelling consists of exactly these
    # words are checked word-by-word against the complete source phrase.
    if "_" in label:label=label.replace("_"," ")
    pieces=label.split()
    return [(t,features if i==len(pieces)-1 else []) for i,t in enumerate(pieces)]


def english(w):
    surface=w[0].casefold()
    candidates={surface,w[1].casefold()}
    if surface in NUMBER_NAMES:candidates={"num"+str(NUMBER_NAMES.index(surface))}
    if surface in ORDINALS:candidates={"ord"+str(ORDINALS.index(surface))}
    if surface.isdecimal():candidates={"num"+surface}
    return candidates


def pair_ok(s,t):
    word,marks=t
    if isinstance(word,tuple):
        spelling,offset=word
        if s[6]!=offset or s[0].casefold()!=spelling:return False
    elif word not in english(s):return False
    surface=s[0].casefold()
    if "pl" in marks and s[3] not in {"NNS","NNPS"} and surface not in ("data","sheep"):return False
    if s[3] in {"NNS","NNPS"} and "pl" not in marks:return False
    if set(marks)-{"pl","a","m","psv","ev","cv","adv"}:return False
    if "m" in marks and s[2] in {"NOUN","PROPN"} and s[5] not in {"amod","compound","nmod","flat"}:
        return False
    if "a" in marks and s[5].startswith(("nsubj","csubj")):return False
    if s[2] in {"VERB","AUX"} and s[3] in {"VBN","VBD"} and not set(marks)&{"psv","m"}:return False
    if surface.endswith("ing") and s[2]=="VERB" and not set(marks)&{"ev","cv","m"}:return False
    if set(marks)&{"ev","cv"} and s[2] not in {"VERB","AUX"} and not surface.endswith("ing"):return False
    if "psv" in marks and s[3] not in {"VBN","VBD","JJ"}:return False
    return True


def compare(source_tokens,analysis,kind,occurrences=None):
    s=[w for w in source_tokens if w[0].casefold() not in ("a","an","the") and w[0] not in (".","?")]
    t=[]
    for tok in analysis.split():
        if tok in (".","?"):continue
        # An English homograph alone cannot distinguish these technical senses.
        if tok.split(":")[0] not in (occurrences or {}) and tok.split(":")[0] in {"math_integral","math_argument","math_primitive","math_modulus",
                                  "math_partial_operation","math_reduction","math_characteristic",
                                  "math_order","math_normal","math_field","math_power","math_prime"}:
            return
        words=target_word(tok,occurrences)
        if not words:return
        t.extend(words)
    if not s or len(s)!=len(t):return
    if len(s)>46 or any(w[0] in (",",";") for w in s):return
    finite=[i for i,(k,marks) in enumerate(t) if set(marks)&MODAL_TAGS]
    if kind not in ("prose","Heading1","Contentsentry") and not finite:
        # A relative clause, a negation or a conditional needs its own comparison.
        if any(w[3] in {"VBP","VBZ","VBD","MD","WDT","WP"} for w in s):return
        if any(ts[1] and "ev" in ts[1] and i!=0 for i,ts in enumerate(t)):return
        if all(pair_ok(a,b) for a,b in zip(s,t,strict=True)):
            return "Nominal heading. The lexical heads, dependents and number markings agree in order."
        return
    if len(finite)!=1 or kind!="prose":return
    j=finite[0];verb,features=t[j]
    if s[0][0].casefold()=="let" and t[0]==("let",["imp"]):
        inf=[i for i,(_,tags) in enumerate(t) if tags==["inf"]]
        if len(inf)!=1:return
        idx=inf[0];predicate=t[idx][0]
        verbpos=[i for i,w in enumerate(s) if i>1 and predicate in english(w) and w[3] in ("VB","VBP")]
        if len(verbpos)!=1:return
        k=verbpos[0]
        if idx not in (k,len(t)-1):return
        args=t[1:idx]+t[idx+1:]
        src=s[1:k]+s[k+1:]
        if not any("a" in marks for _,marks in args[:k-1]):return
        if any(w[3] in ("MD","WDT","WP","VBZ","VBD") for w in src):return
        if all(pair_ok(w,v) for w,v in zip(src,args,strict=True)):
            return "Stipulation. Let governs "+str(predicate)+"; the head and every complement match the ordered source expressions."
        return
    if features==["imp"] and s[0][0].casefold() in COMMANDS and verb in english(s[0]) and j in (0,len(t)-1):
        args=t[:j]+t[j+1:]
        if all(pair_ok(a,b) for a,b in zip(s[1:],args,strict=True)):
            if verb=="call" and any("a" in a[1] for a in args[1:]):return
            return "Imperative "+verb+". The patient and remaining complements occur in the source order."
        return
    if features!=["gn"]:return
    heads=[i for i,w in enumerate(s) if verb in english(w) and w[3] in ("VBZ","VBP")]
    if len(heads)!=1:return
    k=heads[0]
    if k==0 or j not in (k,len(t)-1):return
    left=t[:j]+t[j+1:];right=s[:k]+s[k+1:]
    if any("a" in b[1] for b in left[:k]):return
    if any(w[3] in {"VBZ","VBP","VBD","MD","WDT","WP"} for w in right):return
    if all(pair_ok(a,b) for a,b in zip(right,left,strict=True)):
        return "Declarative "+verb+". The subject precedes the objects; the finite verb and all expressed qualifications match."


@lru_cache(None)
def reviewed_lexical_sites():
    # Each substitute is bound to one source spelling at one specific byte-free
    # character offset and to an independently reviewed technical sense.
    from collections import defaultdict
    sites=defaultdict(lambda:defaultdict(list))
    for name,col in (("order-readings.tsv",4),("modulus-occurrence-review.tsv",4),
                     ("integral-occurrence-review.tsv",4),("centers-and-trace-duals-readings.tsv",4),
                     ("contraction-in-context-readings.tsv",4),("spacing-and-cycle-boundaries-readings.tsv",4),
                     ("torsion-levels-and-idelic-moduli-readings.tsv",4)):
        for row in (RES/name).read_text("utf8").splitlines():
            if not row or row.startswith("#"):continue
            f=row.split("|");uid,offset,word=f[:3];key=f[col].split(":")[0]
            if not key.startswith("math_") or not word.isalpha():continue
            sites[uid][key].append((word.casefold(),int(offset),f[-1]))
    return sites


def lexical_sites(u,s):
    appearances=Counter(t.split(":")[0] for t in u["analysis"].split())
    found={}
    for key,rows in reviewed_lexical_sites().get(u["id"],{}).items():
        if len(set(rows))!=1 or appearances[key]!=1:continue
        word,offset,checksum=rows[0]
        assert checksum==digest(u["source"]) and u["source"][offset:offset+len(word)].casefold()==word
        found[key]=(word,offset+s[0][6])
    return found


def collect():
    controls()
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as f:ledger=json.load(f)
    assert ledger["sourceSha256"]==SOURCE_SHA
    units={u["id"]:u for u in ledger["units"]}
    counts=Counter()
    dest=WORK/"Editorial review"/"Checks"/"literal-comparisons.jsonl.gz"
    with gzip.open(WORK/"source-syntax.jsonl.gz","rt",encoding="utf8") as parser,gzip.open(dest.with_suffix(".part"),"wt",encoding="utf8") as out:
        for p,line in enumerate(parser):
            for n,s in enumerate(sentences_for(json.loads(line)),1):
                uid=f"rh.{p:04}.{n:02}"
                u=units.get(uid)
                if not u:continue
                reading=compare(s,u["analysis"],u["kind"]) or compare(s,u["analysis"],u["kind"],lexical_sites(u,s))
                if reading:
                    out.write(json.dumps(dict(id=uid,sourceSha256=digest(u["source"]),glossSha256=digest(u["gloss"]),
                               analysisSha256=digest(u["analysis"]),reading=reading),ensure_ascii=False)+"\n")
                    counts[reading.split()[0]]+=1
    dest.with_suffix(".part").replace(dest)
    print(dict(counts))


def controls():
    def sentence(*items):
        return [[surface,lemma,pos,tag,0,role] for surface,lemma,pos,tag,role in items]
    s=sentence(("Two","two","NUM","CD","nummod"),("rows","row","NOUN","NNS","nsubj"),
               ("span","span","VERB","VBP","root"),("the","the","DET","DT","det"),
               ("space","space","NOUN","NN","obj"))
    correct="unta_cardinal_c_over_b math_row:pl math_space:a math_span:gn ."
    assert compare(s,correct,"prose")
    for bad in [correct.replace("cardinal","ordinal"),correct.replace("math_span:gn","math_span:imp"),
                correct.replace("math_row:pl","math_row:pl:m"),correct.replace("math_row:pl","math_row:pl:a"),
                correct.replace("math_span:gn","math_span:must:gn"),correct.replace("math_row:pl","math_row"),
                correct.replace("math_row:pl math_space:a","math_space:a math_row:pl")]:
        assert not compare(s,bad,"prose"),bad
    negative=s[:3]+[["not","not","PART","RB",0,"advmod"]]+s[3:]
    assert not compare(negative,correct,"prose")
    command=sentence(("Divide","divide","VERB","VB","root"),("height","height","NOUN","NN","obj"),
                     ("by","by","ADP","IN","case"),("length","length","NOUN","NN","obl"))
    assert compare(command,"math_height:a by math_length math_divide:imp","prose")
    assert not compare(command,"math_length:a by math_height math_divide:imp","prose")
    assert not compare(command,"math_height:psv:a by math_length math_divide:imp","prose")
    let=sentence(("Let","let","VERB","VB","root"),("the","the","DET","DT","det"),
                 ("degree","degree","NOUN","NN","obj"),("exceed","exceed","VERB","VB","xcomp"),
                 ("the","the","DET","DT","det"),("rank","rank","NOUN","NN","obj"))
    stipulated="math_let:imp math_degree:a math_rank exceed:inf ."
    assert compare(let,stipulated,"prose")
    for bad in (stipulated.replace("exceed:inf","exceed:gn"),stipulated.replace("degree:a","degree"),
                "math_let:imp math_rank:a math_degree exceed:inf ."):
        assert not compare(let,bad,"prose")


if __name__=="__main__":collect()
