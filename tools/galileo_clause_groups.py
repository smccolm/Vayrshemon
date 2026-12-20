"""Keep source clauses and quotations together where the first layout divided them."""
from tools.galileo_source import inventory
import re

# Source line and inclusive passage ordinals. Editorial evidence retains every original id.
GROUPS={
    1:[(1,2)],29:[(13,14)],53:[(1,4),(12,14)],179:[(14,15),(44,45)],359:[(9,10)],
    369:[(2,4)],615:[(1,2)],711:[(21,22)],943:[(2,3)],1759:[(11,12)],1859:[(1,2)],
    2765:[(2,3)],2805:[(5,6)],2979:[(2,3)],3131:[(1,2)],3325:[(2,3)],3385:[(5,6)],
    3605:[(8,9)],3685:[(4,5),(9,10)],4285:[(7,8),(11,12),(21,22)],4305:[(6,7)],
    4748:[(8,9)],5401:[(19,20)],5795:[(66,67)],5963:[(1,2)],6031:[(5,6)],
    6083:[(18,21)],6095:[(1,2)],6119:[(8,9)],6137:[(7,8)],6153:[(14,15)],
    6213:[(3,4)],6223:[(26,27),(39,40)],6283:[(1,2)],6287:[(3,4),(7,8),(10,11)]
}
GROUPS.update({4596:[(1,2)],4598:[(1,3)],4614:[(1,3)]})
GROUPS.update({i:[(1,4)] for i in (4600,4602,4604,4606,4608,4610,4612,4616,4618)})
GROUPS.update({3875:[(5,6)],4115:[(5,6)],4131:[(6,7)],4453:[(2,3)],4551:[(2,3)],4688:[(1,2)]})
GROUPS.update({17:[(5,6),(12,13),(15,16),(17,18),(21,22)],25:[(1,2),(8,9)],
               27:[(2,4)],29:[(12,15)],33:[(4,5)],35:[(1,2),(3,4)],37:[(2,3)]})
GROUPS.update({113:[(8,9)],815:[(1,2)],855:[(6,7),(8,9)]})
GROUPS.update({5765:[(24,26)],5823:[(1,4)]})
GROUPS.update({4892:[(1,2)],5000:[(6,8)],5891:[(8,10)],6121:[(10,11)]})
GROUPS.update({347:[(16,17)],607:[(13,15)]})
GROUPS.update({3687:[(3,4)],3695:[(6,7)],3729:[(11,12),(13,14),(15,16),(17,18),(19,20)],
               4916:[(8,9)],4942:[(6,8),(9,10)],4946:[(2,3)],5095:[(2,3)],
               5489:[(6,9)],5529:[(9,10)],5765:[(4,7),(24,26)]})
GROUPS.update({639:[(4,5)],1275:[(10,11)],1621:[(8,10)],1863:[(8,9),(12,13)],
               2431:[(1,2)],2879:[(3,4)],3241:[(21,22)],3313:[(2,3)],3433:[(6,7)],
               3497:[(6,8)],5207:[(4,5)],5259:[(4,5)],5359:[(2,3)],5399:[(31,32)],
               5757:[(16,17)],6013:[(1,2)],6031:[(5,6),(9,10)],6239:[(30,31)],6795:[(1,2)]})
GROUPS.update({49:[(2,3),(5,6)],57:[(1,2),(3,4)],1223:[(2,4),(5,6),(10,11),(13,15),(17,18)],
               1235:[(5,6),(9,11),(12,13),(18,19)],1243:[(3,4),(8,10),(11,12),(13,15),(19,20),(24,25)]})
GROUPS[3685].append((24,27))
GROUPS[2601]=[(1,2),(3,4)]
GROUPS[791]=[(10,11)]
GROUPS[1231]=[(2,3)]
GROUPS[4213]=[(6,8)]
GROUPS[4217]=[(5,6)]
GROUPS[5399].append((6,7))
GROUPS[499]=[(10,11)]
GROUPS[3839]=[(3,4)]
GROUPS[4429]=[(17,19)]
GROUPS[4964]=[(3,5)]
GROUPS[5521]=[(6,7),(10,12)]
GROUPS[179].append((49,50))
GROUPS[355]=[(15,16)]
GROUPS[227]=[(3,4)]
GROUPS[4293]=[(4,6)]
GROUPS[5915]=[(2,5)]
GROUPS[3325]=[(2,4)]
GROUPS[5521]=[(6,7),(9,12)]
GROUPS[6223].append((45,47))
GROUPS[7841]=[(1,2)]


def group_clauses(units,alignment=None):
    sources={r["line"]:r["source"] for r in inventory()}
    continuations={f"gal.{line:04}.{ordinal:03}" for line,pairs in GROUPS.items()
                   for a,b in pairs for ordinal in range(a,b)}
    if alignment is None:
        # Keep the manually established constructions intact before considering
        # the additional joins identified by reading adjacent source fragments.
        from tools.galileo_source import CACHE
        import json
        path=CACHE/"reviewed-clause-boundaries.json"
        if path.is_file():
            selected=json.loads(path.read_bytes())["readings"]
            indices={u["id"]:i for i,u in enumerate(units)}
            mandatory=continuations|{u["id"] for u in units if re.search(r"\w$",u["source"])}
            for uid,r in sorted(selected.items(),key=lambda p:sum(len(x.split()) for x in p[1]["english"])):
                if not r["join"] or uid in mandatory:continue
                i=indices[uid]
                assert r["english"]==[units[i]["source"],units[i+1]["source"]]
                start=i;end=i+1
                while start and units[start-1]["sourceLine"]==units[i]["sourceLine"] and units[start-1]["id"] in mandatory:start-=1
                while end+1<len(units) and units[end+1]["sourceLine"]==units[i]["sourceLine"] and units[end]["id"] in mandatory:end+=1
                if sum(len(u["source"].split()) for u in units[start:end+1])<=68:
                    continuations.add(uid)
                    mandatory.add(uid)
    if alignment is not None:
        assert [part for block in alignment for part in block]==[u["id"] for u in units]
        continuations={uid for block in alignment for uid in block[:-1]}
    out=[]
    i=0
    while i<len(units):
        u=units[i]
        n=1
        while i+n<len(units):
            last=units[i+n-1]
            following=units[i+n]
            if following["sourceLine"]!=u["sourceLine"] or following["speaker"]!=u["speaker"]:break
            if last["id"] not in continuations and (alignment is not None or not re.search(r"\w$",last["source"])):break
            n+=1
        if n==1:out.append(u)
        else:
            members=units[i:i+n]
            assert len(members)==n and all(v["sourceLine"]==u["sourceLine"] and v["speaker"]==u["speaker"] for v in members)
            a,b=members[0]["sourceOffsets"][0],members[-1]["sourceOffsets"][1]
            out.append(dict(u,sourcePassages=[v["id"] for v in members],sourceOffsets=[a,b],
                source=sources[u["sourceLine"]][a:b],analysis=" ".join(v["analysis"] for v in members),
                text=" ".join(v["text"] for v in members),gloss=" · ".join(v["gloss"] for v in members),
                keys=[k for v in members for k in v["keys"]]))
        i+=n
    assert [uid for u in out for uid in u.get("sourcePassages",[u["id"]])]==[u["id"] for u in units]
    if alignment is not None:
        assert alignment==[u.get("sourcePassages",[u["id"]]) for u in out]
    return out
