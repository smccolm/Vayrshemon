"""Reproduce the directed door readings and check their continuous clitic groups."""
import json
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

from ..native import require
from ..pronunciation import VOWELS, decisions, vowel
from ..voice import HERE, LOCAL, RATE
from .api import Engine
from .composition import reading, synthesize
from .library import NAMES, dump
from .sound import de_ess, measure, pack, unpack_wav

DOOR = f"dɑɾ{vowel(5,True)}ɛl {reading('Åel’mç')[0]} ɾ{vowel(25,True)}owjɑ."
CHILD = f"{reading('Yems×’mç')[0]} pˈɛl ibs{vowel(37,True)}izjɑ."
DIRECTIONS = [
    dict(cue=0, phones=DOOR, speed=.76, gapMs=460, intent="Observe the open door.",
         knots=[[1,0,0,1],[8,0,0,1],[10,0,0,.94],[12,.35,.04,.91],[14,.4,.08,.85],
                [16,.23,.09,.86],[18,0,0,1],[28,0,0,1]]),
    dict(cue=1, phones=CHILD, gapMs=460, intent="Notice the wet child."),
    dict(cue=2, phones="ɾɔmɑjɛmszˌɑɾunθˈɛnɡɛt pˈɛl wɛmˈizjɑ.", gapMs=550,
         intent="Leave the judgement open."),
    dict(cue=3, phones=DOOR, speed=.706, gainDb=-2.1, gapMs=650, intent="Offer a welcome.",
         knots=[[1,-1,-.19,.96],[8,-.4,-.1,.90],[9,.15,.03,.65],[11,1,.08,.99],
                [13,1.2,.15,.84],[15,1.35,.13,.77],[17,1.2,.04,1.04],
                [23,.2,-.1,1.14],[28,-1.1,-.24,1]])
]


def door_word_preview():
    """One listening alternative for the first rēowya. Keep the other occurrence intact."""
    phones = DOOR.replace(" ɾˈiːowjɑ."," ɹˈiːjowjɑ.")
    knots = DIRECTIONS[0]["knots"][:-1]+[[len(phones),0,0,1]]
    return dict(scope="word",score=dict(phones=phones,speed=.76,knots=knots),synthesisStart=35100,
                reason="Give rēowya a softer r and ease ē into o with a light glide. "
                       "Listen for the hard attack and the extra s. Both marks share this word preview.")


def corrected_door(engine):
    """Revoice only the two occurrences in the door study, using each line's own score."""
    first = door_word_preview()
    returning = DIRECTIONS[3]
    phones = first["score"]["phones"]
    knots = returning["knots"][:-1]+[[len(phones),*returning["knots"][-1][1:]]]
    last = dict(scope="word",score=dict(phones=phones,speed=returning["speed"],knots=knots),
                synthesisStart=37337,reason="Keep the welcome softer, carrying the r directly into ē.")
    source,original = engine.store.take("door")
    key = "door"
    edits = []
    for cue,request in ((0,first),(3,last)):
        words = engine.call("detail",dict(take=key))["wordEstimates"]
        word, = [w for w in words if w["cue"]==cue and w["word"]=="rēowya"]
        note = engine.call("report",dict(take=key,sampleRange=word["sampleRange"],
                                         note="Rehearse a smooth initial r."))
        preview = engine.call("propose",dict(request,issue=note["issue"],version=1))
        key = preview["candidate"]
        engine.call("verify",dict(take=key))
        edits.append(preview["change"])
    result,raw = engine.store.take(key)
    # The standalone study needs no scratch database or synthetic issue IDs.
    for field in ("parent","parentAudioSha256","change"):
        result.pop(field)
    result.update(take="door-corrected",title=NAMES["door-corrected"],kind="study",
                  format="speech.take.1",sourceTitle=source["sourceTitle"],
                  sourceTake="door",sourceAudioSha256=source["audioSha256"],wordRepairs=edits)
    before,after = unpack_wav(original),unpack_wav(raw)
    mask = np.ones(len(before),dtype=bool)
    for edit in edits:
        mask[slice(*edit["measurements"]["wordRange"])] = False
    require(len(after)==len(before) and np.array_equal(before[mask],after[mask]),
            "Audio outside the two occurrences changed")
    return result,raw


def then_preview():
    return dict(scope="range", deEss=dict(sampleRange=[161276,164040],cutoffHz=3900,reductionDb=30),
                reason="Carry the n into a soft th in the child's line. Ease the hiss before then "
                       "without touching the earlier written sz or changing the rhythm.")


def child_intonation_preview():
    """Phrase 02 of door-clear. Follow the author's relative accents in this voice."""
    # The weak syllables recede between two beats. Keep ē and ’mū joined.
    # The light y onset into ybsōizya belongs only to this reading.
    score = dict(phones="jˈɛmsiːmjuː pˌɛl jɪbsˈoʊizjɑ.",speed=.8,knots=[
        [1,5.7,.16,.82],[2,2.1,.13,.7],[3,-2.3,-.1,.8],[4,-4.1,-.21,.73],
        [5,-4.1,-.14,1.06],[6,-5.9,-.5,.65],[7,-5.3,-.6,.65],[8,-3.18,-.48,1.25],
        [10,-2.4,-.45,1.41],[11,-4.65,-.5,1.39],[12,-1.8,-.25,1.23],
        [13,2.03,.11,1.11],[14,2.08,.22,1.24],[15,.7,.05,1.07],[16,-.72,-.15,1.22],
        [17,-1.2,-.29,.86],[18,.35,-.21,1.19],[19,.85,-.16,1.14],[20,.4,-.1,1.01],
        [21,-.5,-.06,1.01],[22,-.9,-.15,.91],[23,-.75,-.1,.95],[24,2.8,.09,1.05],
        [25,-2,.09,.98],[26,-2,-.15,.77],[27,-1.25,-.02,.85],[28,-.8,.16,.97],[29,-1,0,1]])
    # Measured from the trimmed cue onset in ms. Ease away from both accents,
    # then let the final vowel out past the z without forcing a pitch on it.
    levels = [(0,0),(100,1.25),(159,.5),(224,-3.7),(275,-5.9),(368,-1.8),(431,-2.6),
              (484,-6.8),(554,-10.2),(642,-10.1),(710,-9.3),(797,-6.6),(890,-5),
              (960,-3.7),(1057,.05),(1082,-.9),(1150,-7.9),(1220,-9.5),(1299,-10.25),
              (1362,-5.8),(1435,-2.4),(1530,-.55),(1605,-2.4),(1664,-4.75),(1740,-4.8),
              (1810,-5.2),(1880,-4.4),(1945,-3.5),(1992,-1.1),(2060,2.6),(2110,4.1),(2190,-3)]
    # The new cue uses 54,688 samples. Return the saved 922 to the following gap.
    patch = dict(gainCurve=[[ms*RATE//1000,db] for ms,db in levels],gapDeltaMs=922*1000/RATE)
    return dict(scope="phrase",score=score,patch=patch,
                reason="Let her notice the wet child. Lean on Yem, soften through ē’mū, "
                       "then lift on pel and carry it into ybsōizya. Let ōi rise and fall before a soft ya.")


def child_intonation(engine):
    """Reproduce a preview in a scratch library. Publish only the synthetic voice."""
    key = "door-clear"
    source,wav = engine.store.take(key)
    note = engine.call("report",dict(take=key,cue=1,note="Rehearse the second line."))
    revision = engine.call("propose",dict(issue=note["issue"],version=1,**child_intonation_preview()))
    engine.call("verify",dict(take=revision["candidate"]))
    pair = engine.call("compare",dict(issue=note["issue"]))
    changed,raw = engine.store.take(pair["candidate"])
    before,after = unpack_wav(wav),unpack_wav(raw)
    (a,b),(start,end) = pair["ranges"]
    require(a==start and end-start==54688 and len(before)==len(after)
            and np.array_equal(before[b:],after[b:]) and np.array_equal(before[:a],after[:a])
            and source["cues"][2:]==changed["cues"][2:],"Check the child cue and its surrounding timing")
    return pack(after[start:end]),pack(np.concatenate([before[a:b],np.zeros(RATE//2,"<i2"),after[start:end]]))


def clear_door(engine):
    """Apply the localized correction to the study with both rēowya repairs."""
    source,original = engine.store.take("door-corrected")
    before = unpack_wav(original)
    mark = [161276,169969]
    require(measure(before[slice(*mark)])["pcmSha256"]==
            "981993b7f60bf3ed423e024a495da74b7e0ea49b31732d656906fc907b771d6f",
            "Review the new recording before reusing these coordinates")
    note = engine.call("report",dict(take=source["take"],sampleRange=mark,
                                      note="Rehearse the transition into then."))
    preview = engine.call("propose",dict(then_preview(),issue=note["issue"],version=1))
    engine.call("verify",dict(take=preview["candidate"]))
    pair = engine.call("compare",dict(issue=note["issue"]))
    result,raw = engine.store.take(pair["candidate"])
    result.update(take="door-clear",title=NAMES["door-clear"],kind="study",
                  sourceTitle=source["sourceTitle"])
    a,b = pair["ranges"][0]
    return result,raw,pack(np.concatenate([x[a-RATE//5:b+RATE//5] for x in (before,unpack_wav(raw))]))


def connected_door(engine):
    """Regenerate the third cue through Kokoro and retain its earlier hiss repair."""
    source,wav = engine.store.take("door-clear")
    note = engine.call("report",dict(take="door-clear",cue=2,note="Rehearse the stop transition."))
    proposal = engine.call("propose",dict(issue=note["issue"],version=1,scope="phrase",
        score=dict(stopTiming="connected-v1"),
        reason="Carry the thought through the end of thenget into pel without a second pause."))
    engine.call("verify",dict(take=proposal["candidate"]))
    pair = engine.call("compare",dict(issue=note["issue"]))
    info,rendered = engine.store.take(pair["candidate"])
    (a,b),(start,end) = pair["ranges"]
    trace = info["cues"][2]["score"]
    # A score change regenerates the whole phrase, including the earlier th.
    # Check this render before reusing the local treatment at the same burst.
    require(a==start and trace["stopJoins"]==[dict(symbol=21,phones="t p",
            originalFrames=[7,5],frames=[4,3])]
            and measure(unpack_wav(rendered)[start:end])["pcmSha256"]==
            "1043e0a8b86463cf78b5356f519f4935e954365fc08e36828f65e2b46d67aa89",
            "Listen again and locate th before applying the earlier correction")
    treatment = then_preview()["deEss"]
    raw,levels = de_ess(rendered,**treatment)
    before,after = unpack_wav(wav),unpack_wav(raw)
    require(np.array_equal(before[:a],after[:start]) and np.array_equal(before[b:],after[end:]),
            "Surrounding speech or a deliberate pause changed")
    info["change"]["afterSynthesis"] = dict(deEss=treatment,measurements=levels)
    info["change"]["measurements"]["after"] = measure(after[start:end])
    info["sourceTitle"] = source["sourceTitle"]
    info = engine.store.save(NAMES["door-connected"],"study",info,raw,"door-connected")
    engine.call("verify",dict(take=info["take"]))
    comparison = np.concatenate([before[a:b],np.zeros(RATE//2,"<i2"),after[start:end]])
    return info,raw,pack(comparison)


def welcome(engine):
    """The door is given information on the return. Put the accent on 'open'."""
    key = "door-connected"
    plan = engine.call("intonation",dict(take=key,cue=3))
    layers = plan["layers"]
    require([w["word"] for w in plan["wordEstimates"]]==["Darāel","āel’mū","rēowya"],
            "Check the door word alignment")
    for lane,values in (("sentence",[-.9,-1.8,1.8,1.1,-.6,-1.1]),
                        ("words",[0,-.4,-.8,0,2.2,1.5,0,-1.9,-.4])):
        for node,offset in zip(layers[lane],values,strict=True):
            node[1] = offset
    reason = ("The wet child has come inside and eaten. Take the weight off the familiar door, "
              "lift āel’mū (open) in welcome and let rēowya settle.")
    result = engine.call("tune",dict(take=key,expectedAudio=plan["audioSha256"],cue=3,
                                    layers=layers,reason=reason,title=NAMES["door-welcome"]))
    engine.call("verify",dict(take=result["take"]))
    record,raw = engine.store.take(result["take"])
    record.update(take="door-welcome",kind="study")
    pcm = unpack_wav(raw)
    first,last = [pcm[slice(*record["cues"][i]["sampleRange"])] for i in (0,3)]
    two = np.concatenate([np.zeros(RATE//10,"<i2"),first,np.zeros(RATE//3,"<i2"),last])
    return record,raw,pack(two)


def perform(engine):
    books = engine.call("books", {"query":"Comprehensive Vayrshemon Grammar - Letter"})["books"]
    require(len(books)==1, "Select the grammar edition")
    selection = dict(book=books[0],first="ch53.002",count=4)
    plan = engine.call("plan", selection)
    require(plan["cues"][0]["native"]==plan["cues"][3]["native"],"Expected the repeated line")
    selection.update(expectedBook=plan["bookSha256"],directions=DIRECTIONS,title="The door is open")
    original = engine.call("render", dict(selection,stopTiming="original"))
    key = original["take"]
    info = engine.call("inspect", {"take":key})
    edits = []
    for i,ms in ((0,118),(3,151)):
        report = engine.call("report",dict(take=key, cue=i, note="Stray consonant before the door word."))
        revision = engine.call("propose",dict(issue=report["issue"],version=1,
                              patch={"trimStartMs":ms},reason="Remove the isolated sound before the d."))
        edits.append(revision["change"])
        key = revision["candidate"]
    engine.call("verify",{"take":key})
    result, raw = engine.store.take(key)
    info.update(take="door",kind="study",recipe=selection,repairs=edits,
                originalAudioSha256=info["audioSha256"])
    info.pop("stopTiming",None)  # Keep the historical receipt byte-identical.
    for field in ("samples","seconds","measurements","audioSha256","cues"):
        info[field] = result[field]
    return info,raw


def hesitate(engine):
    report = engine.call("report",dict(take="door",cue=3,
        note="Try holding back. She has just noticed that the door is still open."))
    # The hesitation belongs to the model score. All native signs stay identical.
    score = dict(phones=DOOR.replace(" ","… ",1),speed=.81,knots=[
        [1,1.6,.03,.92],[6,2.2,.06,1.08],[10,-.9,0,1.6],[12,-1.3,0,.98],
        [14,-1.6,.06,.9],[16,-2.1,.05,.85],[18,-2.6,-.1,.93],
        [24,-1.9,-.13,1.07],[29,2.4,-.14,1.17]])
    alternative = engine.call("propose",dict(issue=report["issue"],version=1,
        reason="Let the thought catch at the open door.",score=score,patch=dict(gainDb=-.6)))
    engine.call("verify",dict(take=alternative["candidate"]))
    info,raw = engine.store.take(alternative["candidate"])
    info.update(take="door-hesitation",kind="study",title="The door is open · Hesitation")
    start = info["cues"][3]["sampleRange"][0]
    before,after = (unpack_wav(wav) for wav in (engine.store.take("door")[1],raw))
    require(np.array_equal(before[:start],after[:start]),"An earlier phrase moved")
    margin = start-RATE//5
    return info,raw,pack(np.concatenate([before[margin:],after[margin:]]))


def barred_vowels():
    """Keep the second half of a continuous performance after a consonant exercise."""
    phones = [vowel(i,True) for i in VOWELS]
    text = ", ".join("p"+x for x in phones)+". "+", ".join(phones)+"."
    wave,score = synthesize(text,.75)
    start = round(RATE*2.38)
    require(len(wave)>start+RATE*2 and np.max(abs(wave[start-240:start+240]))<.01,
            "Recheck the vowel exercise cut")
    audio = pack(np.pad(np.rint(wave[start:]/np.max(abs(wave))*21500).astype("<i2"),(0,10200)))
    return audio,dict(pronunciation=decisions(),modelInput=text,score=score,
                      startSample=start,rateHz=RATE,kind="Vowel exercise")


def continuity(info, raw, index):
    """Check the voiced interior of āel’mū. The windows are specific to this study.

    Use the model's 25 ms timing estimates, allowing one frame on entry and
    two on exit for coarticulation. Do not apply this test to consonant closures.
    """
    cue = info["cues"][index]
    a,b = cue["sampleRange"]
    words = cue["modelInput"].split()
    require(cue["roman"].split()[1]=="āel’mū" and len(words)==3, "Unexpected study word")
    score = cue["score"]
    trim = sum(r["patch"]["trimStartMs"] for r in info.get("repairs",[]) if r["cue"]==index)
    # Frame 0 is the model's opening marker. Cumulative frames give symbol starts.
    times = np.cumsum(score["frames"])*(RATE//40)-score["trimSamples"]-trim*(RATE//1000)
    start = len(words[0])+1
    left = int(times[start])+RATE//40
    right = int(times[start+len(words[1])])-RATE//20
    x = unpack_wav(raw)[a:b].astype(float)
    require(0<=left<right<=len(x) and right-left>=RATE//3, "Review the clitic window")
    rms = np.sqrt(np.mean(x[left:right].reshape(-1,RATE//200)**2,axis=1))
    db = 20*np.log10(np.maximum(rms,1e-9)/np.max(abs(x)))
    return dict(take=info["take"],audioSha256=info["audioSha256"],cue=index,
                interiorSamples=[a+left,a+right],quietMs=int((db < -42).sum())*5,
                minimumDbRelativeToCuePeak=round(float(db.min()),2))


def compare_joins(info,raw,other,wav):
    """Use whole cues at original gain. No stretch, fades or processing."""
    with ZipFile(HERE/"Archive"/"Before continuous clitics.zip") as z:
        prior = json.loads(z.read("Listening/door.json"))
        original = z.read("Listening/door.wav")
        prior_alt = json.loads(z.read("Listening/door-hesitation.json"))
        original_alt = z.read("Listening/door-hesitation.wav")
    def measurements(first,master,last,alternative):
        return [continuity(first,master,0),continuity(first,master,3),continuity(last,alternative,3)]
    checks = dict(word="āel’mū",windowMs=5,thresholdDbRelativeToCuePeak=-42,
                  before=measurements(prior,original,prior_alt,original_alt),
                  after=measurements(info,raw,other,wav))
    require(all(row["quietMs"]==0 for row in checks["after"]),"Review a break within āel’mū")
    def last_line(data,audio):
        a,b = data["cues"][3]["sampleRange"]
        return unpack_wav(audio)[a-RATE//8:b+RATE//3]
    pair = np.concatenate([last_line(prior,original),last_line(info,raw)])
    return pack(pair),checks


def publish(name,data):
    path = HERE/"Listening"/name
    if path.exists():
        require(path.read_bytes()==data, f"Different {name} result. Original retained.")
    else:
        with path.open("xb") as f:
            f.write(data)


def main():
    with TemporaryDirectory(dir=LOCAL) as folder:
        info,raw = perform(Engine(folder))
        publish("door.wav",raw)
        publish("door.json",(dump(info)+"\n").encode())
        fixed,clean = corrected_door(Engine(folder))
        publish("door-corrected.wav",clean)
        publish("door-corrected.json",(dump(fixed)+"\n").encode())
        clear,reading,comparison = clear_door(Engine(folder))
        publish("door-clear.wav",reading)
        publish("door-clear.json",(dump(clear)+"\n").encode())
        publish("then-comparison.wav",comparison)
        connected,reading,comparison = connected_door(Engine(folder))
        publish("door-connected.wav",reading)
        publish("door-connected.json",(dump(connected)+"\n").encode())
        publish("stop-timing-comparison.wav",comparison)
        invitation,reading,pair = welcome(Engine(folder))
        publish("door-welcome.wav",reading)
        publish("door-welcome.json",(dump(invitation)+"\n").encode())
        publish("door-intonation-comparison.wav",pair)
        child,comparison = child_intonation(Engine(folder))
        publish("child-intonation.wav",child)
        publish("child-intonation-comparison.wav",comparison)
        other,wav,pair = hesitate(Engine(folder))
        publish("door-hesitation.wav",wav)
        publish("door-hesitation.json",(dump(other)+"\n").encode())
        publish("door-returns.wav",pair)
        comparison,checks = compare_joins(info,raw,other,wav)
        publish("clitic-comparison.wav",comparison)
        publish("clitic-comparison.json",(dump(checks)+"\n").encode())
        clip,record = barred_vowels()
        publish("barred-vowels.wav",clip)
        publish("barred-vowels.json",(dump(record)+"\n").encode())
    print(info["audioSha256"],info["seconds"])
    print(other["audioSha256"],other["seconds"])


if __name__=="__main__":
    main()
