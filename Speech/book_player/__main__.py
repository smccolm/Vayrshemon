"""Run from the project root with python -m Speech.book_player."""
import argparse
import json
import sys

from .library import Library
from .shelf import Shelf


def main():
    parser = argparse.ArgumentParser(description="Book Player · Audiobook Library")
    parser.add_argument("action",nargs="?",default="open",
                        choices=["open","index","prepare","status","pause","priority","verify","bookmarks",
                                 "player","schema","passage","issues","library","add"])
    parser.add_argument("--book",help="Audiobook ID from library (defaults to the last opened book)")
    parser.add_argument("--source",help="Manuscript relative to Saves for add")
    parser.add_argument("--index",type=int)
    parser.add_argument("--chapter",type=int,default=1)
    parser.add_argument("--workers",type=int,choices=range(1,5),default=3)
    parser.add_argument("--limit",type=int)
    parser.add_argument("--openings",action="store_true",help="Prepare through the first sentence of verse in each book")
    parser.add_argument("--audition",action="store_true",help="Compare short phrasing excerpts separately")
    parser.add_argument("--cuda",action="store_true",help="Render with the local full-precision GPU runtime")
    parser.add_argument("--directed",action="store_true",help="Only the seven comparison passages")
    args = parser.parse_args()
    if args.action=="schema":
        from .remote import SCHEMA
        print(json.dumps(SCHEMA))
        return
    if args.action=="add" and not args.source:
        parser.error("Specify --source relative to Saves")
    if args.action!="add" and args.source:
        parser.error("Use --source with add")
    if args.audition:
        from .audition import build, PREVIEW, DEFAULT, PLAYABLE
        if args.book or args.action in ("add","library","prepare","pause","priority"):
            parser.error("Use index --audition to build the comparison")
        lib = Library(PREVIEW,original=True)
        if args.action=="index":
            if not lib.meta("revision"):
                build(Library(original=True),lib)
            return
        if args.action=="open":
            status = lib.status()
            if not status["total"] or status["prepared"]!=status["total"]:
                parser.error("Build the comparison with index --audition first")
    else:
        shelf = Shelf()
        if args.action=="library":
            print(json.dumps(shelf.entries(),ensure_ascii=False,indent=2))
            return
        if args.action=="add":
            args.book = shelf.add(args.source).id
        lib = shelf.open(args.book)
    if args.action=="open":
        from .desktop import launch
        if not args.audition and not lib.settings():
            lib.inherit_places()
        return launch(lib,audition=args.audition)
    if args.action=="player":
        from ..engine.transport import command
        if args.book:
            parser.error("Use openBook to switch the live player")
        print(json.dumps(command(lib.folder if args.audition else lib.home,
                                 json.loads(sys.stdin.read(8192))),ensure_ascii=False))
        return
    if args.action=="issues":
        print(json.dumps(lib.issues(),ensure_ascii=False,indent=2))
        return
    if args.action=="passage":
        if args.index is None:
            args.index = DEFAULT if args.audition else 0
        if not 0<=args.index<lib.status()["total"]:
            parser.error("Choose a passage in the current library")
        row = lib.rows()[args.index]
        if args.audition and row["chapter"] not in PLAYABLE:
            parser.error("This comparison is archived")
        data = dict(row=row,plan=lib.plan(args.index),timing=lib.ready().get(args.index))
        if data["timing"]:
            data.update(wav=str(lib.path(args.index)),receipt=str(lib.path(args.index,"json")))
        print(json.dumps(data,ensure_ascii=False))
        return
    from .prepare import prepare, running
    if args.action in ("add","index","prepare"):
        if args.action!="add" or not lib.meta("revision"):
            prepare(lib,args.chapter,args.workers,args.limit,args.action!="prepare",args.openings,
                    cuda=args.cuda,directed_only=args.directed)
    elif args.action=="pause":
        lib.set("pause",True)
    elif args.action=="priority":
        if not 1<=args.chapter<=len({r["chapter"] for r in lib.rows()}):
            parser.error("Choose a chapter in this book")
        lib.set("priority",args.chapter)
    elif args.action=="verify":
        lib.verify()
    if args.action=="bookmarks":
        data = lib.bookmarks()
        if args.audition:
            data = [m for m in data if m["chapter"] in PLAYABLE]
    else:
        data = dict(lib.status(),running=running(lib))
        data.update(book=lib.book.id,title=lib.book.title)
        data["performance"] = "comparison" if args.audition else "expressive"
    print(json.dumps(data,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
