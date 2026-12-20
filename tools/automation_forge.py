"""Build the language records once for the register, Forge and native books."""
import json
import sqlite3
from copy import deepcopy

from tools.automation_register import BOOK, DATE, PARENT, PIN, REGISTER, ROOT, TITLE, save, sha
from tools.dictionary_rows import collate
from tools.editorial_language import load_current
from vayrshemon import language
from vayrshemon.archive_language import base
from vayrshemon.forge import ForgeProject, validate

BRANCH = "automation-2026-12-16"
PROJECT = ROOT / "Saves/Archive/Language Development - Automation/Automation.vayforge"
SOURCE = "automation.source"
RULE = "automation.compounds"


def additions():
    lang, pin = load_current()
    assert pin["forgeHead"] == PARENT
    reg = json.loads(REGISTER.read_bytes())
    ds = language.empty_data()
    ds["sources"].append(dict(base(SOURCE, TITLE, None, ""), kind="other",
        path=REGISTER.relative_to(ROOT).as_posix(),sha256=sha(REGISTER)))
    examples = []
    for key, e in sorted(reg["entries"].items(), key=lambda p:collate(p[1]["form"])):
        xid, lid, sid = ("automation."+tag+"."+key for tag in ("example","lex","sense"))
        row = e["example"]
        assert lang.compile(row["analysis"])["text"] == row["text"]
        words = language.tokens(row["text"])
        selected, = [w for w in words if w["surface"] in (e["form"],lang.maxima(e["form"]))]
        selected.update(entryIds=[lid], senseIds=[sid], morphemes=[selected["surface"]],
                        glosses=[e["label"]], status="attested")
        ds["corpus"].append(dict(base(xid,e["label"],SOURCE,key+".example",notes="Composed usage example"),
            orthographyId=None, text=row["text"], transliteration=row["roman"], rawGloss=row["gloss"],
            translation=row["english"], tokens=words, sourceFonts=[], offsetUnit="unicode-scalar"))
        lex = base(lid, e["label"], SOURCE, key, notes=e["usage"])
        ds["lexicon"].append(dict(lex, orthographyId=None, headword=e["form"],
            pronunciation=e["roman"], ipa="", partOfSpeech="noun", exampleIds=[xid],
            etymology=e["derivationGloss"], variants=[], audioLinks=[], senses=[dict(id=sid,
            definition=e["definition"]["text"]+"\n"+e["meaning"],status="attested",citations=lex["citations"])]))
        examples.append(xid)
    ds["grammar"].append(dict(base(RULE, TITLE, SOURCE, "rules"), topic="construction",
        statement="\n\n".join(reg["rules"]), morphologyIds=[], exampleIds=examples, alternatives=[]))
    language.validate_data(ds)
    return ds


def extend(snapshot, data):
    current = snapshot["language"]
    for group, rows in deepcopy(data).items():
        for row in rows:
            if group in ("lexicon","corpus"):
                row["orthographyId"] = "thimfora-79"
            current[group].append(row)
    snapshot["wiki"].append(dict(id="automation.usage",title=TITLE,ruleIds=[RULE],
        body=data["grammar"][0]["statement"]+"\n\n"+"\n\n".join(
            e["pronunciation"]+" · "+e["label"]+"\n"+e["notes"] for e in data["lexicon"])))
    snapshot["tests"].append(dict(id="automation.examples",title=TITLE,ruleIds=[RULE],
        paragraphs=[dict(text=r["text"],translation=r["translation"],analysis=r["rawGloss"]) for r in data["corpus"]]))
    snapshot["decisions"].append(dict(id="automation.calque",status="accepted",
        choice="Robot + alien + baby. Alien refers to origin. Use the head nevpel.",
        evidence=f"Naraphim, {DATE}. {sha(REGISTER)}"))
    validate(snapshot)
    return snapshot


def main():
    data = additions()
    pin = json.loads(PIN.read_bytes())
    source = ROOT / pin["forgeProject"]
    PROJECT.parent.mkdir(parents=True,exist_ok=True)
    # Retain every ancestor, including the parallel Shakespeare work. No writes
    # or branch switches on the archived project from which the pin was taken.
    if not PROJECT.exists():
        with sqlite3.connect(source.resolve().as_uri()+"?mode=ro",uri=True) as src:
            with sqlite3.connect(PROJECT) as target:
                src.backup(target)
    project = ForgeProject(PROJECT)
    status = project.status()
    if not any(b["name"]==BRANCH for b in status["branches"]):
        status = project.branch(BRANCH,status["generation"],version=PARENT)
    if status["branch"]!=BRANCH:
        raise ValueError("Another branch is active in the supplement")
    expected = extend(project.read(PARENT)["snapshot"], data)
    if status["head"]==PARENT:
        if status["dirty"] and project.read()["snapshot"]!=expected:
            raise ValueError("The automation branch contains unpublished edits")
        if not status["dirty"]:
            status = project.replace_draft(expected,status["generation"])
        status = project.commit(TITLE,status["generation"])
    assert not status["dirty"] and project.read(status["head"])["snapshot"]==expected
    save(BOOK/"Working/forge-reference.json",dict(branch=BRANCH, head=status["head"], parent=PARENT,
        project=PROJECT.relative_to(ROOT).as_posix(), registerSha256=sha(REGISTER)))
    print(status["head"])


if __name__=="__main__":
    main()
