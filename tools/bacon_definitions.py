"""Native definitions accompanying the source-linked supplement."""

import re, json, sys
from tools.bacon_literary import CACHE, read, WORK
from tools.bacon_working import Bacon, save
from tools import riemann_source as parser
from tools.bacon_diction import MEANINGS

BASE = {
    "grain": "very small:m weight",
    "material": "thing:g matter about",
    "quicksilver": "silver like flow:m metal",
    "weighty": "great:m weight have:m",
    "physics": "nature:g change:m bac_cause:pl of knowledge",
    "efficient": "effect:a make:m",
    "cause": "thing why happen:pr which reason",
    "deficient": "enough be:neg:m",
    "final": "purpose about",
    "formal": "thing:g form about",
    "god": "divine:m power among many",
    "intellectual": "mind:g understanding of",
    "philosophical": "philosophy_inquiry about",
    "advancement": "knowledge:a advance:inf help:ev",
    "learning": "learn:psv:m knowledge",
    "invention": "seek:psv:m thing:a find:ev",
    "experience": "trial by obtain:psv:m knowledge",
    "contemplative": "mind by see:m",
    "contemplation": "mind by see:ev",
    "tradition": "knowledge:a other:d give:ev",
    "art": "skill by work:ev",
    "remark": "mark:cv say:inf",
    "passive": "good:a receive:m",
    "incident": "other thing with come:m",
    "incompatible": "join:neg:can:m",
    "physical": "nature:g cause:pl about",
    "tilt": "mind:a turn:inf",
    "opposition": "against stand:ev",
    "circle": "turn:cv measure:ag",
    "practice": "learn:inf practice:ev",
    "decorated": "fair:m make:inf",
    "curious": "small:m thing:pl:a seek:m",
    "intricate": "subtle:m art by make:psv:m",
    "decline": "power:g fall:ev",
    "contemporary": "same:m age in live:ag",
    "argumentend": "reason by seek:psv:m purpose",
    "recipe": "medicine:g order",
    "induction": "part:pl from general:m judgment to reason:ev",
    "proficience": "knowledge in grow:ev",
}

CLASSES = {
    "city": "Athens Babylon Bordeaux Cambridge London Naples Rome Siracusa Sparta York",
    "land": "Asia Assyria Britain China Egypt England Europe France Gaul Germany Greece Indies Levant Macedon Peloponnesus Persia Portugal Scotland Spain Thessalia",
    "place": "Holborn Ida Olympus Ossa Pelion",
    "island": "Ithaca",
    "river": "Acheron Lethe Styx",
    "star": "Arcturus Hyades Orion Pleiades",
    "people": "Arabian Athenian Chaldean Delian Egyptian European French Grecian Greek Hebrew Indian Italian Macedonian Olympian Persian Roman Saracen Scythian Spartan Thessalian",
    "tongue": "Latin",
    "book": "Anticato",
    "medicine": "Diascordium",
    "bac_god": "Anubis Apollo Bacchus Berecinthia Ceres Hermes Janus Juno Jupiter Mercury Minerva Momus Neptune Pallas Pan Phoebus Saturn Venus Vulcan",
    "prophet": "Daniel Ezechiel Isaiah Moses Samuel",
    "king": "Pharaoh Ahasuerus Alexander Artaxerxes Charles Croesus Cyrus Darius David Elizabeth James Midas Philip Solomon",
    "ruler": "Adrian Adrianus Antoninus Augustus Claudius Commodus Constantine Domitian Hadrian Justinian Nero Nerva Severus Tiberius Titus Trajan Vespasian",
    "poet": "Homer Lucretius Maro Martial Menander Pindar Plautus Virgil",
    "philosopher": "Bias Aristippus Aristotle Carneades Chrysippus Democritus Diogenes Empedocles Epictetus Epicurus Heraclitus Herillus Parmenides Plato Proclus Pythagoras Seneca Socrates Theophrastus Xenophanes Zeno",
    "physician": "Galen Herodicus Hippocrates Paracelsus",
    "writer": "Aesop Appianus Ascham Bacon Cicero Erasmus Guicciardini Herodianus Livy Lucian Machiavelli Pliny Plutarch Polybius Sallust Suetonius Tacitus Thucydides Varro Xenophon",
    "scholar": "Archimedes Callisthenes Cardanus Copernicus Euclid Gilbert Ortelius Ramus",
    "thing": "Hydra Scylla",
}
CLASSES = {v: k for k, vv in CLASSES.items() for v in vv.split()}


def name_analysis(e):
    label = e["label"]
    cls = CLASSES.get(label, "person")
    if label in ("Stoic", "Epicurean", "Pythagorean"):
        return "philosopher:g school"
    code = cls + ":g name"
    if e.get("derivationKeys"):
        code += " , " + " and ".join(e["derivationKeys"])
    return code


def spelling(s):
    return s.replace(" · ", " ").strip(". ").replace(chr(96), "").replace("’", "'")


def run(folder):
    b = Bacon()
    l = b.lang
    parser.setup_parser()
    d = read(folder / "used-vocabulary.json.gz")
    for k, e in d.items():
        l.lexicon[k] = e
        l.glosses[k] = e["label"]
        if k.startswith("bac_onym_"):
            b.reg.names[e["label"].lower()] = k
    defs = {}
    aux = set()
    todo = {}
    for k, e in d.items():
        if not k.startswith("bac_"):
            continue
        if k[4:] in BASE:
            a = BASE[k[4:]]
        elif e["label"] in MEANINGS:
            a = MEANINGS[e["label"]][1]
        elif e["pos"] == "proper":
            a = name_analysis(e)
        elif e.get("derivationKeys"):
            a = " ".join(e["derivationKeys"])
            if len(e["derivationKeys"]) == 2:
                a = e["derivationKeys"][0] + ":g " + e["derivationKeys"][1]
        else:
            s = spelling(e["meaning"])
            a = ""
            try:
                for seq in parser.parse(dict(p=k, parse=s)):
                    a += " " + b.order(seq, b.translate(seq, -1, True), seq)
            except Exception as exc:
                todo[k] = [e["label"], s, str(exc)[:60]]
                continue
            a = a.strip()
        if not a:
            todo[k] = [e["label"], e["meaning"], "empty"]
            continue
        try:
            row = l.compile(a, initial=False)
        except Exception as exc:
            todo[k] = [e["label"], e["meaning"], str(exc)[:60]]
            continue
        if (
            k in row["keys"]
            or e["form"].casefold() == row["text"].casefold()
            or "gal_illegibletext" in row["keys"]
            or any(key.startswith("bac_name_") for key in row["keys"])
        ):
            todo[k] = [e["label"], e["meaning"], a]
            continue
        defs[k] = dict(analysis=a, **row)
        aux.update(row["keys"])
    save(CACHE / "definition-draft.json", defs)
    save(CACHE / "definition-todo.json", todo)
    save(
        CACHE / "definition-aux.json",
        {k: dict(l.lexicon[k], label=l.glosses.get(k, k)) for k in sorted(aux) if k not in d},
    )
    print(len(defs), len(todo), len(aux), len(aux - d.keys()))


if __name__ == "__main__":
    run(CACHE / "proofing" if "--draft" in sys.argv else WORK)
