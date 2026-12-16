"""Read local syntax against Bacon's actual spelling and argument."""

from collections import defaultdict
import json, re
from tools.bacon_source import table, CACHE, WORK


def record(name):
    archived = WORK / "Editorial review" / name
    return archived if archived.exists() else CACHE / name


from tools.bacon_literary import read

LEX = {
    "material": (
        "matter form",
        "material",
        "adjective",
        "Concerning the substance of a thing or the matter from which it is made.",
    ),
    "quicksilver": ("flow silver", "quicksilver", "noun", "The flowing metal mercury."),
    "grain": ("small weight", "grain", "noun", "A very small quantity of a preparation, measured by weight."),
    "weighty": (
        "matter weight",
        "weighty",
        "adjective",
        "Significant to the decision or result, as distinct from being made of matter.",
    ),
    "physics": (
        "nature cause knowledge",
        "physics",
        "noun",
        "Inquiry into variable natural causes, distinguished by Bacon from the medical sense of physic.",
    ),
    "efficient": (
        "effect make",
        "efficient",
        "adjective",
        "Producing the effect, in the division of causes.",
    ),
    "style": ("word manner", "style", "noun", "A characteristic manner of speech or composition."),
    "regimen": (
        "life order",
        "regimen",
        "noun",
        "A prescribed ordering of daily life for the care of body or mind.",
    ),
    "pole": (
        "heaven point",
        "pole",
        "noun",
        "One of the opposite points about which the heavens appear to turn.",
    ),
    "passive": (
        "receive good",
        "passive",
        "adjective",
        "Of good as received by a subject, whether it preserves or perfects the recipient.",
    ),
    "remark": (
        "mark say",
        "observe",
        "verb",
        "To call attention to a feature or distinction in an argument.",
    ),
    "experience": (
        "trial knowledge",
        "experience",
        "noun",
        "Knowledge acquired in dealing with things, or an encounter that yields such knowledge.",
    ),
    "practice": (
        "learn practice",
        "exercise",
        "noun",
        "A deliberate exercise used to train or test a faculty.",
    ),
    "curious": ("seek small", "minute", "adjective", "Scrupulous about particulars, sometimes to excess."),
    "intricate": (
        "art subtle",
        "intricate",
        "adjective",
        "Finely and intricately made, as in the comparison of the body to a harp.",
    ),
    "recipe": (
        "medicine order",
        "prescription",
        "noun",
        "A prescribed preparation or formula, also used by analogy of the treatment of character.",
    ),
    "circle": (
        "measure turn",
        "compasses",
        "noun",
        "The instrument that inscribes a circle about a fixed point.",
    ),
    "range": (
        "reach measure",
        "compass",
        "noun",
        "The extent that can be reached in place, time, thought or action.",
    ),
    "mentalart": ("mind work", "intellectual exercise", "noun", "Application of an intellectual faculty."),
    "argumentend": (
        "reason purpose",
        "aim",
        "noun",
        "The aim governing a deliberate course of action or reasoning.",
    ),
}
ENDS = set(
    """0035.006 0043.003 0055.009 0057.008 0089.004 0089.008 0117.003 0131.002 0131.006 0141.008 0282.005 0288.010 0392.024 0394.004 0401.025 0407.019 0407.033 0460.003 0510.011 0510.014 0520.002 0704.002 0706.003 0710.015 0722.001 0759.003 0771.002 0771.003 0771.008 0771.009 0864.009 0866.003 0882.001 0882.005 0887.002 0887.003 0887.006 0921.013 0923.002 0927.013 0943.007 0988.002""".split()
)


def definitions(lang):
    for name, (terms, label, pos, meaning) in LEX.items():
        keys = terms.split()
        form = "".join(lang.lexicon[k]["form"] for k in keys)
        k = "bac_" + name
        lang.lexicon[k] = dict(
            form=form,
            roman=lang.reading(form),
            label=label,
            meaning=meaning,
            pos=pos,
            derivationKeys=keys,
            origin="Bacon · contextual compound",
        )
        lang.glosses[k] = label
    lang.glosses["unta_times_b_over_b"] = "once"
    for line in record("sense-context.jsonl").read_text("utf8").splitlines():
        key, _, meaning = json.loads(line)
        if key in lang.lexicon and meaning.strip() and not re.search(r"[\[\]¶<>]", meaning):
            e = lang.lexicon[key]
            if e["label"].casefold() != meaning.strip(". ").casefold():
                e["meaning"] = meaning.strip(". ")
    for k, e in lang.lexicon.items():
        label = e.get("label")
        if k.startswith("bac_sense_") and label in MEANINGS:
            e["meaning"] = MEANINGS[label][0]


class Diction:
    def __init__(self, lang):
        self.trace = read(record("token-alignment.json.gz"))
        self.cmp = {(w, int(i)) for line in table("comparatives.txt") if line for w, i in [line.split()]}
        self.lex = lang.lexicon
        self.verbs = {}
        for k, e in self.lex.items():
            if e["pos"].startswith(("v", "verb")) or "/verb" in e["pos"]:
                lab = lang.glosses.get(k, "").lower()
                if lab and (lab not in self.verbs or k == lab):
                    self.verbs[lab] = k

    def recast(self, q, a, why):
        if q not in self.trace:
            return a
        ts = self.trace[q]
        tokens = [t["token"] for t in ts]
        assert " ".join(tokens) == a
        for i, t in enumerate(ts):
            tok = tokens[i]
            k, sep, fx = tok.partition(":")
            s = sep + fx
            w = t["word"]
            raw = t["raw"].lower()
            new = tok
            if (q, i) in self.cmp:
                assert k == "then"
                new = "than"
            elif k == "bac_sense_martial_aabfbigje" and q == "0169.002":
                new = "bac_onym_martial"
            elif k == "neither" and raw == "neather":
                new = "low:m"
            elif k == "note" and re.search(":(pr|imp|pa|cv|inf|fu)$", tok):
                new = "bac_remark" + s
            elif k == "save" and q in {"0029.010", "0043.012", "0470.017", "0474.006", "0921.011"}:
                new = "except"
            elif k == "food_receipt":
                new = ("receive:ev" if q in {"0253.006", "0342.003", "0460.004"} else "bac_recipe") + s
            elif k == "compass_directions":
                new = (
                    "achieve"
                    if q in {"0284.008", "0718.006"}
                    else "bac_circle"
                    if q in {"0510.020", "0998.009"}
                    else "bac_range"
                ) + s
            elif w == "curious" and k == "seek":
                new = (
                    "bac_intricate"
                    if q == "0430.003"
                    else "bac_curiosity"
                    if q in {"0067.002", "0165.001", "0292.001", "0312.001", "0984.002"}
                    else "bac_curious"
                ) + s
            elif k == "suffer" and w == "passive":
                new = "bac_passive" + s
            elif k == "suffer" and q in {"0205.006", "0976.005"}:
                new = "permit" + s
            elif k == "suffer" and q.startswith("0974."):
                new = "receive" + s
            elif (
                k == "exercise"
                and q[:4] in {"0147", "0276", "0677", "0702", "0755", "0757", "0765", "0769"}
                and fx in ("", "pl", "a", "pl:a")
            ):
                new = "bac_practice" + s
            elif k == "experience" and fx in ("", "pl", "a", "pl:a"):
                new = "bac_experience" + s
            elif k == "end" and q in ENDS:
                new = (
                    "bac_argumentend"
                    if q
                    in {
                        "0089.004",
                        "0089.008",
                        "0407.019",
                        "0882.001",
                        "0882.005",
                        "0887.002",
                        "0887.003",
                        "0887.006",
                    }
                    else "purpose"
                ) + (":pl" if q == "0710.015" else s)
            elif k == "end" and q == "0604.004":
                new = "bac_sense_remnant_nbdibbbie" + s
            elif w == "end" and q == "0544.006":
                new = "end:inf"
            elif k == "end" and q in {"0075.016", "0802.002"}:
                new = "end:pr"
            elif (
                k.startswith("bac_sense_")
                and k.split("_")[-1][0] in "an"
                and re.search(r":(?:cv|psv|pr|inf|pa)(?:$|:)", s)
                and w.endswith(("ing", "ed"))
            ):
                base = w[:-3] if w.endswith("ing") else w[:-2]
                for stem in [
                    base,
                    base + "e",
                    base[:-1] if base[-2:-1] == base[-1:] else "",
                    base[:-1] + "y" if base.endswith("i") else "",
                ]:
                    if len(stem) > 2 and stem in self.verbs:
                        new = self.verbs[stem] + s
                        break
            if k == "saint" and raw in ("wanteth", "rests", "consisteth"):
                new = {"wanteth": "lack:pr", "rests": "rest:pr", "consisteth": "bac_consist:pr"}[raw]
            if k == "saint" and t["raw"].lower() == "sainte":
                new = "saint"
            if k == "kind" and w == "kindled":
                new = "kjv_kindle_fire" + s
            if k == "kind" and q == "0338.001":
                new = "order:psv:pr"
            if k == "kind" and q == "0897.001":
                new = "agree:pr"
            if k == "musical_strain" and q == "0171.008":
                new = "stretch:psv:pr"
            if k == "musical_strain" and q == "0759.001":
                new = "effort:a"
            if k == "damat_material":
                new = "bac_material" + s
            if k == "damat_material" and q == "0729.006":
                new = "bac_weighty:adv"
            if k == "damat_material" and q == "0276.010":
                new = "matter"
            if k == "bac_sense_ministry_naibbdhjh" and q == "0749.016":
                new = "service"
            if k == "bac_abstract" and q in {"0392.007", "0405.007", "0594.002"}:
                new = "separate" + s
            if k == "damat_material" and q in (
                "0403.011",
                "0415.015",
                "0472.006",
                "0602.004",
                "0866.008",
                "0923.002",
                "0927.001",
                "0986.007",
            ):
                new = "bac_weighty:m"
            if k == "bac_sense_efficient_aaaidjgbj" and q[:4] in {"0390", "0392", "0399"}:
                new = "bac_efficient" + s
            if k == "medicine" and "0375" <= q <= "0407.002":
                new = "bac_physics" + s
            if (
                k == "topic_matter"
                and q in {"0390.002", "0392.007", "0392.019", "0399.011", "0399.012", "0403.007"}
                and not t["quote"]
            ):
                new = "matter" + s
            if k == "honour" and w.startswith("respect"):
                if q == "0700.003" and w == "respects":
                    new = "regard:pl"
                elif q in {
                    "0399.006",
                    "0405.008",
                    "0425.003",
                    "0548.008",
                    "0710.018",
                    "0784.003",
                    "1008.006",
                }:
                    new = "regard" + s
                else:
                    new = "concern" + (s or (":cv" if w.endswith("ing") else ":pr"))
            if k == "stile_fence_step":
                new = ("title" if q in {"0169.008", "0318.002"} else "bac_style") + s
            if k == "regiment":
                new = ("political_rule" if q in {"0171.007", "0326.002"} else "bac_regimen") + s
            if k == "soldier_rally_pole":
                new = "bac_pole" + s
            if k == "farcy_horse_fashions":
                new = ("form" if q == "0516.003" else "manner") + s
            if k == "currant_dried_grape":
                new = "common:m"
            if k == "consonant_school_sound":
                new = "agree:m"
            if k == "habit" and q == "0187.003":
                new = "garment:a"
            if k == "bowls_turning_bias":
                new = "bac_onym_bias" if q == "0937.001" else "habit"
            if k == "bac_sense_suspension_nbefjbajb" and q == "0139.002":
                new = "hang:ev"
            if k in DIRECT:
                new = DIRECT[k] + ("" if k == "gal_phy_serene" else s)
                if k == "gal_phy_angular_declination" and q == "1018.002":
                    new = "turn:ev:pl"
                if k == "gal_phy_tilt" and not s:
                    new += ":pr"
                if k == "gal_phy_incident_light" and s == ":adv":
                    new = "also"
            if k == "milton_astrological_aspect" and q == "0850.010":
                new = "face" + s
            new = new.replace(":adv:pl", ":adv").replace(":adv:pr", ":adv")
            if new != tok:
                tokens[i] = new
                why.append(
                    f"{t['raw']} → {self.lex.get(new.partition(':')[0], {}).get('label', new.partition(':')[0])} ({tok} → {new})"
                )
        # Bind only local, uncoordinated nominal dependents with a verified governor.
        for i, t in enumerate(ts):
            if i < 2 or tokens[i] != "of" or t["rel"] != "case":
                continue
            head, dep = ts[i - 2 : i]
            if not (
                head["pos"] == "NOUN"
                and dep["pos"] in ("PROPN", "NOUN")
                and dep["rel"] == "nmod"
                and dep["governor"] == head["index"]
                and t["governor"] == dep["index"]
                and t["section"] == dep["section"] == head["section"]
            ):
                continue
            if head["word"] in (
                "sort",
                "sorts",
                "number",
                "part",
                "parts",
                "kind",
                "kinds",
                "many",
                "more",
                "lack",
                "want",
                "matter",
                "example",
                "form",
                "use",
                "way",
                "means",
                "degree",
                "degrees",
                "end",
                "piece",
                "cause",
                "causes",
            ):
                continue
            if i + 1 < len(ts) and ts[i + 1]["word"] in ("or", "and", "of", "nor", "&"):
                continue
            if i > 2 and (
                ts[i - 3]["pos"] in ("ADJ", "DET", "NUM", "PROPN", "NOUN")
                or tokens[i - 3].endswith((":m", ":g"))
            ):
                continue
            if not re.fullmatch(r"[\w_]+(?::pl)?", tokens[i - 1]) or not re.fullmatch(
                r"[\w_]+(?::pl)?(?::[ad])?", tokens[i - 2]
            ):
                continue
            if tokens[i - 1].startswith("unta_") or tokens[i - 2].startswith("unta_"):
                continue
            why.append(f"Bound genitive for {head['raw']} of {dep['raw']}.")
            tokens[i - 2 : i + 1] = [tokens[i - 1] + ":g", tokens[i - 2], ""]
        return " ".join(t for t in tokens if t)


LEX.update(
    {
        "incident": (
            "come with",
            "attendant",
            "adjective",
            "Naturally accompanying something or arising in connection with it.",
        ),
        "opposition": (
            "against stand",
            "opposition",
            "noun",
            "Resistance to a power, or conflict between statements or schools.",
        ),
        "contemporary": (
            "same age person",
            "contemporary",
            "noun",
            "One belonging to the same period as another.",
        ),
        "incompatible": (
            "join without",
            "incompatible",
            "adjective",
            "Unable to hold together or be reconciled.",
        ),
        "physical": (
            "nature cause",
            "physical",
            "adjective",
            "Of natural causes and their operation, in Bacon’s division of philosophy.",
        ),
        "decorated": ("fair make", "adorn", "verb", "To embellish words for the impression they make."),
        "decline": ("power fall", "decline", "noun", "A falling away from an earlier strength."),
        "tilt": (
            "mind turn",
            "incline",
            "verb",
            "To direct the mind, or be disposed, towards a belief or course.",
        ),
    }
)
DIRECT = {
    "gal_phy_tilt": "bac_tilt",
    "gal_phy_incident_light": "bac_incident",
    "gal_phy_acute_angle": "sharp:m",
    "gal_phy_angular_declination": "bac_decline",
    "milton_opposition_aspect": "bac_opposition",
    "gal_phy_pace_length": "step",
    "milton_jar_sound": "vessel",
    "gal_phy_instrumental_observation": "instrument",
    "gal_phy_present_age": "bac_contemporary",
    "gal_phy_incompatible_motions": "bac_incompatible",
    "milton_result_solution": "answer",
    "gal_phy_cadent": "fall:ev",
    "gal_phy_corporeal": "bac_physical",
    "gal_phy_serene": "quiet:m",
    "milton_dress_garden": "bac_decorated",
    "gal_phy_demonstrative_method": "proof:m",
    "gal_phy_point_in_dispute": "fight:ev",
    "gal_phy_secondary_order": "follow",
}
MEANINGS = {
    "peremptory": ("Admitting no delay or refusal.", "wait:neg:can:m"),
    "advancer": ("A person who promotes the progress of a study.", "bac_learning:a advance:ag"),
    "untruth": ("Something that is false.", "false:m thing"),
    "bladder": ("Air-filled skin used to support a swimmer.", "air with fill:psv:m skin"),
    "blasphemy": ("Contemptuous speech against what is held sacred.", "holy:m thing against evil:m speech"),
    "card": ("A chart or guide to one’s course.", "way:a show:pr which sign"),
    "commutative": ("Concerning the fairness of an exchange.", "give:ev and receive:ev of"),
    "contribution": ("What one supplies towards a common work.", "common:m work for give:psv:m part"),
    "crosse": ("Crossing another path.", "other way with meet:m"),
    "divider": ("One who splits something, here even a tiny seed.", "divide:ag"),
    "facilitate": ("To ease or relieve.", "easy:m make:inf"),
    "faggot": ("A bundle of sticks bound together.", "bind:psv:m wood"),
    "fantasy": ("An invention of the imagination.", "imagination:g work"),
    "obliteration": ("The removal of a trace.", "mark:g destroy:ev"),
    "opening": ("An aperture or orifice.", "body in open:m place"),
    "participant": ("One who has a share.", "part:a receive:ag"),
    "reconciliation": ("The restoration of peace between estranged people.", "peace again make:ev"),
    "reducing": ("Bringing back into a desired condition.", "good:m state into again bring:ev"),
    "respectively": ("Each in the order stated.", "each own:m order in"),
    "secure": ("To keep from danger.", "danger from keep:inf"),
    "stripped": ("Surpassed by a rival, in the phrase “out-stripped”.", "other by pass:psv:m"),
    "supporter": ("One who actively favours a person or a cause.", "help:a give:ag"),
    "transitory": ("Lasting only a short time.", "short:m time only remain:m"),
    "troubler": ("One who disturbs the peace.", "peace:a disturb:ag"),
    "untaxed": ("Free of censure or ridicule.", "blame without"),
    "unwind": ("To draw out what is wound together.", "bind:psv:m thing:a free:inf"),
    "upward": ("Towards a higher place.", "high:m place towards"),
    "compendious": ("Brief and comprehensive.", "much:a short:m word:pl in hold:m"),
    "suspension": ("A temporary withholding or interruption.", "time for hold:ev"),
}
