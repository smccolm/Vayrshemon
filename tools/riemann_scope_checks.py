"""Compare source scope words, quantities and arithmetic constructions to every reading."""
from collections import Counter
from hashlib import sha256
import gzip
import json
import re

from tools.riemann_source import WORK,SOURCE_SHA
from tools.riemann_language import RES

# A result records the actual matched source range and native grammatical analysis.
# Compound glosses may legitimately realize several source tokens with one native stem.
CUES = [
    ("negative",r"\b(?:not|cannot|never|neither|no)\b",r"\b(?:not|never|no|neither|none|without|nor|math_non[a-z_]*|math_at_most|math_at_least|math_not_[a-z_]+|math_need_not|math_no_longer_necessary)\b"),
    ("negated necessity",r"\bneed not\b",r"\bmath_need_not\b"),
    ("change of necessity",r"\bneed no longer\b",r"\bmath_no_longer_necessary\b"),
    ("never",r"\bnever\b",r"\bnever\b"),("none",r"\bnone\b",r"\bnone\b"),
    ("necessary",r"\bmust\b",r":must\b|\bmust\b"),
    ("possible",r"\bmay\b",r":may\b|\bmay\b"),
    ("can",r"\bcan(?:not)?\b",r":can\b|\bcan\b"),
    ("conditional",r"\bwould\b",r":cond\b|\bwould\b"),
    ("qualified",r"\bunless\b",r"unless"),
    ("exactly",r"\bexactly\b",r"\b(?:exact[a-z_]*|math_exact[a-z_]*|math_if_and_only_if)\b"),
    ("universal",r"\bevery\b",r"\b(?:every|each|all|math_for_every|math_every[a-z_]*)\b"),
    ("lower bound",r"\bat least\b",r"\bmath_at_least\b"),
    ("upper bound",r"\bat most\b",r"\bmath_at_most\b"),
    ("biconditional",r"\bif and only if\b",r"\bmath_if_and_only_if\b"),
    ("necessary condition",r"\bonly if\b",r"\b(?:math_only_if|math_if_and_only_if)\b"),
    ("if",r"\bif\b",r"\bif\b|math_[a-z_]*if[a-z_]*"),
    ("multiplication",r"\bmultipl(?:y|ies|ied|ying)\b",r"\b(?:math_multipl[a-z_]*|math_times|math_product)\b"),
    ("division",r"\bdivid(?:e|es|ed|ing)\b",r"\b(?:divide|math_divid[a-z_]*|math_divis[a-z_]*)\b"),
    ("quotient",r"\bquotient\b",r"math_[a-z_]*quotient"),
    ("minus",r"\bminus\b",r"minus"),("times",r"\btimes\b",r"_times|:times\b"),
    ("both",r"\bboth\b",r"\b(?:both|each)\b"),("either",r"\beither\b",r"\b(?:either|each)\b"),
    ("except",r"\bexcept\b",r"\b(?:except|save|except_for|math_except[a-z_]*)\b"),
    ("within",r"\bwithin\b",r"\b(?:within|in|inside)\b"),
    ("without",r"\bwithout\b",r"\b(?:without|lack|math_without[a-z_]*|not)\b"),
    ("termwise",r"\btermwise\b",r"math_termwise"),
    ("prime",r"\bprimes\b",r"math_[a-z_]*prime"),("real part",r"\breal part\b",r"math_real_part"),
    ("product",r"\bproduct\b",r"math_[a-z_]*product"),
    ("zero",r"\bzero\b",r"unta_cardinal_a_|math_zero|math_nonzero|math_annihilat|math_vanish"),
    ("between",r"\bbetween\b",r"between"),
    ("exist",r"\bexists?\b",r"math_exist|math_there_exists|be:"),
    ("independent",r"\bindependent\b",r"independ"),
    ("alone",r"\balone\b",r"alone|only"),
    ("modulo",r"\bmodulo\b",r"modulo|math_congruen"),
    ("less than",r"\bless than\b",r"less_than|\bless\S* than\b|\bmath_steps_below\b"),
    ("subtractive less", r"\bless\b(?! than\b)", r"\bmath_(?:minus|steps_below)\b"),
    ("greater than",r"\bgreater than\b",r"greater_than|\bgreater\S* than\b"),
]

def run():
    folder=WORK/"Editorial review"/"Checks"
    with gzip.open(WORK/"ledger.json.gz","rt",encoding="utf8") as stream:
        ledger=json.load(stream)
    assert ledger["sourceSha256"]==SOURCE_SHA
    grouped={}
    for row in (RES/"named-arithmetic-readings.tsv").read_text("utf8").splitlines():
        if row and not row.startswith("#"):
            uid,operator,source_hash,phrase=row.split("|")
            grouped[uid,operator]=(source_hash,phrase)
    patterns=[(name,re.compile(english,re.I),re.compile(target)) for name,english,target in CUES]
    stats=Counter()
    failures=[]
    chapters=Counter()
    target_file=folder/"construction-comparisons.jsonl.gz"
    tmp=target_file.with_suffix(".part")
    with gzip.open(tmp,"wt",encoding="utf8",compresslevel=5) as out:
        for u in ledger["units"]:
            chapter=u["chapter"]
            ch=chapters[chapter]=chapters[chapter]+1
            aligned=[]
            for name,source_pattern,reading_pattern in patterns:
                actual=list(source_pattern.finditer(u["source"]))
                if not actual:continue
                targets=list(reading_pattern.finditer(u["analysis"]))
                if not targets and (u["id"],name) in grouped:
                    source_hash,phrase=grouped[u["id"],name]
                    assert source_hash==sha256(u["source"].encode()).hexdigest(),u["id"]
                    targets=list(re.finditer(r"(?<!\S)"+re.escape(phrase)+r"(?!\S)",u["analysis"]))
                if not targets and name=="times" and re.search(r"\bfinitely many times\b",u["source"],re.I):
                    targets=list(re.finditer(r"math_finitely many:m time:pl",u["analysis"]))
                if not targets and name=="times" and re.search(r"\bas many times as\b",u["source"],re.I):
                    targets=list(re.finditer(r"as many:m time:pl as\b",u["analysis"]))
                if not targets and name=="times" and u["id"]=="rh.0547.03":
                    targets=list(re.finditer(r"math_product of math_modulus and math_sum of unta_cardinal_c_over_b math_plus math_absolute:m math_imaginary_part",u["analysis"]))
                if not targets and name=="greater than" and re.search(r"\bone greater than\b",u["source"],re.I):
                    targets=list(re.finditer(r"unta_cardinal_b_over_b math_steps_above\b",u["analysis"]))
                if not targets and name=="subtractive less" and u["id"]=="rh.4139.04":
                    targets=list(re.finditer(r"math_raised_to math_difference of math_index and math_rank",u["analysis"]))
                if not targets and name=="division" and u["id"]=="rh.4187.02":
                    targets=list(re.finditer(r"\bmath_quotient:a of\b",u["analysis"]))
                if not targets and u["id"]=="rh.2514.04" and name in {"minus","times"}:
                    # The native expression names the two factors and gives the
                    # subtraction as the difference between the root and one.
                    term="difference between" if name=="minus" else "product of"
                    targets=list(re.finditer(r"\bmath_"+term+r"\b",u["analysis"]))
                if not targets and u["id"] == "rh.0706.01" and name in {"division","times"}:
                    # To keep the two differences parenthesized, the reviewed
                    # expression spells out a ratio and the product in its denominator.
                    term = "ratio" if name == "division" else "product"
                    targets=list(re.finditer(r"\bmath_"+term+r" of\b",u["analysis"]))
                if not targets and name == "less than" and u["id"] == "rh.0566.06":
                    # The authored order of differentiation is expressed as 2n − 1.
                    targets=list(re.finditer(r"\bmath_integer math_minus unta_cardinal_b_over_b\b",u["analysis"]))
                if not targets and name in {"times","minus"} and re.search(r"\b(?:call|denote)\b",u["source"],re.I):
                    # A named expression has a noun head for the accusative.
                    # Preserve the nested product when the English has two multiplications.
                    expression=(r"\bmath_product(?::a)? of\b" if name=="times"
                                else r"\bmath_difference(?::a)? between\b")
                    factors=list(re.finditer(expression,u["analysis"]))
                    if len(factors)>=len(actual):
                        targets=factors
                aligned.append([name,[m.span() for m in actual],[[m.start(),m.group()] for m in targets]])
                if not targets:failures.append({"id":u["id"],"missing":name,"source":u["source"],"analysis":u["analysis"]})
                stats[name]+=len(actual)
            row=dict(id=u["id"],sourceSha256=sha256(u["source"].encode()).hexdigest(),
                     readingSha256=sha256(u["analysis"].encode()).hexdigest(),
                     sourceConstructions=aligned, quantities=[k for k in u["keys"] if k.startswith("unta_")])
            out.write(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n")
    tmp.replace(target_file)
    summary=dict(sourceSha256=SOURCE_SHA,passages=sum(chapters.values()),chapters=dict(chapters),rules=len(patterns),
                 sourceOccurrences=sum(stats.values()),counts=dict(stats),unmatched=failures,
                 scope="Each hit checks for a corresponding expression or feature in that passage. Binding, attachment, and mathematical equivalence require further editorial judgment.")
    (folder/"construction-comparisons.json").write_text(json.dumps(summary,ensure_ascii=False,indent=1)+"\n","utf8")
    print(sum(chapters.values()),"passages",sum(stats.values()),"source occurrences",len(failures),"missing")
    for r in failures:print(r["id"],r["missing"],r["source"])
    if failures:raise ValueError(f"{len(failures)} unmatched mathematical constructions")


if __name__=="__main__":run()

