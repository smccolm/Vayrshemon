"""Apply the author's title-page readings when setting the reviewed source."""

EPIGRAPH = "gal.0007.001"
GREEK = "Δεῖ δ’ ἐλευθέριον εἶναι τῇ γνώμῃ τὸν μέλλοντα φιλοσοφεῖν."
ROMAN = "Dei d’ eleutherion einai tēi gnōmēi ton mellonta philosophein."
OMISSIONS = {
    "gal.0003.001": "Englished from the Original Italian Copy, by THOMAS SALUSBURY.",
    "gal.0013.001": "LONDON, Printed by WILLIAM LEYBOURNE MDCLXI.",
}

TEXTUAL_NOTE = (
    "The historical title page omits Salusbury’s translator credit and the London printer’s "
    "imprint in all four columns. On page 6 the source column reads “"+ROMAN+"” "
    "The Greek is transcribed from the 1661 impression, scan leaf 15. "
    "The romanization uses ē and ō for eta and omega and writes subscript iota as i."
)


def edition_units(rows):
    """Keep the original witness and its offsets in the scholarly ledger."""
    printed = []
    for row in rows:
        uid = row["id"]
        if uid in OMISSIONS:
            assert row["source"] == OMISSIONS[uid]
            continue
        if uid == EPIGRAPH:
            assert row["source"] == "〈 in non-Latin alphabet 〉."
            row = dict(row, source=ROMAN)
        printed.append(row)
    return printed
