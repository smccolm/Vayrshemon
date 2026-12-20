"""Compile a source-complete, aligned working translation of Galileo’s Dialogue."""
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import io
import json
import re
from tools.galileo_source import TITLE, ROOT, SOURCE, SOURCE_SHA, BOOK, WORK, CACHE, SYNTAX, FIGURES, FORMULAS, inventory, passage_readings
from tools.galileo_language import GalileoLexicon, VARIANTS
from tools.riemann_working import CARD, ORD, cardinal, Translator
from tools.unta_language import digits, semantic_key

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.suffix==".gz":
        with path.open("wb") as stream, gzip.GzipFile(filename="",mode="wb",fileobj=stream,mtime=0) as zipped:
            with io.TextIOWrapper(zipped,encoding="utf8",newline="\n") as f:
                json.dump(data,f,ensure_ascii=False,separators=(",",":"))
    else:
        path.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),"utf8")

def chunks(sent,source):
    # Choose a clause boundary before splitting an unusually long sentence.
    if len(sent)<39:
        return [sent]
    options=[]
    for j in range(7,len(sent)-6):
        if sent[j-1][7]>sent[j][6] or not source[sent[j-1][7]:sent[j][6]].isspace():
            continue
        prior,word=sent[j-1][0],sent[j][0].lower()
        if prior in {"[","("} or (prior == ":" and j >= 2 and sent[j-2][0].lower() == "note"):
            continue
        score=(20 if prior in ";:." else 14 if prior=="," else 11 if word in
               {"whereas","although","because","whereby","which","therefore","whether","but","when","and","if","that"}
               else 2 if sent[j][5] in ("cc","mark","case") else 0)
        options.append((score-abs(j-min(28,len(sent)/2))*.55,j))
    if not options:
        return [sent]
    _,j=max(options)
    return chunks(sent[:j],source)+chunks(sent[j:],source)

POSSESS={"my":"i:g","mine":"i:g","our":"wepl:g","ours":"wepl:g","his":"he:g","its":"it:g",
         "your":"you:g","yours":"you:g","their":"they:g","theirs":"they:g","thy":"thou:g"}
MODALS={"can":"can","could":"can","may":"may","might":"may","must":"must","should":"should",
        "ought":"should","would":"cond","will":"fu","shall":"fu"}
SPECIAL_LINES={
    0:"@2 chief:m gal_worldsystem:pl about dialogue",
    9000:"galileo_milton gal_name_galilei",
    3:"italian:m first:m copy from gal_name_thomas gal_name_salusbury by english tongue to translate_tongue:psv:pa.",
    5:"gal_name_alcinous,",7:"philosophy_inquiry seek:inf intend:pr who, judgment in free:m be:must:pr.",9:"gal_name_seneca,",
    11:"none among, philosopher:pl among than more, equal:m liberty be:should:pr.",
    13:"london, gal_name_william gal_name_leybourne by print:psv:pa #1661.",
    15:"most calm:m great:m duke of native_place_tuscany:d.",
    19:"you:g most calm:m highness:g most humble:m and most faithful:m servant and subject, galileo_milton gal_name_galilei.",
    21:"author:poss introduction.",23:"wise:m read:ag,",
    41:"@1o dialogue.",1355:"@2o dialogue.",4485:"@3o dialogue.",6003:"@4o dialogue.",
    6301:"first:m tome:g first:m part in name:psv:pa most notable:m person:pl and matter:pl of table.",
    8329:"table:g end.",
}

class Reading:
    def number(self,n,k="cardinal",den=1,mode="words"):
        if n<12**8 or mode!="digits":
            return Translator.number(self,n,k,den,mode)
        assert k=="cardinal" and den==1
        key=semantic_key(n,k,den,notation=mode)
        form=digits(n)
        label=str(n)
        self.lang.lexicon[key]=dict(form=form,pos="numeral",meaning=label)
        self.lang.glosses[key]=label
        self.nums[key]=[n,k,den,mode,form]
        return key
    def __init__(self):
        self.reg=GalileoLexicon()
        self.lang=self.reg.lang
        self.nums={}
        self.manual=dict(SPECIAL_LINES)
        self.reg.key=lambda w: self.reg.resolve(w,"NOUN",w)
        self.reg.sign("A")
        self.reg.sign("PQ")
        for w,form in (("Thomas","tomas"),("William","wiliam")):
            self.reg.add("name_"+w.lower(),form,w,"proper","Personal name in the title-page imprint.")
        for r in inventory():
            line=r["line"]
            if line in FIGURES or line in (1349,1351):
                self.manual[line]="[ shape in print:psv:m book, gal_facsimile #"+str(FIGURES.get(line,115))+" ]"
            if line in (39,1353,4483,6001):
                self.manual[line]="galileo_milton gal_name_galilei gal_lincean, he:g world:g boyle_system."
            if line in (4481,5999,6299):
                day,leaf={4481:(2,276),5999:(3,407),6299:(4,454)}[line]
                self.manual[line]=f"this gal_figureplate:a @{day}o dialogue:g end at place:imp. [ gal_facsimile #{leaf} ]"
            if line==6297:
                self.manual[line]="end. [ gal_duplicatedpage ]"
            if line in (43,1357,4487,6005):
                self.manual[line]="speak:ag:pl: gal_name_salviati, gal_name_sagredo and gal_name_simplicius."
            if r["cue"]:
                self.manual[line]=self.reg.names[r["cue"].lower()]+":"
        for n,s in list(self.manual.items()):
            self.manual[n]=self.edited(s)
        self.passages={token:self.edited(a) for recs in passage_readings().values() for _,a,token in recs}

    def edited(self,s):
        def known(m):
            w=m[0]
            if w in self.lang.lexicon:return w
            return self.reg.resolve(w,"NOUN",s)
        s=re.sub(r"(?<![:\w])[a-z][a-z_]*",known,s)
        return re.sub(r"([@#])(\d+)(o?)",lambda m:self.number(int(m[2]),"ordinal" if m[3] else "cardinal",mode="digits" if m[1]=="#" else "words"),s)

    def analysis(self,s,source,line):
        for token in s:
            original=source[token[6]:token[7]].lower()
            if original in {"moneth","moneths"}:
                token[:4]=["month" if original=="moneth" else "months","month","NOUN","NN" if original=="moneth" else "NNS"]
            elif original.endswith("eth") and original not in {"teeth","beneath"} and original not in ORD and token[2] not in {"VERB","AUX"}:
                token[2:4]=["VERB","VBZ"]
        N=len(s)
        words=[t[0].lower() for t in s]
        child=defaultdict(list)
        for i,t in enumerate(s):
            child[t[4]-1].append(i)
        out=[""]*N
        skip=set()
        def use(i,j,text):
            out[i]=text
            skip.update(range(i+1,j))
        for i,t in enumerate(s):
            if i in skip:continue
            w,lemma,pos,tag,head,rel,a,b=t
            lo=words[i]; raw=source[a:b]; prev=words[i-1] if i else ""; nxt=words[i+1] if i+1<N else ""
            context=source[max(0,a-100):min(len(source),b+105)]
            key=None; ends=[]
            def resolve(w,p=pos):
                return self.reg.resolve(w,p,context)
            if lo=="numeralexpression":
                val=raw.replace("21•/4097","211/4097") if line==4875 else raw
                if re.fullmatch(r"\d+/\d+",val) and int(val.split("/")[1]):
                    x,y=map(int,val.split("/"))
                    out[i]=self.number(x,"fraction",y,"digits")
                elif val.endswith("¼"):
                    out[i]=self.number(int(val[:-1]),mode="digits")+" "+self.number(1,"fraction",4,"digits")
                elif m:=re.fullmatch(r"(\d+)(gr\.?|m\.)",val):
                    out[i]=self.number(int(m[1]),mode="digits")+" "+("dam_degree" if m[2].startswith("gr") else "gal_arcminute")
                elif val=="5113294/5•00•••" and line==4898:
                    out[i]=self.number(5113294,"fraction",5800000,"digits")
                elif val=="•90/4••" and line==4964:
                    out[i]=self.number(90,"fraction",436,"digits")
                else:
                    out[i]="gal_illegibletext"
                continue
            if raw.endswith(".") and raw[:-1].isdigit():
                out[i]=self.number(int(raw[:-1]),mode="digits")+"."
                continue
            if lo in {"tychonic","tychonick","tychonicks"} or lemma.lower()=="tychonic":
                out[i]="gal_name_tycho follow:ag"+(":pl" if raw.lower().endswith("s") else "")
                continue
            if raw.lower() in {"brace","braces","braccia"} and line in {3685,4457,5111,5757,5765}:
                out[i]="gal_braccio"+(":pl" if raw.lower()!="brace" else "")
                continue
            if lo in {"faculty","faculties"}:
                out[i]="ability"+(":pl" if lo=="faculties" else "")
                continue
            if raw.lower()=="grand":
                out[i]="great:m"
                continue
            if lo in {"polite","politer"} and re.search("glass|smooth|surface|superficies|polish",context,re.I):
                out[i]="polish:psv:m"
                continue
            if lo in {"gr","gr."} and (4800<=line<=5115 or prev[:1].isdigit()):
                out[i]="dam_degree";continue
            if lo.rstrip(".") in {"m","mi","min","sec","s"} and 4800<=line<=5115 and not raw[:1].isupper():
                out[i]="gal_arcsecond" if lo.rstrip(".") in {"s","sec"} else "gal_arcminute";continue
            if raw=="*" and 4800<=line<=5120:
                out[i]="star";continue
            if lo=="andc" or raw=="&" and nxt.rstrip(".")=="c":
                use(i,min(N,i+(2 if raw=="&" else 1)),"and other:pl");continue
            if lo in {"one","each"} and nxt in {"another","other"}:
                use(i,i+2,"each_other");continue
            if lo=="at" and nxt=="once":
                use(i,i+2,resolve("immediately","ADV"));continue
            if lo in {"right","straight"} and nxt in {"line","lines"}:
                use(i,i+2,resolve("straight","ADJ")+":m "+resolve("line","NOUN")+(":pl" if nxt=="lines" else ""));continue
            if lo=="right" and nxt in {"angle","angles"}:
                use(i,i+2,"hobbes_right_angle"+(":pl" if nxt=="angles" else ""));continue
            if lo=="fixed" and nxt in {"star","stars"}:
                use(i,i+2,"gal_fixedstar"+(":pl" if nxt=="stars" else ""));continue
            if lo=="world" and nxt.startswith("system"):
                use(i,i+2,"gal_worldsystem"+(":pl" if nxt.endswith("s") else ""));continue
            if lo in {"a","an","the"} and not (raw=="A" and line>40 and (line>=6301 and len(source)==1 or
                not nxt or nxt in {",",".","to","and","or","in","be","is"} or prev in {"point","term","line","at","from","angle"})):
                if lo=="a" and nxt in {"hundred","thousand","million"}:
                    continue
                continue
            if raw.startswith("〈"):
                key="gal_"+lo
                if lo=="formulaomitted" and line in FORMULAS:
                    leaves=" and ".join(self.number(leaf,mode="digits") for leaf in FORMULAS[line])
                    key+=" gal_facsimile "+leaves
                if lo=="untranscribedscript" and line in (453,7907):key="gal_sorites"
                if lo=="twomissingpages":key=self.number(2)+" "+key
                out[i]=key
                continue
            elif re.fullmatch(r"\d+/\d+",lo) and int(lo.split("/")[1]):
                numer,denom=map(int,lo.split("/"))
                key=self.number(numer,"fraction",denom,"digits")
            elif lo in {"¼","½","¾"}:
                q={"¼":(1,4),"½":(1,2),"¾":(3,4)}[lo]
                key=self.number(q[0],"fraction",q[1],mode="digits")
            elif re.fullmatch(r"\d+(?:[,.]\d+)*(?:st|nd|rd|th)?",lo):
                number=lo.rstrip("stndrh").replace(",","")
                val=Fraction(number)
                key=self.number(val.numerator,"fraction" if val.denominator!=1 else "ordinal" if lo[-1].isalpha() else "cardinal",val.denominator,"digits")
            elif lo in CARD or lo in {"hundred","thousand","million"}:
                j=i+1
                while j<N and words[j] in (CARD.keys()|{"hundred","thousand","million","billion","and"}):
                    if words[j]=="and" and (words[j-1] not in {"hundred","thousand","million"} or j+1>=N or words[j+1] not in CARD):
                        break
                    if cardinal(" ".join(x for x in words[i:j+1] if x!="and")) is None:break
                    j+=1
                n=cardinal(" ".join(x for x in words[i:j] if x!="and"))
                if n is None:n={"hundred":100,"thousand":1000,"million":1000000}[lo]
                denword=words[j] if j<N else ""
                fractions={"halves":2,"half":2,"quarters":4,"quarter":4,**{w:v for w,v in ORD.items() if v>=3},**{w+"s":v for w,v in ORD.items() if v>=3}}
                if denword in fractions and (denword.endswith("s") or n==1):
                    den=fractions[denword]
                    use(i,j+1,self.number(n,"fraction",den));continue
                use(i,j,self.number(n));continue
            elif lo in {"second","seconds","minutes","minute"} and 4850<=line<=5120 and (prev[:1].isdigit() or prev in CARD):
                key="gal_arcsecond" if lo.startswith("sec") else "gal_arcminute"
            elif lo in ORD:
                is_fraction=ORD[lo]>=3 and prev in {"a","an"} and (not nxt or nxt in {"part","of","than","as",",",".",";",":",")"})
                key=self.number(1,"fraction",ORD[lo]) if is_fraction else self.number(ORD[lo],"ordinal")
            elif lo in {"half","twice","thrice","once"} and not (lo=="once" and pos=="SCONJ"):
                key=self.number(1,"fraction",2) if lo=="half" else self.number({"once":1,"twice":2,"thrice":3}[lo],"times")
            elif (40<line<6301 and re.fullmatch(r"[A-Z]{1,7}",raw) and raw not in
                 {"I","IT","TO","OF","BY","IN","AS","NO","AN","WE","HE","IF","ON","IS","THE","AND","HIS","WORLD","SYSTEME","FINIS","SUN","MOON","EARTH","AGAINST"}) or (line>=6301 and len(source)==1 and source.isalpha()):
                key=self.reg.sign(raw)
            elif lo in {"'s","’s","’","'"}:
                if i and out[i-1]:out[i-1]+=":poss"
                continue
            elif pos=="PUNCT" or not any(c.isalnum() for c in w):
                out[i]=w if w in ".,;:?[]()" else "." if w=="!" else "—" if lo in {"•","◊","…","▪"} else ""
                continue
            elif lo in POSSESS:key=POSSESS[lo]
            elif lo=="her":key="she:g" if rel in {"nmod:poss","det"} else "she:a"
            elif lo in self.reg.names and (raw[:1].isupper() or lo in self.reg.names and lo in {"salviati","sagredo","simplicius","copernicus","ptolemy","aristotle"}):
                key=self.reg.names[lo]
            elif lo=="to" and rel=="mark" and head and s[head-1][2] in {"VERB","AUX"}:continue
            elif rel.startswith("aux") and head and s[head-1][2] in {"VERB","AUX"} and (lo in MODALS or lemma in {"be","have","do"}):continue
            elif lo=="not" or lo=="n't":key="not"
            elif lo=="means" and pos=="VERB":key="signify"
            elif lo in {"orbit","orbits"}:key="gal_orbitalpath"
            elif lo in {"poop","poope"}:key="stern_deck"
            elif lo=="winged":key="wing:m"
            elif lo=="fore-named" or lo=="forenamed":key="before name:psv:m"
            elif lo in {"ebbing","ebbings"}:key="gal_ebbtide"
            elif lo in {"flowing","flowings"} and re.search("sea|ebb|tide",context,re.I):key="gal_floodtide"
            elif lo in {"tub","tubs"} and line in (2935,2939):key="gal_watertub"
            elif lo in {"period","periods"} and line>=6000 and re.search("tide|diurnal|annual|moneth|flux|flow|ebb",context,re.I):key=resolve("cycle")
            elif lo in {"sine","sines"}:key="math_sine"
            elif lo.rstrip(".") in {"vnivers","univers","universe"}:key="gal_cosmos"
            elif lo in {"graves","grave"} and 38<line<6301 and (lo=="graves" or re.search("bod|motion|fall|natural|weight|move",context,re.I)):
                key="heavy:m body" if lo=="graves" else "heavy"
            elif lo in {"orb","orbs"}:key="sphere"
            elif lo=="world" and re.search(r"(?i)universe|centre|heaven|constitution|finite|celestial",context):key="gal_cosmos"
            elif lo in {"degree","degrees"} and re.search(r"(?i)altit|latit|longit|circle|horizon|angle|minute|pole|equinoct|\d",context):key="dam_degree"
            elif lo=="light" and re.search(r"(?i)heavy|heavie|levity|weight|ponder|grav",context):key="light_weight"
            elif lo=="grave" and re.search(r"(?i)body|bodies|fall|weight|heavy",context):key="heavy"
            elif lo=="right" and re.search(r"(?i)line|crooked|curved|angle",context):key=resolve("straight","ADJ")
            elif lo in {"point","points"} and re.search(r"(?i)line|angle|circle|distance|figure",context):key="math_point"
            elif lo=="that" and rel in {"nsubj","obj"} and head and s[head-1][5]=="acl:relcl":key="which"
            elif lo in {"could","should","ought","must","might","may","can","shall","would","will"} and pos=="AUX":
                key=resolve({"could":"can","ought":"should","might":"may","would":"will","shall":"will"}.get(lo,lo))
            elif lo in {"i","we","me","us","you","he","him","she","they","it","them","be","am","is","are","was","were","been","being"}:
                key="be" if lemma=="be" or lo in {"am","is","are","was","were","been","being"} else resolve(lo)
            else:
                candidate=VARIANTS.get(lo,lemma.lower())
                if not self.reg.known_form(candidate,pos) and self.reg.known_form(lo,pos):
                    candidate=lo
                if lo.endswith("'s"):candidate=lo[:-2]
                key=resolve(candidate)
            if not key: raise ValueError((line,w,key))
            if pos in {"VERB","AUX"} or rel=="cop":
                kids=child[i]
                aux=[words[k] for k in kids if s[k][5].startswith("aux")]
                if rel=="aux" and lo in MODALS: ends=[]
                else:
                    if any(s[k][5]=="aux:pass" for k in kids) or tag=="VBN" and not aux and rel in {"acl","amod"}:ends.append("psv")
                    modal=next((MODALS[x] for x in aux if x in MODALS and MODALS[x] not in {"fu","cond"}),None)
                    if modal: ends.append(modal)
                    if "would" in aux:ends.append("cond")
                    if any(words[k]=="to" and s[k][5]=="mark" for k in kids):ends.append("inf")
                    elif any(a in {"has","have","had"} for a in aux):ends.append("pp" if "had" in aux else "perf")
                    elif set(aux)&{"will","shall"}:ends.append("fu")
                    elif tag=="VBG" and not aux:ends.append("cv")
                    elif rel=="amod":ends.append("m")
                    elif tag=="VB" and rel=="root" and not aux and not any(s[k][5].startswith("nsubj") for k in kids):ends.append("imp")
                    else:ends.append("pa" if tag=="VBD" or set(aux)&{"was","were","did"} else "pr")
            elif lo.endswith("'s") or lo in {"aristotles"}:ends.append("poss")
            elif tag in {"NNS","NNPS"} and not key.startswith("unta_"):ends.append("pl")
            elif pos=="ADJ" and rel=="amod":ends.append("m")
            if rel=="obj" and pos in {"NOUN","PROPN","PRON"} and not re.search(r":(?:a|g|d)\b",key):ends.append("a")
            if rel=="iobj" and pos in {"NOUN","PROPN","PRON"} and ":" not in key:ends.append("d")
            if tag in {"JJR","RBR","JJS","RBS"} and lo!=lemma and not key.startswith("unta_"):
                key=("most " if tag in {"JJS","RBS"} else "more ")+key
            out[i]=key+"".join(":"+e for e in ends if ":"+e not in key)
        return out

    def ordered(self,sent,analysis,piece):
        start=next(i for i,t in enumerate(sent) if t is piece[0])
        end=start+len(piece)
        def subtree(i):
            found={i}
            for j in range(start,end):
                if sent[j][4]==i+1 and j!=i:found.update(subtree(j))
            return found
        dest={}
        for i in range(start,end):
            if not analysis[i] or sent[i][2] not in {"VERB","AUX"}:continue
            right=i
            for j in range(i+1,end):
                if sent[j][4]==i+1 and sent[j][5] in {"obj","iobj","obl","advmod","compound:prt"}:
                    right=max(right,max(subtree(j)))
            if right>i and all(sent[j][2] not in {"PUNCT","CCONJ","SCONJ","VERB","AUX"} for j in range(i+1,right+1)):
                dest[i]=right
        ids=sorted(range(start,end),key=lambda i:(dest.get(i,i),i in dest))
        return " ".join(analysis[i] for i in ids if analysis[i])

def build():
    if (WORK/"Editorial review/approved-constructions.json.gz").is_file():
        from tools.galileo_release import rebuild
        return rebuild()
    reading=Reading()
    units=[]; uses=Counter(); previous=None
    for row,record in zip(inventory(),gzip.open(SYNTAX,"rt",encoding="utf8"),strict=True):
        n,sents=json.loads(record); assert n==row["line"]
        src=row["source"]; parts=[]
        if n in reading.manual:parts=[(0,len(src),reading.manual[n])]
        else:
            for s in sents:
                if len(s)==1 and s[0][0] in reading.passages:
                    parts.append((s[0][6],s[0][7],reading.passages[s[0][0]]));continue
                analysis=reading.analysis(s,src,n)
                for piece in chunks(s,src):
                    a,b=piece[0][6],piece[-1][7]
                    text=reading.ordered(s,analysis,piece)
                    if not text and parts:
                        olda,_,old=parts.pop()
                        parts.append((olda,b,old));continue
                    parts.append((a,b,text))
        cursor=0
        for j,(a,b,analysis) in enumerate(parts,1):
            if a<cursor:
                raise ValueError(("overlap",n,a,cursor))
            assert not src[cursor:a].strip(),(n,src[cursor:a])
            cursor=b
            if not analysis:
                if not src[a:b].strip(" .,;:?-()[]\t"):analysis="—"
                else:raise ValueError(("empty",n,src[a:b]))
            try:
                compiled=reading.lang.compile(analysis,initial=j==1 or bool(re.search(r"[.!?]\s*$",src[:a])))
            except ValueError as ex:
                raise ValueError((n,src[a:b],analysis)) from ex
            uses.update(compiled["keys"])
            units.append(dict(id=f"gal.{n:04}.{j:03}",chapter=row["chapter"],speaker=row["speaker"],
                reference=f"{n}.{j}",sourceLine=n,sourceOffsets=[a,b],source=src[a:b],analysis=analysis,**compiled))
        assert not src[cursor:].strip(),(n,src[cursor:])
    WORK.mkdir(parents=True,exist_ok=True)
    lex=reading.reg
    save(CACHE/"unresolved.json",{w:{"count":len(c),"samples":c[:2]} for w,c in sorted(lex.unknown.items(),key=lambda t:-len(t[1]))})
    save(WORK/"ledger.json.gz",{"title":TITLE,"sourceSha256":SOURCE_SHA,"units":units,"status":"working translation"})
    save(WORK/"dictionary-additions.json",{"entries":{k:e for k,e in lex.entries.items() if k in uses}})
    save(WORK/"used-vocabulary.json.gz",{k:dict(reading.lang.lexicon[k],label=reading.lang.glosses.get(k,k)) for k in uses})
    save(WORK/"unta-readings.json",reading.nums)
    print(len(units),"aligned units,",len(lex.unknown),"provisional source forms,",sum(map(len,lex.unknown.values())),"uses")

if __name__=="__main__":
    build()
