"""Bind distinct native names by referent, without revising older witnesses."""

from tools.bacon_source import table
from tools.translation_policy import check_name, folded
from tools.riemann_language import Register
from types import SimpleNamespace

SPECIAL = {
    "Bias": "Bias, the sage cited for an ancient precept on friendship.",
    "Pythagoras": "The philosopher and founder of the school named for him.",
    "Pythagorean": "A member of the school of Pythagoras.",
    "Pharaoh": "The Egyptian royal title.",
    "Martial": "Martial, the poet favoured by Lucius Verus.",
    "Silenus": "The jester at Julian’s banquet of the gods.",
    "Egyptian": "A person of Egypt or belonging to Egypt.",
    "Clement": "Clement VII, whose political errors serve as an example.",
    "Hercules": "The hero of the labours, also invoked through the Pillars of Hercules.",
    "London": "London, the English city in the imprint and Ortelius map comparison.",
    "York": "York, the northern city in the map comparison.",
    "Holborn": "Holborn, the London district of the bookseller in the imprint.",
    "James": "James, king addressed by Bacon.",
    "Francis": "Francis, the given name of the author.",
    "Bacon": "Bacon, author of the two books on learning.",
    "Tomes": "Tomes, the bookseller for whom the volume was printed.",
    "Gray": "Gray in the name of the London inn and its gate.",
    "Henry": "Henry in the imprint and the historical examples.",
    "Anticato": "Caesar’s reply to the praise of Cato.",
    "Ezechiel": "The prophet Ezekiel in Bacon’s account of Pharaoh.",
    "Arcturus": "The star Arcturus.",
    "Hyades": "The Hyades star cluster.",
    "Pleiades": "The Pleiades star cluster.",
    "Orion": "Orion in the catalogue of stars.",
    "Paris": "The judge in the contest of the goddesses.",
    "Delian": "Of Delos, especially in the allusion to the oracle.",
    "Indian": "Of the Indies in the geographical usage of the source.",
    "Athenian": "A citizen of Athens, or belonging to Athens.",
    "Latin": "The Latin language or those who write in it.",
    "Roman": "A citizen of Rome, or belonging to Rome.",
    "Greek": "The Greek language, a Greek person, or belonging to Greece.",
    "Hebrew": "The Hebrew language or the people named in the passage.",
    "Adrian": "The Roman emperor Hadrian.",
    "Claudius": "The emperor Claudius in the example from Tacitus.",
    "Chiron": "The centaur and teacher in the classical example.",
    "Charles": "Charles V, the emperor.",
    "Martin": "Martin in the name of the reformer Luther.",
    "Elizabeth": "Elizabeth, the English queen praised for the wisdom of her rule.",
    "Egypt": "Egypt in the ancient and historical examples.",
    "Greece": "The country of the Greeks.",
    "Venus": "Venus in the classical examples.",
    "Galen": "Galen, physician.",
    "Julius": "The given name Julius in Julius Caesar.",
    "Antonius": "Roman name shared by Antonius Primus and the emperor called Antonius Pius in the text.",
    "Adam": "The first man in the account of creation.",
    "Abel": "The son of Adam.",
    "Solomon": "The king cited for wisdom and the proverbs.",
    "Plato": "The philosopher Plato.",
    "Jacob": "The patriarch named in the passage about the well.",
    "Aaron": "Moses’ brother who speaks on his behalf.",
}


def names(lang, used):
    spellings = {}
    for line in table("native-names.txt"):
        if not line or line.startswith("#"):
            continue
        for entry in line.split():
            labels, spelling = entry.split("=")
            for name in labels.split("/"):
                assert name not in spellings, name
                spellings[name] = spelling
    out = {}
    mapper = {}
    for k, e in used.items():
        label = e["label"]
        if e["pos"] != "proper" and k != "bac_roman":
            if label.lower() == "martial":
                continue
            if label.title() not in spellings:
                continue
            label = label.title()
        original = lang.lexicon[k]
        roots = []
        if label in spellings:
            value = spellings[label]
            if "+" in value:
                roots = value.split("+")
                form = "".join(lang.lexicon[z]["form"] for z in roots)
            else:
                form = Register.slots(SimpleNamespace(lang=lang), value)
        else:
            form = original["form"]
        form = lang.maxima(form)
        roman = lang.reading(form)
        desc = SPECIAL.get(label)
        if not desc and label not in spellings and not k.startswith("bac_"):
            desc = original["meaning"]
        if not desc:
            desc = label + " in Bacon’s account."
        origin = (
            "Bacon · native name from " + " + ".join(roots)
            if roots
            else "Bacon · adapted name"
            if label in spellings
            else "Established native form"
        )
        # Separate edition keys keep all older attestations available under their own spelling.
        entry = dict(
            form=form,
            roman=roman,
            meaning=desc,
            label=label,
            pos="proper",
            origin=origin,
            derivationKeys=roots,
            witnessKey=k,
        )
        check_name(entry)
        target = "bac_onym_" + folded(label)
        if target in out:
            assert out[target]["form"] == form
        out[target] = entry
        mapper[k] = target
        lang.lexicon[target] = entry
        lang.glosses[target] = label
    extra = "bac_onym_bias"
    form = lang.maxima(Register.slots(SimpleNamespace(lang=lang), spellings["Bias"]))
    lang.lexicon[extra] = out[extra] = dict(
        form=form,
        roman=lang.reading(form),
        label="Bias",
        pos="proper",
        meaning=SPECIAL["Bias"],
        origin="Bacon · adapted name",
    )
    lang.glosses[extra] = "Bias"
    extra = "bac_onym_martial"
    form = lang.maxima(Register.slots(SimpleNamespace(lang=lang), spellings["Martial"]))
    lang.lexicon[extra] = out[extra] = dict(
        form=form,
        roman=lang.reading(form),
        label="Martial",
        pos="proper",
        meaning=SPECIAL["Martial"],
        origin="Bacon · adapted name",
    )
    lang.glosses[extra] = "Martial"
    extra = "bac_onym_hugh"
    form = lang.maxima(Register.slots(SimpleNamespace(lang=lang), spellings["Hugh"]))
    lang.lexicon[extra] = out[extra] = dict(
        form=form,
        roman=lang.reading(form),
        label="Hugh",
        pos="proper",
        meaning="Hugh of Bordeaux, hero of the romance.",
        origin="Bacon · adapted name",
    )
    lang.glosses[extra] = "Hugh"
    return mapper, out
