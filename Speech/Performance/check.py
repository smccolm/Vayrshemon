"""Check the planning documents against the trusted library and existing audio, offline."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote

from Speech.native import ROOT, _blocks, digest, open_book, require
from Speech.verify import verify
from vayrshemon.native_storage import unpack

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parent / "Listening"


def read(path):
    return json.loads(path.read_bytes())


def check_selections(book, selections, chart):
    path, = (ROOT / "Saves").glob("*/" + book["title"] + ".vay")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == book["bookSha256"], "Changed manuscript")
    # Galileo labels its right-hand source frame differently. Only inspect
    # selected native frames and their transliteration partners in these books.
    pages = unpack(json.loads(raw))["state"]["pages"]
    for item in selections:
        page, block = map(int, item["unit"][1:].split("."))
        require(1 <= page <= len(pages) and page % 2 == 1, "Wrong page")
        left = pages[page-1]["frames"]
        require([f["name"] for f in left] == ["Vayrshemon", "Transliteration 7"], "Wrong layout")
        native = _blocks(left[0], "script-master")
        require(native == _blocks(left[1], "transliteration") and 1 <= block <= len(native),
                "Written tracks disagree")
        text = native[block-1]
        a, b = item["scalarRange"]
        require(digest(text) == item["unitSha256"] and 0 <= a < b <= len(text)
                and text[a:b] == item["native"], "Stale selection")
        if "speaker" in item:
            require(text.startswith(item["speaker"] + ": ") and a > len(item["speaker"]),
                    "Speaker mixed into the selected words")
        roman = "".join(chart.get(c, c) for c in text[a:b])
        require(roman == item["roman"], "Roman aid mismatch")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.anchors = set(), set()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if "id" in fields:
            require(fields["id"] not in self.ids, "Duplicate atlas ID")
            self.ids.add(fields["id"])
        target = fields.get("href") or fields.get("src")
        if target:
            if target.startswith("#"):
                self.anchors.add(target[1:])
            else:
                require((HERE / target).is_file(), "Missing atlas reference")


def check():
    atlas = read(HERE / "rehearsals.json")
    scenes, profiles = atlas["scenes"], atlas["profiles"]
    require({p["scene"] for p in profiles} == set(scenes) and
            len({p["id"] for p in profiles}) == len(profiles), "Missing or duplicate direction")
    chart = read(ROOT / "data/language/archaic-kjv-285/orthography.json")["romanBySlot"]
    chart.update({"é": "u\u0307", "Ï": "⟦12⟧"})
    totals = {}
    for key, book in atlas["books"].items():
        items = [a for s in scenes.values() if s["book"] == key for a in s["selections"]]
        check_selections(book, items, chart)
        totals[key] = len(items)
    def line(scene, n=0):
        return scenes[scene]["selections"][n]["native"]
    scene = read(HERE / "scene-proposal.json")["params"]
    source = scenes[scene["scene"]]
    require(scene["sourceSha256"] == atlas["books"][source["book"]]["bookSha256"]
            and {layer["profile"] for layer in scene["layers"]} <= {p["id"] for p in profiles},
            "Unknown book or direction")
    for mark in scene["landmarks"].values():
        anchor, = (s for s in source["selections"] if s["unit"] == mark["unit"])
        start, end = anchor["scalarRange"]
        a, b = mark["scalarRange"]
        require(start <= a < b <= end and anchor["unitSha256"] == mark["unitSha256"]
                and anchor["native"][a-start:b-start] == mark["expectedText"],
                "Scene target mismatch")
    require(line("iago").startswith(line("nothing") + " ") and line("door") == line("door", 3)
            and line("echo", 1) == line("echo", 2) and line("never").count("mavin") == 5,
            "Repetition study changed")
    page = (HERE / "Atlas.html").read_text(encoding="utf-8")
    links = Links()
    links.feed(page)
    require(links.anchors <= links.ids and {i for i in links.ids if i.startswith("r-")}
            == {"r-"+p["id"] for p in profiles}, "Broken register index")
    for p in profiles:
        require(all(p[k] in page for k in ("thought", "action", "takeA", "takeB", "listenFor")),
                "Atlas text mismatch")
    for path in [HERE / "PLAN.md", HERE.parent / "PLAN.md", HERE.parent / "README.md"]:
        for url in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if not url.startswith("https://"):
                require((path.parent / unquote(url.split("#")[0])).exists(), "Missing " + url)
    change = read(HERE / "edit-proposal.json")["params"]
    base, target = change["base"], change["target"]
    poems = open_book(next((ROOT / "Saves").glob("Poetic Anthology - Letter*/*.vay")))
    master = verify(poems, base["study"], AUDIO)
    text = poems.units[base["unit"]].text
    cue = read(AUDIO / (base["study"]+".json"))["cues"][4]
    a, b = target["unitScalarRange"]
    require(text == line("mother") and text[a:b] == target["expectedText"]
            and text[:b].count(text[a:b]) == target["occurrence"]
            and base["sourceSha256"] == poems.sha256 and base["unitSha256"] == digest(text)
            and base["masterSha256"] == master["audioSha256"]
            and base["cueSampleRange"] == cue["sampleRange"]
            and base["cueScalarRange"] == cue["scalarRange"], "Edit proposal mismatch")
    for key, item in read(AUDIO / "calls.json").items():
        require(hashlib.sha256((AUDIO / (key+".wav")).read_bytes()).hexdigest()
                == item["clipSha256"], "Changed audio clip")
    return {"selections": totals, "scenes": len(scenes), "registers": len(profiles),
            "families": len({p["family"] for p in profiles}), "proposalTarget": text[a:b],
            "sceneLandmarks": len(scene["landmarks"])}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
