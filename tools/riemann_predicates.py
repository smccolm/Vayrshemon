"""Source checks for mathematical predicates, arguments and nominal constructions."""
from functools import lru_cache
import gzip
import json
import re

from tools.riemann_source import WORK, SOURCE_SHA

# Senses with a documented semantic distinction from the noun of the same spelling.
FINITE = {
    "acts":"act on","amounts":"is equivalent to","commutes":"commute","consists":"consist of",
    "converges":"converge","differs":"differ","equals":"equal","forces":"entail",
    "holds":"hold true","kills":"annihilate algebraically","lies":"be situated",
    "permits":"allow","respects":"preserve","supplies":"give","tends":"approach a limit",
    "uses":"use","vanishes":"vanish","proves":"prove","shows":"show",
    "licenses":"justify a step","parametrizes":"parametrizes","majorizes":"majorizes",
    "undergoes":"undergo transformation", "conjugates":"conjugate", "converts":"transform",
}
# In this register an independent verbal reading of a third-person singular
# goes with the gnomic inflection. Restrict ambiguous endings to known verbs.
VERBS=set("""applies arises ascends asserts assigns attaches attains becomes begins bounds brings
cancels carries changes checks chooses clears closes coincides collects combines compares
computes concerns concludes confirms connects contains contracts contributes controls
corresponds counts covers creates cuts decreases defines deforms depends descends describes
determines detects divides dominates doubles drops embeds ends enters equals evaluates
exceeds exchanges excludes exhibits exists expands extends expresses factors fails fixes
follows generates gets gives grows guarantees has identifies implies improves includes
increases induces injects inserts integrates interchanges intersects introduces inverts
involves is isolates joins keeps leaves lies lifts limits localizes lowers maps matches
measures meets moves multiplies needs occurs omits opens outputs pairs passes permits
picks places preserves produces projects promotes proves pulls pushes raises reads realizes
recalls receives recovers reduces reflects relates remains removes replaces represents
requires rescales restricts results retains returns reverses rules runs satisfies saves
scales selects sends separates shifts shows simplifies sits solves spans specifies splits
starts states stays stops subtracts suffices suggests sums supplies supports survives
swaps takes terminates tests transforms translates transports treats trivializes turns
varies verifies works writes yields acquires algebraizes classifies distinguishes establishes
finishes frees glues induces licenses majorizes multiplies normalizes parametrizes prescribes
transposes undergoes""".split())|set(FINITE)
# English participles used as the heads of counting and geometric constructions.
NOUNS=set("""adjoint basis bound bounds cancellation cardinality case cases character circle
class classes coefficient coefficients conjugate conjugates coordinate coordinates coset cosets
cover covering cutoff cuts degree degrees denominator denominators descent determinant determinants
difference differences dimension dimensions discriminant embedding embeddings endpoint endpoints
entries estimate estimates exponent exponents factor factors fiber fibre field fields filtration
form forms gap gaps group groups height heights hypothesis image images index indices infinity
input inputs integral integrals interval intervals inverse inverses jump jumps kernel kernels
lattice lattices length lengths level levels limit limits line lines logarithm logarithms map maps
mass masses matrix matrices mean means measure measures modulus module modules neighbourhood
neighborhood norm norms numerator numerators object objects order orders pairing pairings pair pairs
partition partitions period periods place places point points polynomial polynomials power powers
prime primes product products pullback pullbacks quotient quotients radius radii rank ranks
residue residues ring rings root roots row rows scalar scalars scheme schemes section sections
series set sets shift shifts sign signs size sizes slope slopes smoothing space spaces splitting
square squares state states string strings subgroup subgroups sum sums support supports
target targets term terms thickening trace traces translate translates transpose unit units
value values variable variables vector vectors volume volumes weight weights zero zeros""".split())
SINGULAR_S={"basis","hypothesis","radius","mass","series","class","calculus","modulus"}
PLURALS={"matrices":"matrix","indices":"index","radii":"radius","classes":"class","entries":"entry",
         "hypotheses":"hypothesis","masses":"mass","bases":"basis"}
VERB_LEMMAS={"has":"have","is":"be","does":"do","goes":"go","leaves":"leave","halves":"halve",
             "passes":"pass","pushes":"push","reaches":"reach","matches":"match","fixes":"fix"}
SOURCE_COMMANDS=set("""assemble assume average bound calculate cancel choose collect compare complete
construct continue count declare define denote determine differentiate discard divide double drop
embed equate evaluate exchange exclude expand express extend factor fix form group identify impose
induct insert integrate intersect introduce invert lift mark minimize multiply normalize note observe
omit order pair partition pass pick place prescribe project prove pull push recall reduce remove
repeat replace represent require rescale restrict retain return scale select separate set shift show
solve span specialize start subtract sum suppose take test transport unfold use vary verify work write""".split())


@lru_cache(None)
def evidence():
    paragraphs={}
    path=WORK/"Editorial review/Checks/pos.jsonl.gz"
    with gzip.open(path,"rt",encoding="utf8") as stream:
        meta=json.loads(next(stream))
        if meta["sourceSha256"]!=SOURCE_SHA: raise ValueError("Tag evidence is from a different source")
        for line in stream:
            row=json.loads(line)
            dest=paragraphs.setdefault(row["p"],{})
            offset=row["offset"]
            for a,b,tag,score in row["tokens"]:
                if score>=0.99:
                    dest[a+offset,b+offset]=tag
    return paragraphs


def verb_lemma(word):
    if word in VERB_LEMMAS:return VERB_LEMMAS[word]
    if word.endswith("ies"):return word[:-3]+"y"
    if word.endswith(("sses","shes","ches","xes","zzes")):return word[:-2]
    return word[:-1]


def source_role(words,index,tags,heading,lemma):
    w=words[index]
    surface=w[0].lower()
    label=tags.get(tuple(w[6:8]))
    left=words[index-1][0].lower() if index else ""
    if label=="VERB" and surface in VERBS and surface not in ("is","has","occurs"):
        return FINITE.get(surface,verb_lemma(surface)), ["gn"]
    if label=="VERB" and surface=="occurs":return "occur",["gn"]
    if label=="VERB" and not heading and index==0 and surface in SOURCE_COMMANDS:
        return surface,["imp"]
    if label=="NOUN" and (surface in NOUNS or w[5]=="cop") and (
        w[2]=="VERB" or w[5]=="cop" or w[5]=="root" and (left in ("a","an") or w[3]=="NN")
    ):
        plural=surface in PLURALS or surface.endswith("s") and surface not in SINGULAR_S
        stem=PLURALS.get(surface,lemma if w[5]=="cop" else surface[:-1] if plural else surface)
        return ("fibre" if stem=="fiber" else stem),["pl"] if plural else []
    return None


def argument_reading(words, i):
    left=" ".join(w[0].lower() for w in words[max(i-8,0):i])
    right=" ".join(w[0].lower() for w in words[i+1:i+8])
    if re.search(r"\b(?:winding|angle|phase|ray|rotation|branch)\b",left+" "+right) and re.search(r"\b(?:change of|variation of|continuous choice of|choice of an|principal value of the)$",left):
        return "real argument phase"
    if re.search(r"\b(?:at|evaluated at|of|for) (?:the )?(?:same|next|previous|preceding)$",left):
        return None
    if re.search(r"\b(?:same|preceding|previous|foregoing|following|above|standard|identical|usual|similar|parallel|geometric series|compactness|induction|contradiction|dimension count|pigeonhole|counting|density|cutoff|approximation|interpolation|continuation|duality|determinant|stationary phase|integration by parts|maximum principle|quotient|orthogonality|descent|averaging|duality|diagonal|convergence|convexity|lifting|uniqueness|projection|separation|specialization|perturbation|reduction|localization|factorization|smoothing|summation|symmetry|limiting|algebraic|elementary) (?:[a-z]+ )?argument",left+" argument"):
        if not re.match(r"(?:of (?:the |this |that )?(?:function|character|polynomial|exponential|logarithm|kernel|sine|cosine)|equal to|in the (?:half|strip))",right):
            return "proof argument"
    if re.match(r"(?:shows|proves|establishes|justifies|explains|gives the same|applies|works|yields|also proves|of (?:the |this )?preceding (?:paragraph|chapter))\b",right):
        return "proof argument"
    return None

