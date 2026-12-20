"""The standalone four-column Dictionary. All readings are for speech only."""
import re

from ..native import require


EDITION = "c6e8cba0eb1ed5dc952205e562e2da4bd760d885bc402c0a2cc88358a1ed5ad3"
DIRECTORY = re.compile(r"Headwords pp\. (\d+)–(\d+)\. Written forms pp\. (\d+)–(\d+)\.")


def sections(book):
    """Use the two page ranges in each letter directory row for navigation."""
    starts = {}
    openings = {}
    for unit in book.units.values():
        page = unit.spans[0].page
        openings.setdefault(page,unit)
        match = DIRECTORY.fullmatch(unit.source)
        if not match:
            continue
        letter = unit.gloss.split(".",1)[0]
        if not starts:
            starts[page] = "Letter directory"
        starts[int(match[1])] = "Headwords · "+letter
        starts[int(match[3])] = "Written forms · "+letter
    require(len(starts)==89 and starts.keys()<=openings.keys(),"Check the Dictionary letter directory")
    result = {openings[1].key:(dict(chapter="Dictionary",kind="heading"),openings[1])}
    for page,name in starts.items():
        unit = openings[page]
        result[unit.key] = (dict(chapter=name),unit)
    return result


# The literal letters in the quoted names follow the Voyage and Leviathan
# readings. Every ñ here is from the Voyage names (including their index
# forms). The owl call wït also occurs alone in the written-form index.
SLOTS = str.maketrans({"ñ":"Ñ","č":"Ñ","š":"Û","ŧ":"Õ","Ŧ":"Ô","Ā":"Ä",
                       "ü":"ë","í":"i","ó":"o","ï":"i"})


def token(text,unit,start):
    if len(text.rstrip(".,"))==1:
        from tools.dictionary_rows import native_letter_names
        # The directory starts with the letter itself, and chart articles
        # print both cases. Do not name the ordinary word i in the same row.
        if start==0 and DIRECTORY.fullmatch(unit.source):
            return native_letter_names()[text[0]][1]+"."
        prefix = "den i embron rÇnÓ ÓÅtus Ýv’mç lßnun "
        if prefix in unit.text:
            at = unit.text.index(prefix)+len(prefix)
            if start in (at,at+2):
                name = native_letter_names()[unit.text[at+2]][1]
                return name+("," if start==at else ".")
        if text in ("W","J") or unit.text=="d":
            return native_letter_names()[text.lower()][1]
        if unit.text[:start].endswith("pomfÅwton ") and unit.gloss.startswith("letter "):
            return unit.text.split()[0]
    return text.replace("Püth","PüÓ").replace("püth","püÓ").translate(SLOTS)
