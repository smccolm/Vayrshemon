"""Pin the bundled Letter recordings to their exact facing-page passages."""
import json

from ..native import ROOT, digest, open_book, require
from ..score import CARDS
from ..voice import HERE
from .columns import snapshot
from .library import seed


def build():
    result = {}
    for title, studies in (("Comprehensive Vayrshemon Grammar", ("door", "commands", "echo")),
                           ("Poetic Anthology", ("expressive", "cradle"))):
        name = title+" - Four-Column Progressive Edition"
        path, = (ROOT/"Saves"/name).glob("*.vay")
        book = open_book(path)
        require(book.layout=="parallel", "Expected progressive edition")
        for study in studies:
            info,_ = seed(study)
            keys = {key:paired for key,paired,_ in CARDS.get(study,())}
            if study=="door":
                keys = {f"ch53.{j:03}":f"p241.{j}" for j in range(2,6)}
            rows = result.setdefault(info["bookSha256"], {})
            for cue in info["cues"]:
                unit = book.units[keys[cue["unit"]]]
                a,b = cue["scalarRange"]
                require(digest(unit.text)==cue["unitSha256"] and unit.text[a:b]==cue["native"],
                        "The progressive and recorded passages differ")
                rows[cue["unit"]] = snapshot(book,[unit.key])[unit.key]
        del book
    return (json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()


if __name__=="__main__":
    data = build()
    target = HERE/"Listening"/"columns.json"
    if target.exists():
        require(target.read_bytes()==data,"Changed progressive passages. Review the editions.")
    else:
        with target.open("xb") as f:
            f.write(data)
    print("Checked the recorded passages against both progressive manuscripts.")
