"""Published Bacon data can be read without opening the private transcription."""
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TITLE = "The Advancement of Learning"
BOOK = ROOT / "Saves" / (TITLE + " - Four-Column Progressive Edition")
WORK = BOOK / "Working"
CACHE = ROOT / ".local/bacon"
SOURCE = ROOT / "Inputs/Sources" / ("Francis Bacon - " + TITLE + ".txt")
HASH = "755a5a421bd6f270165f8ecb34895d36a83c51e5939034a77c79d097c95b0985"


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as f:
            return json.load(f)
    return json.loads(path.read_bytes())
