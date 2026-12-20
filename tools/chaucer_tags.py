"""Readings by source token. Keep evidence in the local cache only."""

from tools.chaucer_source import *
from concurrent.futures import ProcessPoolExecutor


def mapping(s):
    return {v: k for row in s.split() for k, vs in [row.split("=")] for v in vs.split(",")}


GAM = mapping("""
listen=litheth,lytheth,lesteneth hear=heere shall=schul,schalt,schulle,schuln should=scholde,schulden,schulde,schuldest may=mot
sheriff=scherreve,scherreves,scherref,schirref,schirrefes,schereve,scherreue,schirreve,schireve
wrestle=wrastled,wrasteling,wrastling wrestler=wrasteler steward=spenser,spencer pestle=pestel
john=iohan,johan jury=quest,queste justice=iustice,iustise,iustices bequeath=biquath
young=ying anger=wraththe angry=wraththed evil=evel foot=afoote promise=beheet,biheet
shame=schame any=ony plough=plowes fetter=feteres,feteren,fetre,fetered unfetter=unfetere,unfetered
boy=gadeling fetter=feteren quickly=rapely,skeet,smertely,smartly break=tobrak,tobroken,tobarst see=seih,seyh,saugh
sixteen=sixtene since=seththen,siththen,sithen prior=priour,priours take=nome,ynome,nom
outlaw=outlawes,outlawed,wolvesheed meetinghall=moothalle deathbed=dethbedde,dethbed
ready=yare nourish=norture much=mochil,mochel country=cuntre neither=nother,nowther
know=conne,couthe,cowde,cowthe,conne house=howses throw=overthrew win=wan
hall-door=halledore judgement=iuggement judge=iuggeman deliverance=deliveraunce bind=bende
gate=yat back=rigge backbone=riggeboon,riggebon wager=wed gnaw=gnawen
wood=woode,woodes forest=woodeschawe,woodeschawes,woodelinde branch=woodebough,woodebowgh,wooderys
listen=herkeneth malefactor=schrewe jury=sisours banquet=mangery,mangerye fetch=fetten,fetteth
stair=steyre shire=schire,scherre keep=yeme,yemede shoot=schet,schitte
surprise=aspyed game=gamen prison=yprisoned bolt=ysteke,yschet cover=unhiled
strike=smot,gerte forget=foryat,forgetith forgive=foryaf broken-back=brokebak
middle=middeleste fight=fighten go=gowe,yeeden water=watir wrath=wraththe
crack=crak son=sonne heel=hele stop=bilinne split=clevede portion=dele,dalt,dalten,dalte,deleth
neighbour=neyhebours listen=lytheth,yherkeneth whistle=whiste bear=beren naked=barefoot
barefoot=barfoot beside=bisyden oath=ooth swore=swor sunday=soneday hunger=hunger
cheekbone=cheekeboon marry=wedded crown=crouned,ycrouned,croune take=tok,toke
dish=messes welcome=welcomed hall=halle escape=eschape call=clepide called=yclipped
bridge=brigge merry=merie postern=posternegate sheriff=schereves,shirreves
rightly=torightes water=watir turn=tornes joy=ioye yesterday=yestirday cartstaff=cartstaf
holy-water=holywater draw-well=drawwelle teach=bitaughte hall-door=halledore rope=ropes
james=iame jesus=iesu gamelyn=gamelyn,gamelynes,gamelyns ote=ote bounds=boundys
england=engelond king=kinges tree=tre  grow=grew
""")
EX = mapping("""
unless=butif although=albeit cloisterless=cloisterlees know=wistest,couthe,conne remember=remembered
vengeance=vengeauncetaking jurisdiction=iurisdicctioun countenance=countenaunce ever=evermore action=accion
mortify=mortified since=forasmuchel jesus=iesus subjection=subieccion cause=encheson poisonous=venemouse
swear=iurare,iurabis entirely=omnino truth=veritate judgement=iudido justice=iustida geomancy=geomancie
perform=perfourneth reward=guerdoun sacrament=sacraments angel=aungeles furthermore=fortherover nineteen=nynetene
""")
HEADINGS = mapping("""
complete=complete work=works geoffrey=geoffrey,geffrey chaucer=chaucer,chaucers group=group appendix=appendix
canterbury=caunterbury,canterbury tale=tales,tale prologue=prologe,prolog,prologue,prologus
knight=knightes,knight miller=miller,millere,milleres reeve=reeve,reves cook=cok,cook,cokes
man=man,mannes law=lawe,law shipman=shipman,shipmannes prioress=prioress,prioresse,prioresses
sir=sir thopas=thopas melibee=melibeus,melibee monk=monk,monkes nun=nonne priest=preestes,prestes
physician=phisiciens word=wordes,words pardoner=pardoners,pardoner wife=wife,wyf,wyves
bath=bathe,bath friar=frere,freres,friar summoner=somnour,somno(u)r,somonour,somonours,somnours
clerk=clerk,clerkes merchant=merchant,marchantes squire=squieres,squier franklin=frankeleyne,franklin,frankeleyn,frankeleyns,frankelin
second=seconde,secunda,secundam canon=canon,chanons,chanoun,chanouns yeoman=yeoman,yeman,yemannes
manciple=manciple,maunciple,maunciples parson=parson,persone,persones gamelyn=gamelyn
here=here,heer begin=biginneth,bigynneth,bigy(n)neth,beginneth,incipit
end=endeth,ended,explicit follow=folweth,folwen,sequitur part=pars first=prima third=tercia fourth=quarta fifth=quinta
between=bitwene,bitween host=host,hoost merry=mery,murye,merye company=companye
stop=stinteth oxford=oxenford,oxonford prudence=prudence lady=lady end=explicit,ended,endeth
behold=bihold,biholde cock=cok hen=hen chanticleer=chauntecleer pertelote=pertelote
january=ianuarie leave=leve maker=makere redemption=redempcio 
""")
PLAIN = mapping("""
also=eke truly=certes,soothly,wisly,iwis person=wight people=folk sir=sire said=quoth call=clepe
go=wend listen=hearken intend=mean hear=hear well=wel nothing=nought that=thilk before=ere,erst
often=oft always=aye yes=yea to=unto near=nigh between=betwixt therefore=wherefore
unless=but-if think=ween believe=trow since=sith sadly=woefully happen=befall,betide
fear=dread wait=abide angry=wroth happy=blissful once=whilom same=ilk though=al
cease=stint take=hent dwell=wone strike=smite avoid=eschew desire=lust know=wit
say=quoth noble=gentil cruel=cruelty death=decease judge=deem merry=jolly marry=wed
wealth=richesse greed=avarice wrath=ire truth=sooth promise=troth example=ensample pleasure=pleasance
perhaps=peradventure nevertheless=natheless certainly=sickerly sure=sicker gladly=fain
everybody=everich-on two=tway first=erst must=ought time=tyme sweet=soot
""")


def fake(w, x, t="n1", b="n"):
    return (w, x, t, b, x, "")


def annotate():
    certain, forms = pickle.load(open(CACHE / "align.pkl", "rb"))
    normal = defaultdict(Counter)
    for w, vs in forms.items():
        normal[matchform(w)].update(vs)
    rows = {}
    via = Counter()
    for i, s in enumerate(LINES):
        if not s:
            continue
        ts = []
        k = kind(i)
        mm = list(WORD.finditer(s))
        for j, m in enumerate(mm):
            w = m[0]
            o = fold(w)
            seq = certain.get((i, j), [])
            if len(seq) > 1 and matchform("".join(y[0] for _, y in seq)) != matchform(w):
                seq = [p for p in seq if matchform(p[1][0]) == matchform(w)] or seq
            if seq and len(seq) == 1 and matchform(seq[0][1][0]) != matchform(w) and o in forms:
                q = seq[0][1]
                if q[1] not in {v[1] for v in forms[o]} and (
                    q[1] in {"the", "be", "of", "that", "he", "a", "in", "and", "i"}
                    or sum(forms[o].values()) > 4
                ):
                    seq = []
            how = "aligned"
            if not seq:
                how = "form"
                if k in ("contents", "heading") and o in HEADINGS:
                    seq = [("", fake(w, HEADINGS[o]))]
                    how = "rubric"
                elif i >= 22362 and o in GAM or o in EX and o not in forms:
                    x = GAM.get(o, EX.get(o))
                    tag = "n1"
                    b = "n"
                    if x in ("gamelyn", "ote", "bounds", "john", "james", "jesus"):
                        tag, b = "np1", "n#propn"
                    elif x in ("may", "shall", "should", "know", "will"):
                        tag, b = "vmb", "v%pr_3"
                    elif o in ("lesteneth", "litheth", "lytheth", "fetteth", "torightes"):
                        tag, b = "vv2-imp", "v%imp"
                    elif o in (
                        "biquath",
                        "seyh",
                        "seih",
                        "foryat",
                        "foryaf",
                        "gerte",
                        "nom",
                        "nome",
                        "tobrak",
                        "toke",
                        "smot",
                        "dalte",
                        "dalten",
                        "yeeden",
                        "clevede",
                        "halp",
                        "bispak",
                        "bitaughte",
                    ) or o.endswith("ed"):
                        tag, b = "vvd", "v%pt_3"
                    elif o.startswith("y") and len(o) > 4:
                        tag, b = "vvn", "v%ppl"
                    elif o.endswith("es"):
                        tag, b = "n2", "n%pl"
                    seq = [("", fake(w, x, tag, b))]
                    how = "supplied"
                else:
                    vv = (
                        forms.get(o)
                        or normal.get(matchform(o))
                        or normal.get(matchform(o.replace("sch", "sh").replace("i", "j")))
                    )
                    if vv:
                        seq = [("", vv.most_common(1)[0][0])]
                    else:
                        seq = [("", fake(w, o))]
                        how = "other"
            if (
                k in ("contents", "heading")
                and o in ("s", "a", "i")
                and (o == "s" and m.start() > 0 and s[m.start() - 1] == "’" or "GROUP" in s)
            ):
                how = "rubric"
            post = s[m.end() : mm[j + 1].start() if j + 1 < len(mm) else len(s)]
            via[how] += 1
            for idx, (ref, (word, x, tag, b, ml, meaning)) in enumerate(seq):
                if not x or not re.search("[a-z]", x):
                    x = o
                if k in ("heading", "contents") and o in HEADINGS:
                    x = HEADINGS[o]
                if x == "the" and o in ("thee", "the") and tag.startswith("pn"):
                    x = "thou"
                if m[0].isupper() and "GROUP" in s and len(o) == 1:
                    x = "group-" + o
                    tag, b = "n1", "n"
                if o == "s" and m.start() > 0 and s[m.start() - 1] == "’":
                    x = "possessive"
                    tag, b = "gen", "n%gen"
                ts.append(
                    dict(
                        i=i,
                        j=j,
                        w=w,
                        x=x,
                        t=tag,
                        b=b,
                        r=ref,
                        how=how,
                        post=post if idx == len(seq) - 1 else "",
                        d=meaning,
                        ml=ml,
                    )
                )
        rows[i] = ts
    print(via, flush=True)
    pickle.dump(rows, open(CACHE / "tags.pkl", "wb"))


def modern(t):
    w = t["x"]
    s = fold(t["w"])
    b = t["b"]
    p = t["t"]
    if p.startswith("np"):
        return w.title()
    if "obj" in b:
        return dict(i="me", he="him", she="her", we="us", they="them", thou="you").get(w, w)
    if w == "be":
        return "was" if "pt_" in b else "is" if "pr_3" in b else "are" if "pr_" in b else "be"
    if w == "have":
        return "had" if "pt_" in b else "has" if "pr_3" in b else "have"
    if w == "do":
        return "did" if "pt_" in b else "does" if "pr_3" in b else "do"
    if w == "ne":
        return "nor" if p == "ccx" else "not"
    if w == "thou":
        return "you"
    if w == "thy":
        return "your"
    if w == "i":
        return "I"
    if w in ("his", "my", "her", "our", "their", "your"):
        return w
    if w == "quoth":
        return "said"
    if w == "wit" and p.startswith("n"):
        return "mind"
    w = PLAIN.get(w, w)
    if p.startswith("v") and not p.startswith("vm"):
        if "pt_" in b or "%ppl" in b:
            return dict(
                go="went",
                say="said",
                come="came",
                take="took",
                see="saw",
                tell="told",
                give="gave",
                get="got",
                find="found",
                think="thought",
                speak="spoke",
                know="knew",
                make="made",
                begin="began",
                hear="heard",
                ride="rode",
                stand="stood",
                sit="sat",
                run="ran",
                feel="felt",
            ).get(w, w.rstrip("e") + "ed")
        if "%pr_3" in b:
            return w + "s"
    if p == "n2":
        return dict(man="men", woman="women", child="children").get(w, w + "s")
    return w


def init():
    global parser
    sys.path.insert(0, str(ROOT / ".local/riemann-parser"))
    from ufal.udpipe import Model

    parser = Model.load(str(ROOT / ".local/riemann-parser/english-ewt-ud-2.5-191206.udpipe"))


def parsed(batch):
    from ufal.udpipe import Sentence

    res = []
    for sent in batch:
        s = Sentence()
        which = {}
        for i, (w, q) in enumerate(sent):
            which[len(s.words)] = i
            s.addWord(w)
            if q:
                s.addWord(q)
        parser.tag(s, parser.DEFAULT)
        parser.parse(s, parser.DEFAULT)
        res.extend((s.words[n].deprel, which.get(s.words[n].head, -1), i) for n, i in which.items())
    return res


def parse():
    rows = pickle.load(open(CACHE / "tags.pkl", "rb"))
    sentences = []
    cur = []
    tok = []
    for i, ts in rows.items():
        if i - 1 not in rows or kind(i) != kind(i - 1) or len(cur) >= 48:
            if cur:
                sentences.append(cur)
                cur = []
        for t in ts:
            q = re.search("[.,;:!?]", t["post"])
            q = q[0] if q else ""
            cur.append((modern(t), q))
            tok.append(t)
            if q in (".", "?", "!", ";", ":") or len(cur) > 60:
                sentences.append(cur)
                cur = []
    if cur:
        sentences.append(cur)
    with ProcessPoolExecutor(7, initializer=init) as pool:
        offset = 0
        for batch in pool.map(parsed, [sentences[i : i + 80] for i in range(0, len(sentences), 80)]):
            for rel, head, idx in batch:
                tok[offset].update(rel=rel, head=offset - idx + head if head != -1 else -1, index=offset)
                offset += 1
    assert offset == len(tok)
    pickle.dump(rows, open(CACHE / "parsed.pkl", "wb"))
    print("parsed", offset)


if __name__ == "__main__":
    annotate()
    parse()
