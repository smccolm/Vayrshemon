"""Index a new local manuscript for the existing Expressive preparation workers."""
from dataclasses import replace
import gzip
import json
import re

from tools.unta_language import cardinal, spoken_quantity
from ..engine import phrasing
from ..engine.api import source
from ..engine.columns import gloss_slots
from ..engine.composition import CHART
from ..native import BREAK, ROOT, digest, open_book, require
from . import dictionary
from .catalog import map_words
from .gloss import IDIOM_GROUPS, PUNCTUATION
from .library import dump, fingerprint
from .performance import directions
from .shelf import manuscript_path


# In these two published Grammars every standalone middle dot separates
# references, table cells or examples. Elsewhere it can mean multiplication.
GRAMMAR_EDITIONS = {
    "686b80d020fddbb705e26ec39e484797fad2617b38a0e42e271afa003e8a4396",  # four-column
    "0c307e6020d9cadd91100a132e2e193f9e3823c4606b35fb9289477a7106d95b",  # Letter
}
LETTER_PAIRS = {chr(upper)+" "+chr(lower) for _,upper,lower,*_ in CHART["letters"]}

# tools.vayrshemon_idioms.subject_guide prints a heading, a dot and its
# opening folio in Unta. A dot before a number elsewhere may be multiplication.
IDIOM_EDITION = "d615d5fe63c670a085adb684fd19dd8953e971f4aec3b2a0c677e589937c2041"

# Dampier's vocabulary mixes native font slots with literal letters. In
# Kampeñi, Añin, Garañina, Añar, Samñu and Hokñu, ñ represents chart ch
# (Ñ), including in Ly’Añin. Don't infer that reading in other manuscripts.
VOYAGE_EDITIONS = {
    "098d096e6305c1ae2edb0ad1ba328aff6b74f5604476a9764191cd39e61a0085",  # four-column
    "e64844f254971b10509aed51dc0864eb8054f90436ad303ff431796ba3dfb773",  # Letter
}
VOYAGE_SLOTS = str.maketrans({"ñ":"Ñ","í":"i","Ā":"Ä","ŧ":"Õ","Ŧ":"Ô","š":"Û"})

# Hobbes's vocabulary uses literal vowels in names and quoted expressions.
# The Chapter IX foldout also prints its hierarchy in the parallel columns.
LEVIATHAN_EDITIONS = {
    "fff625937169b28486e556e2a6f48e80258bb499262847394edd8e751e8142c4",  # four-column
    "8c204a9e9564fd7a734412102ad2b8a9851ff430d7f08d2d3018354fb4752f5f",  # Letter
}
LEVIATHAN_SLOTS = str.maketrans({"í":"i","ó":"o","ü":"ë","Ā":"Ä"})
FOLDOUT = re.compile(r"^[ │]*[├└]─ ")


def guide_sections(book):
    """Find the actual headings from the book's own chapter or subject guide."""
    if book.layout=="letter":
        headings = {}
        for key,unit in book.units.items():
            target = key.removeprefix("nav/toc/")
            if target!=key and book.units[target].text==unit.text:
                title = "Subject index" if target=="subject-index" else f"Chapter {int(target[2:])}"
                headings[target] = (dict(kind="heading",chapter=title),None)
        return headings
    targets = {}
    for unit in book.units.values():
        title,sep,page = (unit.source or "").rpartition(" · ")
        if sep and page.isdecimal() and " · " in unit.text:
            targets[int(page),unit.text.rsplit(" · ",1)[0]] = title
    return {u.key:(dict(kind="heading",chapter=u.source),u) for u in book.units.values()
            if u.source and targets.get((u.spans[0].page,u.text))==u.source}


def grammar_slots(native,gloss):
    """Keep both column offsets when a chapter number or table cell has its own gloss."""
    if native in LETTER_PAIRS and gloss:
        return {0:[0,len(gloss)],2:[0,len(gloss)]}
    # In the contents and headings the decimal label precedes the first gloss.
    if re.match(r"^[0-9ÀÁ]+\. ",native):
        gloss = re.sub(r"^([0-9]+\.) ",r"\1·",gloss)
    if " · " in native and native.count(" · ")==gloss.count("·"):
        # One gloss per cell, including multiword forms on either side.
        cells = re.finditer(r"[^·]+",native)
        meanings = re.finditer(r"[^·\s](?:[^·]*[^·\s])?",gloss)
        return {cell.start()+word.start():list(meaning.span())
                for cell,meaning in zip(cells,meanings,strict=True)
                for word in re.finditer(r"\S+",cell[0])}
    return gloss_slots(native.replace(" · ","   "),gloss)


def collected_works(folder,book):
    """Use the matching edition's verse ledger or work boundaries for navigation."""
    path = (folder/"edition-manifest.json").resolve()
    if not path.is_relative_to(folder) or not path.is_file() or path.stat().st_size>4*1024**2:
        return {}
    manifest = json.loads(path.read_bytes())
    if manifest.get("kind")=="frozen-historical-four-column" and manifest.get("sha256")==book.sha256:
        from .kjv import verses
        return verses(folder,book,manifest)
    if manifest.get("nativeSha256")!=book.sha256 or not manifest.get("works"):
        return {}
    require(manifest["pages"]==book.pages and manifest["units"]==len(book.units),
            "Collection size disagrees with the manuscript")
    units = iter(book.units.values())
    result = {}
    first = 1
    for work in manifest["works"]:
        last,title = work["lastPage"],work["title"]
        require(work["firstPage"]==first and first<=last<=book.pages and last%2==0
                and isinstance(title,str) and title.strip(),"Check the collection's work boundaries")
        for _ in range(work["units"]):
            unit = next(units,None)
            require(unit and first<=unit.spans[0].page<=last,"Check the page range for "+title)
            result[unit.key] = (dict(chapter=title),unit)
        first = last+1
    require(first==book.pages+1 and len(result)==len(book.units),"Incomplete collection manifest")
    return result


def companion(path,book):
    """Use chapter metadata only where the saved native text agrees."""
    if book.sha256==dictionary.EDITION:
        return dictionary.sections(book)
    if book.sha256 in GRAMMAR_EDITIONS or book.sha256==IDIOM_EDITION:
        return guide_sections(book)
    folder = path.parent
    if book.layout=="parallel":
        works = collected_works(folder,book)
        if works:
            return works
    if book.layout=="letter":
        folder = folder.with_name(folder.name.removesuffix(" - Letter Print Edition")+" - Four-Column Progressive Edition")
    ledger = folder/"Working/ledger.json"
    compressed = not ledger.is_file()
    ledger = (ledger.with_suffix(".json.gz") if compressed else ledger).resolve()
    if not ledger.is_relative_to((ROOT/"Saves").resolve()) or not ledger.is_file():
        return {}
    limit = 256*1024**2
    require(ledger.stat().st_size<=limit,"Chapter index exceeds the import limit")
    with (gzip.open(ledger,"rb") if compressed else ledger.open("rb")) as stream:
        raw = stream.read(limit+1)
    require(len(raw)<=limit,"Chapter index exceeds the import limit")
    entries = json.loads(raw).get("units",[])
    if book.layout=="parallel":
        if len(entries)!=len(book.units):
            # Preserve edited spreads. Only unambiguous matches supply chapter names.
            by_text = {}
            for entry in entries:
                text = entry.get("text")
                by_text[text] = entry if text not in by_text else None
            return {k:(by_text[u.text],u) for k,u in book.units.items() if by_text.get(u.text)}
        return {k:(entry,u) for (k,u),entry in zip(book.units.items(),entries)
                if entry.get("text")==u.text}
    matches = {entry["id"]:(entry,None) for entry in entries if entry.get("id") in book.units
               and entry.get("text")==book.units[entry["id"]].text}
    candidates = list(folder.glob("*.vay"))
    if matches and len(candidates)==1 and candidates[0].resolve().is_relative_to((ROOT/"Saves").resolve()):
        try:
            other = open_book(candidates[0])
        except (ValueError,OSError):
            # This optional companion cannot supply verified study text.
            return matches
        if other.layout=="parallel" and len(entries)==len(other.units):
            for entry,parallel in zip(entries,other.units.values()):
                text = parallel.text
                if book.sha256 in LEVIATHAN_EDITIONS and entry.get("tableId")=="knowledge-foldout":
                    text = FOLDOUT.sub("",text)
                if entry["id"] in matches and entry.get("text")==text:
                    matches[entry["id"]] = entry,parallel
    return matches


# The paired contents references in tools.riemann_layout.contents use a
# separator between two page labels. A middle dot in a formula needs review.
FOLIOS = re.compile(BREAK+r"nevrin [0-9ÀÁ]+ +(·) +ÑeÕ govis [0-9ÀÁ]+\Z")


def idiom_pointer(edition,text):
    return edition==IDIOM_EDITION and re.fullmatch(r"[^·]+ · [0-9ÀÁ]+",text) is not None


def written_words(unit,gloss,start,kind,*,grammar=False,pointer=False,slots=None):
    """Attach standalone punctuation without deleting it from the study text."""
    words = map_words(unit,replace(unit,gloss=gloss),start,kind)
    if slots is None:
        slots = grammar_slots(unit.text,gloss) if grammar else gloss_slots(unit.text,gloss)
    folios = FOLIOS.search(unit.text)
    spoken = []
    pending = None
    for w in words:
        a,b = w["nativeRange"]
        token = unit.text[a:b]
        if PUNCTUATION.fullmatch(token) or (folios and a==folios.start(1)) or ((grammar or pointer) and token=="·"):
            if not spoken or pending or token in ("(","[","“","‘","«"):
                pending = pending or w
            else:
                spoken[-1]["nativeRange"][1] = b
                spoken[-1]["terminal"] |= w["terminal"]
            continue
        w["glossRange"] = slots.get(a)
        if pending:
            w["nativeRange"][0] = pending["nativeRange"][0]
            w["sentence"] = pending["sentence"]
            pending = None
        spoken.append(w)
    if pending and spoken:
        spoken[-1]["nativeRange"][1] = words[-1]["nativeRange"][1]
    if spoken and (pointer or (grammar and (" · " in unit.text or unit.text in LETTER_PAIRS))):
        spoken[-1]["terminal"] = True
    return spoken or words


def passages(path,book):
    metadata = companion(path,book)
    rows,seen = [],set()
    chapter = last = None
    for unit in book.units.values():
        if unit.key.startswith(("nav/","aid/")) or not unit.text.strip():
            continue
        entry,parallel = metadata.get(unit.key,({},None))
        if book.layout=="parallel":
            parallel = unit
        if entry.get("chapter")=="Contents" and entry.get("id","").startswith("contents."):
            continue
        section = entry.get("chapter") or last or "Opening"
        opening = section!=last
        if opening:
            chapter = section
            number = 1
            while chapter in seen:
                number += 1
                chapter = f"{section} ({number})"
            seen.add(chapter)
            last = section
        kind = entry.get("kind","body")
        if entry.get("id","").endswith(".title"):
            kind = "heading"
        start = opening or not entry.get("continuesParagraph") or rows[-1]["words"][-1]["terminal"]
        gloss = parallel.gloss if parallel else ""
        # Mask the tree only while measuring words. Letter has no tree in
        # its native track, but its matching progressive gloss still does.
        measured = unit
        meaning = gloss
        if book.sha256 in LEVIATHAN_EDITIONS:
            if branch := FOLDOUT.match(unit.text):
                measured = replace(unit,text=" "*branch.end()+unit.text[branch.end():])
            if branch := FOLDOUT.match(gloss):
                meaning = " "*branch.end()+gloss[branch.end():]
        slots = entry.get("kjvGlossSlots")
        if book.sha256==IDIOM_EDITION:
            # The guide dot is silent. In definitions the colon separates two
            # glosses. Mask both in place so all offsets refer to printed text.
            slots = gloss_slots(unit.text.replace(" · ","   "),gloss.replace(": ","· ",1),
                                inventory=IDIOM_GROUPS)
        spoken = written_words(measured,meaning,start,kind,grammar=book.sha256 in GRAMMAR_EDITIONS,
                               pointer=idiom_pointer(book.sha256,unit.text),slots=slots)
        ref = dict(page=parallel.spans[0].page,unit=parallel.key) if parallel else None
        rows.append(dict(key=unit.key,chapter=chapter,kind=kind,native=unit.text,words=spoken,
                         paragraph=start,progressive=ref,gloss=gloss,source=parallel.source if parallel else ""))
        if entry.get("verseReference"):
            rows[-1]["verseReference"] = entry["verseReference"]
    require(rows,"This manuscript has no spoken passages")
    return rows


NUMBER = re.compile(r"([0-9ÀÁ]+)([’'][^0-9ÀÁ\s]+|[.,;:?!…]*)")
GRAMMAR_NUMBER = re.compile(r"([0-9ÀÁ]+)(?::([0-9ÀÁ]+))?(get)?([.,;:?!…]*)")
UNTA = str.maketrans("ÀÁ","AB")
SLOTS = str.maketrans({"ā":"Å","ē":"×","ī":"Ý","ō":"ß","ū":"ç"})


def read_number(token,grammar):
    match = NUMBER.fullmatch(token)
    if match:
        return cardinal(int(match[1].translate(UNTA),12))+match[2]
    # The Grammar uses a radix point in its calculations and attaches the
    # accusative directly. A colon in a different book may be a verse label.
    match = GRAMMAR_NUMBER.fullmatch(token) if grammar else None
    if not match:
        return token
    whole,fraction,ending,marks = match.groups("")
    value = int((whole+fraction).translate(UNTA),12)
    return spoken_quantity(value,"fraction",12**len(fraction))["form"]+ending+marks


def voyage_token(token):
    # The signature and three catalogue credits use initials. A bare W
    # disappears at the end of a cue. Keep its name together with Dampir.
    if token in {"W.","W","A","J","D,"}:
        from tools.dictionary_rows import native_letter_names
        name = native_letter_names()[token[0].lower()][1]
        return name+("," if token.endswith(",") else "")
    return token.translate(VOYAGE_SLOTS)


def leviathan_token(token):
    # The two epistle references are marked as possessive + cardinal in
    # the ledger. Keep the number attached to zi in one spoken word.
    if token in {"zi’1","zi’2"}:
        return "zi’"+cardinal(int(token[-1]))
    if token=="Chürch":
        return "ÐërÑ"
    if token in {"Püthßn","Püthia"}:
        token = token.replace("th","Ó")
    return token.translate(LEVIATHAN_SLOTS)


def reading(unit,spec,words,*,grammar=False,pointer=False,voyage=False,leviathan=False,
            dictionary_edition=False):
    """Expand a written Unta group once. Playback still highlights one written word."""
    parts,starts,widths = [],[],[]
    folios = FOLIOS.search(unit.text)
    if grammar and unit.text in LETTER_PAIRS:
        # The chart gives the same letter in Maxima and Minima. Bare consonant
        # pairs can lose their second onset. Use the dictionary's chart name.
        from tools.dictionary_rows import native_letter_names
        name = native_letter_names()[unit.text[-1]][1]
        return replace(unit,text=f"{name}, {name}."),spec,[1,1]
    for word in words:
        starts.append(len(parts))
        text = ""
        a,b = word["nativeRange"]
        written = unit.text[a:b]
        if pointer or (grammar and " · " in unit.text):
            if written.endswith(" ·"):
                written = written[:-2]+","
            elif b==len(unit.text):
                written += "."
        if folios:
            # Phrase the heading, source folio and edition folio separately.
            # Keep punctuation on the word so it gets no timing slot of its own.
            if b==folios.start():
                written += ":"
            elif b==folios.end(1):
                written = written[:-1].rstrip()+","
            elif b==folios.end():
                written += "."
        for token in written.split():
            token = token.translate(SLOTS).replace("ŧh","Õ")
            if voyage:
                token = voyage_token(token)
            elif leviathan:
                token = leviathan_token(token)
            elif dictionary_edition:
                token = dictionary.token(token,unit,a)
            # A mark after a closing bracket supplies its own pause or cadence.
            token = {"[":"(","]":")","]:":":","],":",","]?":"?","/":","}.get(token,token)
            # The winter refrain in Love's Labor's Lost has a short bright
            # owl call followed by a hoot. Keep the written diaeresis on screen.
            if token=="wït" and "wït wç" in unit.text and "owl call" in (unit.gloss or "").casefold():
                token = "wit"
            text += read_number(token,grammar)
        widths.append(len(text.split()))
        parts.extend(text.split())
    if parts==unit.text.split():
        return unit,spec,None
    score = dict(spec,light=[starts[j] for j in spec["light"]],
                 accents=[dict(a,word=starts[a["word"]]) for a in spec["accents"]])
    return replace(unit,text=" ".join(parts)),score,widths


def plan_for(lib,book,row,spec):
    unit = book.units[row["key"]]
    spoken,spec,widths = reading(unit,spec,row["words"],grammar=book.sha256 in GRAMMAR_EDITIONS,
                               pointer=idiom_pointer(book.sha256,unit.text),
                               voyage=book.sha256 in VOYAGE_EDITIONS,
                               leviathan=book.sha256 in LEVIATHAN_EDITIONS,
                               dictionary_edition=book.sha256==dictionary.EDITION)
    cues,controls = phrasing.score(spoken,spec)
    plan = source(lib.book.title,book,cues)
    plan.update(directions=controls,phrasing=spec,
                recipe=dict(book=lib.book.source,expectedBook=book.sha256,first=unit.key,
                            count=1,directions=[],phrasing=spec))
    if widths:
        plan.update(writtenWidths=widths,original=dict(native=unit.text,unitSha256=digest(unit.text),
                                                      reading=spoken.text))
        plan["recipe"]["reading"] = spoken.text
    return plan


def needs_index_repair(lib):
    """Recognize unrecorded indexes blocked before their readings were reviewed."""
    blocked = lib.meta("blocked",[])
    if not blocked:
        return False
    with lib.db() as db:
        if db.execute("SELECT 1 FROM audio LIMIT 1").fetchone():
            return False  # Recordings and bookmarks belong to their original revision.
        if lib.book.id in VOYAGE_EDITIONS or lib.book.id in LEVIATHAN_EDITIONS or lib.book.id==dictionary.EDITION:
            return True
        for i in blocked:
            row = json.loads(db.execute("SELECT row FROM scores WHERE id=?",(i,)).fetchone()[0])
            if (lib.book.id in GRAMMAR_EDITIONS or idiom_pointer(lib.book.id,row["native"])) and any(
                    row["native"][slice(*w["nativeRange"])]=="·" for w in row["words"]):
                return True
            folios = FOLIOS.search(row["native"])
            if folios and any(w["nativeRange"]==list(folios.span(1)) for w in row["words"]):
                return True
    return False


def index(lib):
    previous = lib.meta("revision")
    if previous and not needs_index_repair(lib):
        return
    path = manuscript_path(lib.book.source)
    book = open_book(path)
    require(book.sha256==lib.book.id,"The manuscript has changed. Add the revised edition separately.")
    rows = passages(path,book)
    hashes,problems = [],[]
    # Publish the index as one transaction. Unsupported signs stay visible as
    # gaps and cannot silently disappear from a seemingly complete reading.
    with lib.db() as db:
        if previous:
            db.execute("BEGIN IMMEDIATE")
            require(db.execute("SELECT value FROM meta WHERE key='revision'").fetchone()==(dump(previous),)
                    and not db.execute("SELECT 1 FROM audio LIMIT 1").fetchone()
                    and db.execute("SELECT count(*) FROM scores").fetchone()==(len(rows),),
                    "Audiobook changed during index repair")
            db.execute("DELETE FROM scores")
            db.execute("DELETE FROM failures")
        for i,(row,spec) in enumerate(zip(rows,directions(rows,milton=False),strict=True)):
            try:
                plan = plan_for(lib,book,row,spec)
            except ValueError as exc:
                message = f'Page {row["words"][0]["page"]} · {exc}'
                problems.append((i,message))
                plan = dict(blocked=message)
            hashes.append(fingerprint([row,plan]))
            db.execute("INSERT INTO scores VALUES(?,?,?,?)",(i,dump(row),dump(plan),hashes[-1]))
        revision = fingerprint([lib.version,book.sha256,hashes])
        db.executemany("INSERT INTO failures VALUES(?,?)",problems)
        db.executemany("INSERT OR REPLACE INTO meta VALUES(?,?)",
                       (("revision",dump(revision)),("pages",dump(book.pages)),("layout",dump(book.layout)),
                        ("blocked",dump([i for i,_ in problems]))))
