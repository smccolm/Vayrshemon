"""Thin local CLI. Use from the project root with python -m Speech."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from .audit import anthology
from .direction import GROUPS, directions
from .native import open_book
from .score import CARDS, score
from .verify import verify


def run():
    parser = argparse.ArgumentParser(description="Vayrshemon private listening studies")
    cmds = parser.add_subparsers(dest="action", required=True)
    cmds.add_parser("catalog")
    cmds.add_parser("directions").add_argument("card", choices=GROUPS)
    audit = cmds.add_parser("audit")
    audit.add_argument("parallel", type=Path)
    audit.add_argument("letter", type=Path)
    for action in ("inspect", "score", "render", "verify"):
        cmd = cmds.add_parser(action)
        cmd.add_argument("book", type=Path)
        if action == "inspect":
            cmd.add_argument("--page", type=int)
        else:
            cmd.add_argument("card", choices=CARDS)
            if action in ("render", "verify"):
                cmd.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.action == "catalog":
        return {name: [{"letter": u, "parallel": p} for u, p, _ in rows]
                for name, rows in CARDS.items()}
    if args.action == "directions":
        return directions(args.card)
    if args.action == "audit":
        return anthology(args.parallel, args.letter)
    book = open_book(args.book)
    if args.action == "inspect":
        result = dict(sha256=book.sha256, layout=book.layout, pages=book.pages, units=len(book.units))
        if args.page is not None:
            result["readings"] = [asdict(u) for u in book.at(args.page)]
        return result
    if args.action == "score":
        return [asdict(t) for t in score(book, args.card)]
    if args.action == "verify":
        return verify(book, args.card, args.folder)
    from .render import export
    return export(book, args.card, args.folder)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(run(), ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({"error": str(exc)[:240]}), file=sys.stderr)
        raise SystemExit(1)
