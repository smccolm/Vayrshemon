"""Verify the four runtime faces and the separate publication bundle."""
import argparse
import json
from pathlib import Path
from vayrshemon.bundled_fonts import verify
from vayrshemon import book_fonts


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    print(json.dumps(dict(verify(args.root),bookFonts=book_fonts.verify(args.root)),indent=2))
