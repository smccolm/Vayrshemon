"""A second pass for specific sense substitutions. Suggestions are never executed as code."""

from tools.bacon_literary import process, compact, read, CACHE, TAGS

TASK = (
    """Check each pair S (early modern source) and G (revised interlinear construction gloss) for clear wrong senses. Many are fragments, damaged, marginal notes or translated Latin quotations. Use adjacent words to disambiguate. Ignore word order, inflectional differences, archaic spelling, idiomatic paraphrase and case. Do not modernize historical proper names. For each pair return just the single word OK if G conveys the sense, or one or two key corrections in this format (no explanations): wrong word in G => intended simple English base word. Example: compass => scope. Never quote whole sentences. """
    + TAGS
)


def run():
    folder = CACHE / "edited"
    lex = read(folder / "used-vocabulary.json.gz")
    u = read(folder / "ledger.json.gz")["units"]
    process(
        "recheck", TASK, {x["id"]: "S " + x["source"] + " | G " + compact(x, lex, False) for x in u}, 42, 8
    )


if __name__ == "__main__":
    run()
