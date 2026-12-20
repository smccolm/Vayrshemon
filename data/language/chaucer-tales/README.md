# The Canterbury Tales · Vayrshemon register

Reviewed 17 December 2026 against the saved four-column translation and the supplied Middle English TXT, including *The Tale of Gamelyn*. These readings are provisional. The 108 previous fallback lines have been compared against the supplied source. See the [decisions and earlier readings](../../../Saves/The%20Canterbury%20Tales%20-%20Four-Column%20Progressive%20Edition/Working/Editorial%20review/Open%20the%20line%20comparisons.html#checked).

## Use in a later translation

```python
from tools.chaucer_register import load_into

grammar = load_into(language)
```

Load the existing language and the other registers you need first. The loader checks the file hashes in `manifest.json`. It keeps earlier forms and gives conflicting inherited words a separate key beginning with `chaucer_witness_`. The entry's example retains the original analysis under `witnessAnalysis` when a key changes. A conflict with a new Chaucer headword raises an error.

The [offline reader](../../../Saves/The%20Canterbury%20Tales%20-%20Reference%20Supplement/Open%20the%20Chaucer%20supplement.html) connects the native book, source spellings, examples, related meanings, and earlier vocabulary. The supplement has 2,623 additions, including 552 proper names. It includes 57 groups for word choice, 25 idioms and images, 22 grammatical examples and 69 Unta forms. Source line numbers count blank lines.

* `lexicon.json` gives each new reading, its attested context and status. `witness-vocabulary.json.gz` supplies the other vocabulary used in those passages.
* `native-names.json` identifies the source names and their variants. Prefer `ct_name_nebuchadnezzar` for Nebuchadnezzar. The alternative `ct_name_v` is evidence for TXT 9194 only. Preserve it when quoting this printing.
* `forms.json.gz` records inflected forms. `pronunciation.json` gives provisional readings generated from the language chart.
* `sense-distinctions.json`, `idioms.json` and `grammar.json` give the word groups and examples. `unta.json` distinguishes quantities by function and value.

## Evidence and rebuilding

The reference supplement's `Working/publication.json` identifies the manuscripts, hashes and shared indexes. `Working/register-validation.json` records the 6,243 source examples checked, the 2,623 new examples recompiled after loading, and the inherited forms protected. Earlier lookup pages are under `Saves/Archive/Previous editions/Before Chaucer register/`.

Start with the revised ledger. The archive under `Saves/Archive/Previous editions/Before Chaucer reading review/` contains the original editions, vocabulary and indexes. Its checksums are in verified-files.json. The review decisions and build instructions are in the four-column edition's Working/Editorial review/Reading the comparison.md. The reference supplement now indexes all 108 decisions under Reviewed line. For example, search for maynpris to see Ote's pledge.
