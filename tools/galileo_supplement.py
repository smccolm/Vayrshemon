"""Make the portable, cited Galileo register and its searchable reading copy."""
from collections import defaultdict
from hashlib import sha256
from base64 import b64encode
from html import escape as esc
import argparse
import json
from pathlib import Path
from tools.astronomical_register import load_into
from tools.galileo_source import ROOT,TITLE,SOURCE_SHA,WORK
from tools.galileo_review import load

RULES={
    "printed_ratio_operands":("Keeping the terms of a printed ratio","When the actual numerator and denominator matter to a calculation, write both as Unta quantities in the established construction for parts taken from equal parts. The written terms can then be read back separately.","gal.3685.026"),
    "quoted_foreign_gloss":("A translator’s quoted word","Inside a marginal note, retain the quoted word as the expression being explained. Resume the surrounding speaker’s interrupted construction after the note closes.","gal.1621.008"),
    "double_negative_concession":("Negation within a concession","In a refusal to deny a possibility, retain both the negative on the act of saying and the negative within the embedded possibility.","gal.0129.001"),
    "counterfactual_authority":("Counterfactual testimony","Use the negative predicate inside the condition and the conditional in its result. Attribute an opponent’s claim to the speaker or written authority who makes it.","gal.1389.012"),
    "experimental_instruction":("Instructions for an experiment","Use the imperative for an action requested of the reader. Keep its object, instrument and location, and distinguish it from a prediction about the outcome.","gal.2935.024"),
    "relative_observation":("Conditions on an observation","Scope the condition over what the observer can distinguish. Keep the reference body and the observer’s position explicit wherever they occur in the source.","gal.2935.033"),
    "shared_motion":("Inference from observations","Distinguish the ship’s motion from the observer’s ability to infer it. The negative governs the inference.","gal.2935.034"),
    "modal_concession":("Concession in disputation","Represent an admission of ingenuity and a refusal of assent as separate predicates of the same speaker. Keep the negative on the judgment of truth and conclusiveness.","gal.6287.005"),
    "alternative_means":("Possibility and alternate causes","Retain the interrogative and the modal when a speaker asks whether a cause could have produced the same effect by different means.","gal.6287.007"),
    "appearance":("Reports and appearances","Attribute an impression to the observer. Keep the construction for what the observer thinks or sees distinct from a direct assertion about the world.","gal.6009.001"),
    "numerical_comparison":("Numerical contrasts","Keep each Unta quantity attached to its own agent and action when balancing the two parts of a comparison.","gal.3605.003"),
    "angular_measure":("Angular units and comparisons","Keep the numeral and its angular unit together. In a calculation of distance, preserve the inequality and its reference point.","gal.4598.003"),
    "evidence_and_conclusion":("A premise proved by observation","Mark what the observer establishes from experience and preserve the clause identifying what that experience shows.","gal.0519.003"),
    "alternative_orbits":("Counterfactual predictions","Retain the hypothesis and the conditional appearance it predicts, including whether it applies at one or both conjunctions.","gal.5239.012"),
    "possibility_under_negation":("Denying impossibility","Keep the negative on the expression of impossibility when a speaker leaves open what can happen. A second negative changes the force of the claim.","gal.4131.006"),
    "qualified_recollection":("A speaker’s qualified recollection","Use first person for the speaker who qualifies his memory and third person for the author whose proof he reports. The intervening condition belongs to the speaker.","gal.1223.007"),
    "reversed_terms":("Reversing the terms of a comparison","Repeat the two participants and exchange their places in the second half of the question. The contrast depends on which participant finds the other new.","gal.1235.004"),
    "two_modal_predicates":("Permission and obligation","Keep the two modal predicates when a speaker concedes that something both may and ought to be called by a name.","gal.0057.002"),
    "contrary_inference":("Testing another writer’s hypothesis","Keep the if-clause that sets up the test and preserve the modal negative in the speaker’s rhetorical question about its consequence.","gal.1243.012"),
}
EXCLUDE={"gal_facsimile","gal_illegibletext","gal_duplicatedpage","gal_twomissingpages","gal_formulaomitted","gal_untranscribedscript"}


def write(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n","utf8")


def supplement(output):
    lex=load(WORK/"used-vocabulary.json.gz")
    us=load(WORK/"ledger.json.gz")["units"]
    evidence=load(WORK/"Editorial review/reading-index.json.gz")
    by_id={uid:u for u in us for uid in u.get("sourcePassages",[u["id"]])}
    seen=defaultdict(list)
    for u in us:
        for k in sorted(set(u["keys"])):
            if k.startswith("gal_"):seen[k].append(u)
    def ex(u):
        return dict(passage=u["id"],section=u["chapter"],speaker=u["speaker"],english=u["source"],
                    analysis=u["analysis"],native=u["text"],gloss=u["gloss"])
    entries={}
    for k,refs in sorted(seen.items()):
        if k in EXCLUDE or k.startswith(("gal_label_","gal_reading_")):continue
        def approved(uid):
            row=evidence[uid]
            if row["status"]!="accepted" or k not in row.get("attestedKeys",by_id[uid]["keys"]):return False
            return not k.startswith(("gal_sense_","gal_rev_")) or k in row["approvedSenses"]
        attested=[u for u in refs if any(approved(uid) for uid in u.get("sourcePassages",[u["id"]]))]
        if not attested:continue
        # Unreviewed dictionary guesses from the earlier book are not a shared lexicon.
        chosen=min(attested,key=lambda u:(lex[k].get("exampleSource") not in u.get("sourcePassages",[u["id"]]),
                              u["chapter"]=="Index",len(u["source"].split())<5,
                              abs(16-len(u["source"].split())),u["id"]))
        entries[k]={**lex[k],"example":ex(chosen),"passages":[u["id"] for u in refs],
                    "acceptedPassages":[u["id"] for u in attested]}
    output.mkdir(exist_ok=True,parents=True)
    write(output/"lexicon.json",dict(register="Astronomy and natural philosophy",source=TITLE,sourceSha256=SOURCE_SHA,entries=entries))
    rules={k:dict(label=label,rule=rule,example=ex(by_id[uid])) for k,(label,rule,uid) in RULES.items()
           if uid in by_id and evidence[uid]["status"]=="accepted"}
    write(output/"grammar.json",dict(register="Astronomy and natural philosophy",rules=rules))
    import gzip
    changes=defaultdict(list)
    with gzip.open(WORK/"Editorial review/passage-comparisons.jsonl.gz","rt",encoding="utf8") as stream:
        for line in stream:
            r=json.loads(line)
            for _,old,new,why in r["lexicalFindings"]:
                old=old.partition(":")[0]
                newkeys=tuple(k.partition(":")[0] for k in new.split())
                if not newkeys or not any(k in entries for k in newkeys):continue
                if not all(k in by_id[r["id"]]["keys"] for k in newkeys):continue
                changes[(old,newkeys)].append(r["id"])
    contrasts=[dict(previousKey=k,newConstruction=list(new),passages=ids) for (k,new),ids in sorted(changes.items())]
    write(output/"sense-distinctions.json",dict(scope="Contextual replacements in Salusbury’s Galileo; the inherited senses remain available for their original uses.",readings=contrasts))
    def card(key,e):
        x=e["example"]
        return '<article id="'+esc(key)+'"><h2>'+esc(e["label"])+' <span>'+esc(e["roman"])+'</span></h2><p>'+esc(e["meaning"])+'</p><p class="native" lang="art">'+esc(x["native"])+'</p><blockquote>'+esc(x["english"])+'</blockquote><p>'+esc(x["gloss"])+'</p><small>'+esc(x["section"])+' · '+esc(x["passage"])+'</small></article>'
    cards="".join(card(k,e) for k,e in sorted(entries.items(),key=lambda kv:(kv[1]["label"].casefold(),kv[0])))
    (output/"Open the Galileo register.html").write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Galileo · Vayrshemon language register</title><style>body{max-width:53rem;margin:3rem auto;padding:0 1rem;font:1.12rem/1.48 Georgia,serif;color:#222}article{padding:.7rem 0 1.2rem;border-bottom:1px solid #bbb}h2 span{font-weight:normal;color:#51666b}blockquote{margin:1rem 0;font-style:italic}input{padding:.5rem;width:min(30rem,90%);font:inherit}small{color:#444}</style><h1>Astronomy and natural philosophy</h1><p>Vayrshemon vocabulary from Galileo Galilei’s <i>'+esc(TITLE)+'</i>, with Transliteration 7 readings and examples from Thomas Salusbury’s English.</p><label>Find a word or passage<br><input id="query" type="search"></label>'+cards+'<script>query.addEventListener("input",()=>{const term=query.value.toLowerCase();for(const a of document.querySelectorAll("article"))a.hidden=!a.textContent.toLowerCase().includes(term)})</script></html>',"utf8")
    sha=lambda p:sha256(p.read_bytes()).hexdigest()
    browser=output/"Open the Galileo register.html"
    face=b64encode((ROOT/"data/runtime-fonts/Thimfora_79.ttf").read_bytes()).decode("ascii")
    html=browser.read_text("utf8").replace("<style>","<style>@font-face{font-family:Thimfora;src:url(data:font/ttf;base64,"+face+") format('truetype')}.native{font:1.5rem/1.55 Thimfora;overflow-wrap:anywhere}")
    grammar_cards=[]
    for k,rule in rules.items():
        x=rule["example"]
        grammar_cards.append('<article id="grammar-'+esc(k)+'"><h3>'+esc(rule["label"])+'</h3><p>'+esc(rule["rule"])
            +'</p><p class="native" lang="art">'+esc(x["native"])+'</p><blockquote>'+esc(x["english"])
            +'</blockquote><p>'+esc(x["gloss"])+'</p><small>'+esc(x["section"])+' · '+esc(x["passage"])+'</small></article>')
    html=html.replace("<script>",'<h2 id="constructions">Grammatical constructions</h2>'+"".join(grammar_cards)+"<script>",1)
    script="""<script>
const query=document.getElementById("query");
const sections=[...document.querySelectorAll("article")];
const fold=value=>value.toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g,"");
const text=sections.map(a=>fold(a.textContent));
function filter(){
  const words=fold(query.value.trim()).split(/\\s+/).filter(Boolean);
  sections.forEach((a,i)=>a.hidden=!words.every(word=>text[i].includes(word)));
  document.getElementById("constructions").hidden=sections.every(a=>!a.id.startsWith("grammar-")||a.hidden);
}
query.addEventListener("input",filter);
query.value=new URLSearchParams(location.search).get("q")||"";
filter();
</script>"""
    html=html[:html.index("<script>")]+script+"</html>"
    # The same register travels inside the book and in the shared language
    # directory. Each copy opens the comparison reader at its cited passage.
    import re
    from urllib.parse import quote
    from tools.galileo_source import PUBLIC_BOOK
    path="../../../Saves/"+quote(PUBLIC_BOOK.name)+"/Working/Editorial%20review/Open%20the%20passage%20comparisons.html"
    html=re.sub(r"(gal\.\d+\.\d+)(</small>)",lambda m:'<a data-passage="'+m[1]+'" href="'+path+"?passage="+m[1]+'">'+m[1]+'</a>'+m[2],html)
    html=html.replace("</script>",'''
if(decodeURIComponent(location.pathname).includes("/Editorial review/Astronomical register/")){
 for(const link of document.querySelectorAll("a[data-passage]"))
  link.href="../Open%20the%20passage%20comparisons.html?passage="+encodeURIComponent(link.dataset.passage);
}
</script>''',1)
    browser.write_text(html,"utf8")
    from tools.galileo_portal import search_script
    (output/"dictionary-search.js").write_text(search_script(entries),"utf8")
    write(output/"manifest.json",dict(title=TITLE,entries=len(entries),grammarRules=len(rules),
        editionLedgerSha256=sha(WORK/"ledger.json.gz"),files={p.name:sha(p) for p in sorted(output.iterdir()) if p.name!="manifest.json" and p.is_file()}))
    return entries,rules


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output",type=Path)
    es,rs=supplement(p.parse_args().output)
    print(len(es),"cited lexical entries and",len(rs),"grammatical constructions")
