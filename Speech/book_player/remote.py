"""Bounded, same-user calls to a running Book Player. Coordinates are source samples."""
from jsonschema import Draft202012Validator

from ..native import require
from ..voice import RATE
from .timeline import STEPS


def number(lo,hi):
    return dict(type="integer",minimum=lo,maximum=hi)


SAMPLE = number(0,10**10)
MARK = dict(type="string",pattern="^[a-f0-9]{32}$")
BOOK = dict(type="string",pattern="^(paradise-lost|[a-f0-9]{64})$")
OPTIONAL = {"library":{"offset","limit","query"},"openBook":{"play"}}
ARGS = {
    "library":{"offset":number(0,10**6),"limit":number(1,5),"query":dict(type="string",maxLength=160)},
    "openBook":{"book":BOOK,"play":dict(type="boolean")},
    **{action:{} for action in ("state","play","pause","stop","previous","next","replay",
                                "addBookmark","clear","fit","prepare","pausePreparation","verse")},
    "loop":{"enabled":dict(type="boolean")},
    "fullscreen":{"enabled":dict(type="boolean")},
    "step":{"unit":dict(enum=list(STEPS))},
    "speed":{"percent":number(5,100)},
    "volume":{"percent":number(0,100),"muted":dict(type="boolean")},
    "page":{"page":number(1,10**7)},
    "chapter":{"chapter":number(1,10**7)},
    "seek":{"passage":number(0,10**7),"sample":SAMPLE},
    "select":{"start":SAMPLE,"end":SAMPLE},
    "view":{"start":SAMPLE,"end":SAMPLE},
    "report":{"note":dict(type="string",minLength=1,maxLength=2000)},
    "bookmark":{"id":MARK},
    "removeBookmark":{"id":MARK},
    "restoreBookmark":{"id":MARK},
}
SCHEMA = {"oneOf":[dict(type="object",properties={"action":{"const":action},**fields},
                        required=["action",*(k for k in fields if k not in OPTIONAL.get(action,set()))],
                        additionalProperties=False)
                   for action,fields in ARGS.items()]}
validate = Draft202012Validator(SCHEMA).is_valid


def dispatch(desk,action,**args):
    require(validate(dict(action=action,**args)),"Invalid Book Player request")
    if action=="library":
        require(desk.shelf is not None,"Open the main player for the library")
        if desk.tl:
            desk.save()
        args.setdefault("limit",5)
        return dict(current=desk.lib.book.id,**desk.shelf.entries(**args))
    if action=="openBook":
        desk.open_book(args["book"],args.get("play",False))
    require(desk.tl is not None,"Indexing the book")
    tl, out, lib = desk.tl, desk.out, desk.lib
    media = desk.media
    mark = None
    if action=="play":
        if not out.playing:
            desk.start()
    elif action=="pause":
        desk.pause()
    elif action=="stop":
        desk.stop()
    elif action in ("previous","next"):
        desk.skip(1 if action=="next" else -1)
    elif action=="replay":
        desk.replay_current()
    elif action=="loop":
        if args["enabled"]!=media.repeat.isChecked():
            media.repeat.setChecked(args["enabled"])
            desk.repeat_changed()
    elif action=="fullscreen":
        if args["enabled"]!=desk.isFullScreen():
            desk.toggle_fullscreen()
    elif action=="step":
        desk.step.setCurrentText(args["unit"])
    elif action=="speed":
        media.set_speed(args["percent"])
    elif action=="volume":
        media.set_mix(args["percent"],args["muted"])
    elif action=="chapter":
        desk.choose(args["chapter"]-1)
    elif action=="verse":
        desk.verse()
    elif action=="page":
        require(args["page"]<=desk.page.maximum(),"Page outside this audiobook")
        desk.page.setValue(args["page"])
        desk.page_go()
    elif action=="seek":
        i,s = args["passage"],args["sample"]
        require(i in tl.ready and s<tl.ready[i]["length"],"Unprepared or invalid position")
        desk.go(i,s)
    elif action in ("select","view"):
        a,b = tl.bounds(desk.location[0])
        start,end = a+args["start"],a+args["end"]
        require(a<=start<end<=b,"Outside prepared chapter")
        if action=="select":
            desk.pick([start,end])
        else:
            require(end-start<=60*RATE,"A waveform covers at most 60 seconds")
            left,right = tl.window(start)
            desk.wave.zoom = max(1,(right-left)/(end-start))
            desk.wave.set_view(start,end-start)
    elif action=="clear":
        desk.clear_selection()
    elif action=="fit":
        desk.wave.fit()
    elif action=="addBookmark":
        mark = desk.add_mark()
    elif action=="bookmark":
        found = next((m for m in desk.marks() if m["id"]==args["id"]),None)
        require(found is not None,"Unknown bookmark")
        desk.open_mark(found)
    elif action in ("removeBookmark","restoreBookmark"):
        lib.remove(args["id"],undo=action=="restoreBookmark")
        desk.marks()
    elif action=="prepare":
        from .prepare import running
        if not running(lib):
            desk.job_action()
    elif action=="report":
        return desk.report(args["note"])
    elif action=="pausePreparation":
        lib.set("pause",True)
    i,j = desk.location
    a,b = tl.bounds(i)
    span = (desk.study.current or {}).get("sourceRange")
    return dict(book=lib.book.id,title=lib.book.title,playing=out.playing,fullscreen=desk.isFullScreen(),
                passage=i,sample=desk.relative(),unit=tl.rows[i]["key"],
                performance="comparison" if desk.audition else desk.edition.lower(),
                revision=lib.meta("revision"),audioSha256=tl.ready.get(i,{}).get("sha"),
                word=j,page=tl.rows[i]["words"][j]["page"],chapter=tl.rows[i]["chapter"],
                sourceWord=desk.study.row["source"][slice(*span)] if span else None,
                rateHz=RATE,step=desk.step.currentText(),speed=out.speed_percent,muted=out.muted,
                volume=out.volume,loop=media.repeat.isChecked(),ready=i in tl.ready,
                chapterSample=media.seek.value(),chapterSamples=b-a,bookmark=mark,
                visiblePassages=list(desk.study.shown or ()),
                view=[n-a for n in desk.wave.view] if desk.wave.view else None,
                selection=[n-a for n in desk.selection] if desk.selection else None)
