"""Load the published mathematical-prose supplement into a later-language compiler."""

from pathlib import Path
import json

PACKAGE = Path(__file__).resolve().parents[1] / "data/language/mathematical-prose"


def load_into(language, package=PACKAGE):
    """Install source-linked semantic identities; preserve incompatible caller edits."""
    source = json.loads((Path(package) / "lexicon.json").read_bytes())
    entries = source["entries"]
    conflicts = [
        k for k, e in entries.items() if k in language.lexicon and language.lexicon[k]["form"] != e["form"]
    ]
    if conflicts:
        raise ValueError("Conflicting mathematical reading: " + ", ".join(conflicts))
    language.lexicon.update(entries)
    language.glosses.update({k: e["label"] for k, e in entries.items()})
    return json.loads((Path(package) / "grammar.json").read_bytes())["rules"]
