"""Line-by-line comparison with the source and first reading, after native save/reopen."""

from tools.chaucer_source import *
from tools.chaucer_revision import PREFIX_READINGS
from tools.chaucer_working import MANUAL
from tools.translation_policy import display
import base64
from itertools import groupby
from html import escape

OUT = WORK / "Editorial review"
DRAFT = CACHE / "before"
NOTES = {
    78: (
        "sweet|rain shower",
        "Sote qualifies the April showers. The following verb carries the image into the next line.",
    ),
    85: ("1/2|Aries", "The sun has run half its course in Aries."),
    88: ("they(pl.)(gen.)|nature", "Hir refers to the birds in the preceding lines."),
    95: (
        "ill|help",
        "Seke describes the pilgrims when they were ill. In the preceding line it is the verb meaning to seek.",
    ),
    101: ("29", "The nine and twenty travellers are counted together."),
    140: ("3 times|tournament", "Listes means the field of combat."),
    147: ("never|discourtesy", "The negative continues through the following verse."),
    148: ("any|person", "The preceding never governs this line too."),
    203: (
        "unknown|French",
        "The Prioress has learned a different variety of French. Parisian French is unfamiliar to her.",
    ),
    233: ("surely|short|not", "The narrator says that the Prioress was certainly no small woman."),
    773: ("bag", "The Pardoner carries a pillowcase in his bag."),
    1683: ("escape", "The speaker has escaped from prison."),
    1968: ("often", "Ofte sythe denotes frequency."),
    3219: ("bag|unbuckle", "The Host uses the image of an unbuckled bag."),
    3386: ("cunning", "The first occurrence of queynte describes the ingenuity of scholars."),
    3387: ("cunt|seize", "The repeated word has a coarse bodily meaning in this verse."),
    3592: ("4|side", "Halves refers to the sides of the house."),
    4580: ("45", "The inverted sum of five and forty gives forty-five degrees."),
    5400: ("100000 times", "The phrase counts repetitions of the act of thanks."),
    5764: ("scarcely|stand", "Unnethe signals difficulty standing."),
    6351: (
        "score(imp.)",
        "Scoring a debt is an imperative. The double sense of taille depends on the sound of the source.",
    ),
    7015: (
        "Melibee|Prudence|Sophie",
        "The first sentence identifies the father, mother and daughter across a source line break.",
    ),
    9872: ("32|March", "Thirty days and two are combined."),
    9881: ("41", "The value in degrees combines forty and one."),
    11202: ("god|name", "A goddes half is an invocation."),
    11786: ("ear|strike", "List names the ear in this account of a blow."),
    12048: ("maiden|see", "The knight sees the maiden walking ahead of him."),
    12049: ("will|against", "The act is against her will."),
    12050: (
        "she(sg.)(gen.)|force|take",
        "The verse specifies physical force and identifies the knight as the actor.",
    ),
    13158: ("unite", "Oned is a verb about unity."),
    15925: ("1000000", "The ten hundreds of thousands make one million."),
    20082: ("unite(pst.)", "Oneden describes the joining of hearts to worldly treasure."),
    21853: ("4 (ordinal)", "The enumeration introduces a single fourth kind."),
    22003: ("male|female", "The sentence distinguishes the sexes. Elsewhere male is a bag."),
    22004: ("ordained|unordained", "The passage contrasts religious states."),
    22444: ("unsown", "Gamelyn is thinking about the fields his brother has left unsown."),
    22491: ("aside", "The onlookers draw to the sides."),
    22511: ("reconcile|soon", "Saughte describes what the two brothers will do."),
    22577: ("heed|take(pst.)", "They took notice of him. Nam is the past of the verb to take."),
    23094: ("way|take(pst.)", "The knight took the road. Nam has the same past-tense sense as in the wrestling scene."),
    22595: ("never|prosper", "Thee is the verb meaning to thrive here."),
    22611: ("never|prosper", "The threat echoes the earlier challenge."),
    22638: (
        "James|Galicia",
        "Galys identifies the region associated with the pilgrimage to Saint James. The later oath uses Gales.",
    ),
    22690: ("turret|lock", "The brother is shut away in a small turret while the company feasts."),
    22692: ("8 (ordinal)", "Eighte marks the day in sequence."),
    22770: ("release(imp.)", "Gamelyn asks Adam to release him from his bonds."),
    22864: ("sapling|sprinkle", "The oak sapling and holy water keep the mock ritual in the fight."),
    22971: ("nest|egg", "The sheriff finds an empty nest. Ay here is the noun for an egg."),
    22989: ("140", "Seven score counts one hundred and forty young men."),
    22997: ("long(pst.)|meal", "The speaker hungers for a good meal."),
    23071: ("indict|outlaw", "The wolf’s head is the public proclamation of outlawry."),
    23125: ("James|Galicia", "The oath repeats the earlier invocation of Saint James in Galicia."),
    23167: ("how|go(prs.)", "Gamelyn sends Adam ahead to see how the trial is going."),
    23255: ("office|place", "The king appoints the young men to office."),
    23263: ("joy|bring|forever", "The final verse of the appendix is a prayer."),
}
for n in [3961, 4301, 4389, 4440, 4559, 16063, 19648]:
    NOTES[n] = ("fuck", "The blunt sexual verb is retained in the construction gloss.")
for n in (11484, 11596):
    NOTES[n] = ("cunt", "The speaker uses an explicit anatomical word.")
NEG = re.compile(
    r"\b(no|not|never|neither|nor|none|nobody|nothing|nowhere|neg|naught|unless|without|nevermore)\b"
)


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    report = read(WORK / "proof.json")
    oldreport = read(DRAFT / "proof.json")
    proofpage = read(WORK / "line-pages.json.gz")
    src = SOURCE.read_text(encoding="utf8")
    units = read(WORK / "ledger.json.gz")["units"]
    book = {v["id"]: v for v in units}
    old = {v["sourceLine"]: v for v in read(DRAFT / "ledger.json.gz")["units"]}
    notes = dict(read(WORK / "token-review.json.gz"))
    revision = read(WORK / "reading-review.json") if (WORK / "reading-review.json").exists() else {}
    decisions = {int(k): r for k, r in revision.get("flags", {}).items()}
    reviewed = revision.get("passageChanges", {})
    for key, entry in reviewed.items():
        assert entry["after"] == book[key]
    vocab = read(WORK / "used-vocabulary.json.gz")
    added = read(WORK / "dictionary-additions.json")["entries"]
    nums = read(WORK / "number-register.json")
    tagged = pickle.load(open(CACHE / "parsed.pkl", "rb"))
    pages = {k: s["leftPage"] for s in read(WORK / "page-index.json")["spreads"] for k in s["unitIds"]}
    native = BOOK / (BOOK.name + ".vay")
    assert report["sha256"] == hashlib.sha256(native.read_bytes()).hexdigest()
    assert report["sourceSha256"] == HASH == oldreport["sourceSha256"]
    assert len(book) == report["checkedSavedUnits"] and report["allFourColumnsCompared"]
    assert (
        list(tagged)
        == list(old)
        == list(notes)
        == [i for i, ids, pg in proofpage]
        == [i for i, s in enumerate(LINES) if s.strip()]
    )
    assert all(k in vocab for k in added)
    assert read(WORK / "name-register.json")["london"]["entry"]["roman"] == "Nilomvaril"
    lines = []
    totals = Counter()
    flags = Counter()
    counts = Counter()
    records = {}
    words = 0
    regrouped = set()
    for v in units:
        a, b = v["offsets"]
        assert display(src[a:b].replace("\n", " ")) == v["source"]
        assert v["text"] and v["gloss"] and v["transliteration"]
        if v["kind"] == "verse":
            assert v["sourceLine"] == v["lastLine"]
        records[v["id"]] = [
            v["text"],
            v["transliteration"],
            v["gloss"],
            v["source"],
            pages[v["id"]],
            v["reference"],
        ]
    with gzip.open(OUT / "line-comparisons.jsonl.gz", "wt", encoding="utf8") as out:
        for i, ids, pg in proofpage:
            line = LINES[i]
            prev = old[i]
            ts = notes[i]
            vs = [book[k] for k in ids]
            assert pg == [pages[k] for k in ids]
            assert prev["source"] == display(line)
            a, b = OFF[i - 1], OFF[i - 1] + len(line)
            assert "".join(
                "".join(src[max(a, v["offsets"][0]) : min(b, v["offsets"][1])].split()) for v in vs
            ) == "".join(line.split()), i
            assert all(v["sourceLine"] <= i <= v["lastLine"] for v in vs)
            matches = WORD.findall(line)
            seq = tagged[i]
            assert len(seq) == len(ts)
            assert [k for k, _ in groupby(t["j"] for t in seq)] == list(range(len(matches)))
            words += len(matches)
            features = set()
            tokens = []
            stat = Counter()
            wordsout = Counter()
            for v in vs:
                wordsout.update(w.rstrip(".,?!;:").removesuffix(":excl") for w in v["analysis"].split())
            for t, (w, lemma, pos, bnd, how, sense, key, ref) in zip(seq, ts, strict=True):
                assert matches[t["j"]] == w == t["w"] and how == t["how"] and t["r"] == ref
                counts[how] += 1
                if how != "aligned" and kind(i) in ("verse", "prose"):
                    features.add("inferred")
                if how == "other" and kind(i) in ("verse", "prose") and key != None:
                    features.add("rare")
                if key is None:
                    offset = a + list(WORD.finditer(line))[t["j"]].start()
                    assert any(
                        (v["sourceLine"] in MANUAL or v["id"] in reviewed)
                        and v["offsets"][0] <= offset < v["offsets"][1] for v in vs
                    ), (i, w, ids)
                    stat["phraseReadings"] += 1
                elif key:
                    for k in key.split():
                        assert wordsout[k] > 0, (i, w, k)
                        wordsout[k] -= 1
                    stat["realizedTokens"] += 1
                    if "neg" in bnd:
                        assert ":neg" in key, (i, key)
                    if bnd == "v%imp":
                        assert ":imp" in key, (i, key)
                    if "pt_" in bnd:
                        assert re.search(":(pa|pp|pprog|cond|pv|imp|psv|pr|inf|perf)", key), (i, key)
                    if key.startswith("unta_"):
                        assert not pos.startswith("v") and key in nums, (i, key)
                else:
                    if sense:
                        assert sense in (
                            "be",
                            "shall",
                            "have",
                            "will",
                            "may",
                            "can",
                            "must",
                            "ought",
                            "do",
                            "should",
                            "thousand",
                            "and",
                            "twenty",
                            "time",
                            "fold",
                            "scythe",
                            "hundred",
                            "score",
                        ), (i, w, sense)
                        stat["combinedTokens"] += 1
                    else:
                        assert lemma in (
                            "the",
                            "a",
                            "to",
                            "that",
                            "for",
                            "by",
                            "ne",
                            "as",
                            "if",
                            "possessive",
                            "thilk",
                            "his",
                            "º",
                            "be",
                            "it",
                            "parish",
                            "have",
                        ), (i, w, lemma)
                        stat["particlesAndContractions"] += 1
                if fold(w) in PREFIX_READINGS and key is not None:
                    assert sense == PREFIX_READINGS[fold(w)] or sense == "unawares"
                    stat["prefixChecks"] += 1
                    features.add("prefix")
                if i in (22577, 23094) and fold(w) == "nam":
                    assert key is None and "take:pa" in vs[0]["analysis"]
                    stat["pastTakeHomographs"] += 1
                elif "neg" in bnd:
                    stat["negativeVerbChecks"] += 1
                if bnd == "v%imp":
                    stat["imperativeTags"] += 1
                if "pt_" in bnd:
                    stat["pastTenseTags"] += 1
                tokens.append([t["j"], w, lemma, pos, bnd, how, sense, key, ref])
            assert sum(
                stat[k]
                for k in ["realizedTokens", "phraseReadings", "combinedTokens", "particlesAndContractions"]
            ) == len(ts)
            gloss = " / ".join(v["gloss"] for v in vs)
            if any(
                ("neg" in t[3] and not (i in (22577, 23094) and fold(t[0]) == "nam"))
                or fold(t[0])
                in (
                    "ne",
                    "nat",
                    "not",
                    "noght",
                    "never",
                    "nevere",
                    "nought",
                    "no",
                    "non",
                    "noon",
                    "nevermore",
                )
                and t[1] != "noon"
                for t in ts
            ):
                # Read "no maner" with the preceding never, and "were he never
                # so bold" concessively, under the preceding "none".
                carry = {148: (147, "never"), 22441: (22440, "none")}
                assert (
                    NEG.search(gloss.lower())
                    or i in carry
                    and carry[i][1] in book["CT%05d" % carry[i][0]]["gloss"]
                ), (i, gloss)
                features.add("negative")
            if i in NOTES:
                req, annotation = NOTES[i]
                for expected in req.split("|"):
                    assert expected in gloss, (i, expected, gloss)
                features.add("note")
            else:
                annotation = ""
            if i in decisions:
                rec = decisions[i]
                assert rec["source"] == line and ids == rec["passages"]
                assert all(t[6] is None for t in ts) and "rare" not in features
                features.add("checked")
                features.add("corrected" if rec["changed"] else "confirmed")
                annotation = rec["decision"]
            elif any(k in revision.get("context", {}) for k in ids):
                features.add("context")
                annotation = " ".join(revision["context"][k] for k in ids if k in revision["context"])
            if "rare" in features:
                fallback = []
                for w, _, _, _, how, sense, key, _ in ts:
                    if how != "other" or key is None:
                        continue
                    label = "combined with the preceding word"
                    if key:
                        stem = key.split()[-1].split(":")[0]
                        label = vocab.get(stem, {}).get("label", sense)
                    fallback.append(f"“{w}” → {label}")
                annotation = (annotation + "  Check " + ", ".join(fallback) + ".").strip()
            if i == 21853:
                assert gloss.count("4 (ordinal)") == 1
            keys = set(k for v in vs for k in v["keys"])
            assert keys <= vocab.keys()
            if any(k in nums for k in keys):
                features.add("number")
            if any(vocab[k]["pos"] == "proper" for k in keys):
                features.add("name")
            if any(k in added and vocab[k]["pos"] != "proper" for k in keys):
                features.add("new")
            if any(v["sourceLine"] in MANUAL or v["id"] in reviewed for v in vs):
                features.add("phrase")
            grouped = len(vs) > 1 or vs[0]["source"] != prev["source"]
            if grouped:
                assert kind(i) == "prose"
                features.add("regrouped")
                regrouped.add(i)
            elif vs[0]["text"] != prev["text"]:
                features.add("changed")
            if i >= 22362:
                features.add("appendix")
            changes = sorted(features)
            flags.update(changes)
            totals.update(stat)
            earlier = [prev["transliteration"], prev["gloss"]] if grouped or "changed" in features else []
            lines.append([i, line, ids, vs[0]["chapter"], kind(i), changes, earlier, annotation])
            item = dict(
                line=i,
                original=line,
                wordCount=len(matches),
                chapter=vs[0]["chapter"],
                kind=kind(i),
                units=ids,
                leftPages=pg,
                firstPass=earlier,
                features=changes,
                comment=annotation,
                tokens=tokens,
                tests=stat,
            )
            out.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
    assert (
        words == report["sourceWords"]
        and len(lines) == report["nonblankLines"]
        and flags["note"] == len(NOTES)
    )
    if decisions:
        assert flags["checked"] == len(decisions) == 108 and not flags["rare"]
    print("Source words", words, "lines", len(lines), flags, totals, flush=True)
    summary = dict(
        date="2026-12-17",
        source=str(SOURCE.relative_to(ROOT)),
        sourceSha256=HASH,
        nativeSha256=report["sha256"],
        pages=report["pages"],
        units=len(units),
        lines=len(lines),
        words=words,
        sourceKinds=report["categories"],
        initialNativeSha256=oldreport["sha256"],
        initialPages=oldreport["pages"],
        readings=counts,
        checks=totals,
        filters=flags,
        previousReadings={k:[r['before']['transliteration'],r['before']['gloss']] for k,r in reviewed.items()},
        workingEntries=len(added),
        nameRegister=len(read(WORK / "name-register.json")),
        quantities=report["quantityUses"],
        tokenColumns=[
            "wordIndexWithinLine",
            "spelling",
            "lemma",
            "partOfSpeechTag",
            "inflectionTag",
            "evidence",
            "selectedSense",
            "realization",
            "referenceId",
        ],
        scope="Every nonblank TXT line was compared by program after native reopen. The first pass had one passage per TXT line. Changes in prose grouping are counted separately. Several tags may describe one contracted word. A null realization denotes a whole-phrase reading. An empty realization denotes grammatical absorption or a combined expression. The checks cannot certify every meaning, antecedent or literary choice. Gamelyn falls outside the aligned text. New book vocabulary is provisional.",
        evidence=[
            "https://wordhoard.northwestern.edu/userman/corpora.html",
            "https://wordhoard.northwestern.edu/userman/dev-files.html",
            "https://www.gutenberg.org/ebooks/43097",
        ],
    )
    save(OUT / "review-summary.json", summary)
    html = Path(__file__).with_suffix(".html").read_text("utf8")
    font = base64.b64encode((ROOT / "data/runtime-fonts/Thimfora_79.ttf").read_bytes()).decode("ascii")
    html = (
        html.replace("@@FONT@@", font)
        .replace("@@BOOK@@", escape(native.name))
        .replace(
            "@@DATA@@",
            json.dumps([summary, lines, records], ensure_ascii=False, separators=(",", ":")).replace(
                "<", "\\u003c"
            ),
        )
    )
    target = OUT / "Open the line comparisons.html"
    target.write_text(html, encoding="utf8")
    check = json.loads(
        target.read_text("utf8")
        .split('<script id="data" type="application/json">', 1)[1]
        .split("</script>", 1)[0]
    )
    assert check == [summary, lines, records]
    print(target, target.stat().st_size)


if __name__ == "__main__":
    main()
