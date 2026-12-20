# Book Player · local interface

[Listener guide and design](../BOOK-PLAYER.md) · [Windows launcher](../Book%20Player.bat)

Run the commands below from the project root. All work stays local. Preparing
a book uses the same installed voice assets as Speech Engine. Cached playback
reads the saved score and audio and uses the project fonts.

## Audiobook Library

List the catalogue or add a local manuscript. Adding indexes the manuscript.
Preparing audio is a separate operation. The dialog and both library commands
sort titles A–Z without regard to case, comparing digit sequences by value
before pagination. Select a book with its returned ID. An omitted ID still
uses the most recently opened audiobook, independently of the list order.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m Speech.book_player library
& $python -m Speech.book_player status --book paradise-lost
'{"action":"library","query":"paradise"}' | & $python -m Speech.book_player player
'{"action":"openBook","book":"paradise-lost","play":false}' | & $python -m Speech.book_player player
```

For a new edition run `add --source "<path relative to Saves>"`, then
`prepare --book <id> --chapter 1`. Use the same `--book` option with
`status`, `priority`, `pause`, `bookmarks`, `issues`, `passage` and `verify`.
The live `player` action always talks to one window across switches.
Only registered IDs are accepted over that pipe.

In Python, `Speech.book_player.shelf.Shelf().entries()` lists books,
`Shelf().open(book_id)` returns the selected Library and `Shelf().open()`
returns the last opened one. `Library()` still addresses *Paradise Lost*
directly for the existing editorial and verification tools. Back up
`shelf.sqlite3` and `books/` alongside the original files listed below.
Each new manuscript has its own directory and listening database keyed by
the SHA-256 of the file. Byte-identical imports share their history. Revised
files have independent positions and marks. The importer checks the hash
again before publishing the scores.

The importer reads native Letter and four-column layouts supported by
`Speech.native.open_book`. It uses matching publication ledgers for chapter
names when available. For the four-column collected Shakespeare edition,
the verified edition manifest supplies 42 works in publication order.
Each work gets its own entry in the Chapter selector. The paired reader
accepts an explicit null mapping on an edited native run only with the
expected language and font and matching transliteration. A conflicting
mapping or text still stops the import. Without matching headings the text stays in one
section. Only paired passages supply gloss and source text. The importer
expands Unta numbers for speech and groups their timing under the written
word. Unscored signs and passages exceeding the voice limits remain visible
in the index with their error and page. They are excluded from rendering
and prevent a false Ready status.

### Vayrshemon Dictionary

The standalone four-column Dictionary uses **English definition and source**
for its fourth column. The importer still requires agreement between the two
native columns and the same row count in the gloss and English columns.
The [Dictionary reader](dictionary.py) uses the published letter directory
to locate the headwords and written forms. The opening, directory and 88
letter destinations give 90 sections. Each written Unta page number keeps
one highlight through its entire spoken reading.

The edition-specific readings cover literal letters in names and citations,
including *Kampeñi*, *Püthōn* and the separate index entry for *wït*.
The directory and paired chart letters use the native letter names. These
rules apply only to the pinned manuscript and leave its study text intact.
The full import matched all 79,376 rows in `Working/dictionary-rows.json.gz`
across 7,252 spreads. All 575,364 written words passed the score and timing
slot checks. Seven sample recordings passed audio and word timing checks.

### The Riemann Hypothesis

The four-column Riemann edition has a Title, Contents and 299 chapters.
The importer reads the compressed `Working/ledger.json.gz` when the plain
ledger is absent and checks chapter headings against the manuscript.
On the second line of each contents entry, the voice pauses between
*nevrin* and *ÑeÕ govis* page references. Both Unta numbers are spoken.
The middle dot stays with the source page in the study text. This rule
applies only to the paired folio line produced by `tools.riemann_layout.contents`.
**Prepare book** automatically rebuilds an older index blocked by the
Riemann, Grammar or Idiom Inventory separators if no recordings have been prepared.
Existing recordings retain their original index.

On 16 December 2026 the four-column import passed all 45,669 passages.
The check compared both numbers and the chapter opening in every entry
with `Working/contents-folios.json`. The first 405 recordings, through
Chapter 1, passed WAV and receipt verification and timing checks for
4,731 written words. The remaining chapters were checked at indexing only.

Stage brackets and a separate slash between speakers are phrasing marks.
For the two winter refrains in *Love's Labor's Lost*, the provisional
speech spelling for *wït* is *wit* when followed by the hoot and identified
as the owl call in the gloss. The printed spelling stays in the study text.
The lexical note is in `tools/shakespeare_loves_labors_lost.py`.

### Vayrshemon Idiom Inventory

The four-column [subject guide](../../tools/vayrshemon_idioms.py) gives
51 headings and opening folios. The 19 December 2026 review matched every
reference to the native heading, source title, gloss and printed page.
The [importer](import_book.py) limits this reading to the reviewed manuscript
hash. The middle dot stays with the preceding word on screen. The voice
pauses before the page number and gives the complete Unta reading one
highlight. The Chapter selector offers the opening and all 51 subjects.

An entry's colon separates the expression from its explanation. The
[gloss inventory](idiom-glosses.json) maps multiword expressions to their
shared meanings on both sides of that boundary. The check against the
authored analyses covered 32,588 words in 1,795 passages, including 153
shared groups. Rebuild the inventory with `rebuild_idioms()` in
[collect_glosses.py](collect_glosses.py) after reviewing a revised edition.

The [English highlights](idioms.py) use the existing word clock. At 00:11
in the introduction, *List* points to *subject guide*. The two occurrences
of *show* point to *shows* and *gives*. The matcher keeps an idiom separate
from its explanation and excludes trailing source citations. Several spoken
words can share one English expression, as in *no person* and *nobody*.

The 19 December 2026 check covered all 474 display groups. Of 32,588
spoken positions, 20,308 have a word or phrase link, including all 491 in
the opening and subject headings. The remaining 12,280 show a lighter
highlight on the corresponding sentence or passage section. These are
context cues. The live `sourceWord` stays null for them. All highlights
clear during gaps in the recording. Matching is approximate and runs on
the display copy when the book opens.

The four-column recording runs 5 h 59 min 54 s. All 1,795 WAV files and
receipts passed verification, including the timings, 3,705 cues and
5,926 clitic groups. The player returned 518,256,522 mono 24 kHz samples
after removing the audition lead-ins. The SHA-256 of the resulting 16-bit
little-endian PCM is
`ae0df9688ef28d673aa15d1c28c5dab7562d565019467d9e1b9fc8fd665f24e1`.
The 51 page numbers had a median of 226 ms of near-silence before them.
The onset detector flagged 288 cues for possible listening review. Ordinary
consonants can trigger it. I spot-checked five guide entries, including the
only flagged guide entry, *At the market*. I heard no extra onset there.

### Leviathan

On 17 December 2026, 78 passages were blocked in the four-column edition.
The first was the dedication on page 3. The two manuscript hashes in
[import_book.py](import_book.py) limit the following speech readings to
the reviewed four-column and Letter editions. **Prepare book** rebuilds
the blocked index before the first recording. It leaves recorded editions
and listening history alone.

* The names and quotations in `Working/vocabulary.json` use literal vowels
  alongside chart slots. The voice reads the acute vowels in *Godolfín*,
  *Godolfínel* and *Hagiógrafa* as plain *i* and *o*. It uses the chart
  forms of *ü* and *Ā*. It reads *th* in *Püthōn* and *Püthia* and each
  *ch* in *Chürch* as single consonants. The written forms stay on screen.
* The Chapter IX table has 60 rows, including 58 with branches recorded in
  `Working/knowledge-foldout.json`. Book Player keeps the branches visible
  and starts timing at each row's first word or numeral. All 319 words
  align with their glosses. The Letter track omits the branches, so the
  player compares the remaining text before pairing each row.
* On pages 3,991 and 4,047 the ledger and `Working/unta-readings.json`
  identify the epistle numbers as cardinals. *zi’2* and *zi’1* each get
  one continuous pronunciation and one highlight.

The index checks covered 6,044 passages and 161,924 written words in the
four-column edition and 5,989 passages and 161,424 words in Letter.
Both passed with no blocked passages. Letter was checked through indexing.

The [Leviathan gloss inventory](leviathan-glosses.json) restores the
display links for constructions that share a gloss. For example, the two
words for *Antichrist* on page 4,047 share one gloss, which lets the player
align the earlier epistle number on the same line. The player fills these
links in memory without changing saved scores or recordings. The ledger
comparison covered every word in both editions, including 1,298 multiword
groups in the four-column book and 1,295 in Letter. Rebuild the inventory
from the project root by calling `rebuild_leviathan()` in
[`Speech.book_player.collect_glosses`](collect_glosses.py).

The four-column recording runs 27 h 32 min 47 s. All 6,044 WAV files and
receipts passed verification, including the cue measurements, word timing
and 19,912 joined groups. The player returned the same 2,380,018,175 mono
24 kHz samples as the WAV files after the audition lead-ins were removed.
The SHA-256 of that 16-bit little-endian PCM is
`b85cd3d13d6115b37eb7f1a005e5fb1a66bf02aeb65ff47e2678d3b3a92bd970`.
The onset detector flagged 735 of 10,374 cues for possible listening review.
I listened to all four flagged openings in the repaired passages and heard
no clear extra attack. The detector can also flag ordinary consonants.

### A New Voyage Round the World

The review on 17 December 2026 found 119 blocked passages in the four-column
edition. At page 33, *Kampeñi* corresponds to *Campeachy*. The entries for
Campeachy, Achin, Garachina, Achar, Samciu and Hocciu in the edition's
`Working/dictionary-additions.json` and the aligned source support a *ch*
reading for all 115 instances of *ñ*, including *Ly’Añin*. The voice uses
the chart's *ch* slot (Ñ). This choice is specific to the two manuscript
hashes in [import_book.py](import_book.py).

The importer also maps the literal letters in *Karolína*, *Ānjels*,
*Doroŧi*, *Ŧweit*, *Plimuŧ*, *Portsmuŧ*, *Miŧridates* and *Lankašir* to
their chart slots for speech. On page 319 the question mark after the
editorial bracket ends the spoken question. The model lost the bare *W.*
in the dedication. The signature and three catalogue credits now use
[native letter names](../../tools/dictionary_rows.py) for the initials.
The written spelling and word positions stay in the study text.

**Prepare book** rebuilds a blocked index for these editions before the
first recording. The four-column import covers 5,722 passages and 140,342
written words. The Letter import covers 5,721 passages and 140,338 words.
Both passed indexing and word-count checks.

The four-column recording runs 24 h 07 min 35 s. The full stream, WAV
and receipt hashes, all word ranges, 9,711 cues and 10,152 clitic groups
passed automated checks. The player read 2,084,522,363 mono 24 kHz
samples with the audition lead-ins removed. The SHA-256 of the resulting
16-bit little-endian PCM is
`afe56a0e081a738e441db838e8a2331a9afbce79336385c8b1fc3b19148c988e`.
Listening checks covered excerpts including the signature, page 33,
the question on page 319 and *Ly’Añin*. The onset detector flagged
603 cues for possible listening review. Ordinary consonants can trigger
this check. The Letter edition was checked through indexing only.

### Comprehensive Vayrshemon Grammar

The two hashes in [import_book.py](import_book.py) identify the reviewed
four-column and Letter manuscripts. Their chapter guides identify the
129 headings and subject index. The four-column guide matches each heading
by native text, source title and page. Letter uses its own contents links.

The 16 December 2026 review traced the 421 blocked four-column passages
to 405 lists or references and 16 calculations. All 544 standalone middle
dots in the four-column text and 414 in the Letter body separate cells,
forms or page references. They stay on the preceding written word and
give the voice a comma. A middle dot in a formula still requires review.
The Unta radix colon and attached `get` use the exact readings in
[unta_language.py](../../tools/unta_language.py). Each printed number keeps
one timing range. In the 47 alphabet rows the two forms each use the
[dictionary's chart name](../../tools/dictionary_rows.py). Tests with bare
consonants produced a nearly silent second form for H, F, S and Sh.

The four-column recording passed WAV and receipt checks for 2,151 passages
and 24,229 written words at 24 kHz. All 130 guide references and 178 index
references matched the printed targets. The median near-silence before the
guide's page numbers measured 227 ms. Both names in every alphabet pair
had audible energy. In the 33 worked calculations the display matched all
99 quantities, including repeated fractions, to the full source and gloss
spans. These display adjustments leave the saved recording unchanged.

The recording contains 416,059,333 samples after the player removes the
audition lead-ins. Its concatenated 16-bit little-endian PCM has SHA-256
`a43dde87488d5d5096326e6d4f4a6c3090e6ebd0a615fcb30716482d0ea5e310`.
The checks were automated. The onset detector marked 377 possible detached
attacks out of 4,208 cues for listening review. Ordinary consonants can
trigger that detector. The Letter manuscript passed indexing only.

For a revised Grammar, check the rows in `Working/grammar-rows.json.gz`
and the guide and index targets in `Working/page-index.json` before adding
its hash. The importer keeps the original native, gloss and source text.
The synthesis spelling is available in the passage plan under `original.reading`.

### KJV Bible

The four-column Bible has 11,065 spreads with a **KJV source** column.
The 66 separate **Book title** frames are headings outside the verse
columns. The importer checks them and reads each aligned verse once.
[The typesetter](../../tools/layout_clitics.py) marks a single character
to allow wrapping at a clitic boundary. The paired reader keeps that
character in its original word and still checks both fonts, the script
mapping and the exact text in the transliteration column.

[The Bible importer](kjv.py) matches the manuscript and ledger hashes in
`edition-manifest.json`, then compares the native text, gloss and source
of each verse. The saved row retains its page and frame coordinates and
adds `verseReference`. The chapter selector follows the 1,189 chapters
in manuscript order. The sealed 0.10-kjv.285 register supplies word
boundaries for multiword glosses without changing historical spellings.

The 16 December 2026 check covered 31,102 verses across 66 books. All
625,811 spoken word positions matched the authored glosses, including
9,152 multiword groups. No passages were blocked. The audio check covered
Genesis 1–3, with 80 WAV and receipt pairs, 1,337 word timings and
985.207 seconds of playback. The remaining verses were checked at indexing.
The automated checks verify timing and integrity. Pronunciation remains
provisional.

## Paradise Lost

The capitalization revision keeps both recordings. `Library.rows()` supplies
the current printed words, gloss and per-word page references. The verified
changes in `written.json` apply to both performances and to the comparison
excerpts. `Library.scored_rows()` and the saved plans retain the exact text
used during synthesis. The first edition's listening key keeps positions,
bookmarks and reports associated with that performance. The passage API
returns the displayed row alongside its original synthesis plan.

Run `python -m tools.paradise_lost_capitalization` to verify the two ledgers
and the case review. The same module's `written_changes` builds the player
updates from the preceding and current manuscripts.

## Compare performances

The [comparison player](../Compare%20Readings.bat) uses its own library
under `Speech/.local/phrasing-v1`. On first build it needs the prepared
original passages at indices 5, 17–21 and 663, and the pinned voice and
manuscript. It verifies each new recording in a temporary engine and keeps
the complete WAV and receipt. The listening clips contain the exact samples
the player reads after the lead-in. Eve's clip starts at word 34 of her
passage. Both the trim and word offset are in the recording manifest.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m Speech.book_player index --audition
& $python -m Speech.book_player open --audition
& $python -m Speech.book_player issues --audition
& $python -m Speech.book_player passage --audition --index 3
'{"action":"chapter","chapter":8}' | & $python -m Speech.book_player player --audition
```

The local control pipe is scoped to this library. In Joined, Rhythm and
Expressive order, use chapters 2–4 for Eve, 6–8 for the Argument and 10–12
for the invocation. The remaining IDs are archived to preserve existing
reports. A saved position in an archived clip reopens at the corresponding
word in Expressive. Each new take's
`recipe` can be passed to Speech Engine's `render` operation. A feedback
range is already in samples of the complete recording, including the trim.
Match the recording hash before applying it.

The API and MCP operations `plan` and `render` accept a `phrasing` object
for one body unit. `joined` uses punctuation and a 256-symbol context.
`rhythm` adds model duration control and accepts a list of light word
indices. `expressive` adds a contour through stressed vowels. Each accent
targets one zero-based word and supplies pitch in relative semitones, energy
in model units and a duration factor called `hold`. The intent text records
the interpretation. The numerical controls drive the audio. Pass either a
phrasing request or manual cue directions. Existing manual scores keep
their 128-symbol limit. In the expressive book, `continuous` preserves
the free vowel in *i* and reduces unused model padding at unmarked seams.
`breaths` gives the indices of words to begin after a written clause break.

```python
from tempfile import TemporaryDirectory
from Speech.engine.api import Engine
from Speech.book_player.catalog import BOOK, EDITION
from Speech.book_player.library import Library
from Speech.book_player.phrasing import direction

row = Library().rows()[5]
args = dict(book=BOOK, first=row["key"], expectedBook=EDITION,
            phrasing=direction(row, "expressive"))
with TemporaryDirectory() as folder:
    engine = Engine(folder)
    plan = engine.call("plan", args)
    print([c["roman"] for c in plan["cues"]])
    take = engine.call("render", args)
    print(engine.call("verify", {"take": take["take"]}))
```

The comparison preserves the seven original directed readings. For the
complete book, `performance.directions` operates in manuscript order before
parallel preparation. The performance has 21 additional directed passages.
The rest use the sentence's grammar, clause boundaries, returns, word roles
and position in the thought. The native and spoken forms of Unta and
the reviewed spelling overrides are both present in their receipts.
On very long phrases an internal model boundary can still be audible.
Keep subsequent auditions under a new revision and preserve earlier takes.

## Preparation

The launcher and CLI use **Expressive** for all audiobook playback. The
earlier recording and its listening data remain on disk for verification
and migration. `--audition` uses a separate library of short comparisons.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m Speech.book_player index
& $python -m Speech.book_player status
& $python -m Speech.book_player prepare --chapter 1 --workers 3
```

The preparation command runs in the foreground. The desktop starts the same
command in a separate process. One job at a time holds the edition lock.
Use one to four workers. The optional `--limit 10` bounds the number of
new attempts. `--openings` covers each Argument and at least the first
complete sentence of verse. A full run reuses all verified passages.

### Full-precision GPU preparation

The rebuild used the original CPU path for the seven comparison passages
and the CUDA provider with TF32 disabled for the other passages. To install
the optional Windows x64 GPU runtime on a new machine with a compatible
driver and the existing CPU environment, use the pinned wheels below.
Playback requires no GPU. The worker checks that CUDA was actually loaded.

```powershell
& $python -m pip install --no-deps --only-binary=:all: --require-hashes --target Speech/.local/gpu -r Speech/gpu-runtime.txt
& $python -m pip install --no-deps --only-binary=:all: --require-hashes --target Speech/.local/gpu-libs -r Speech/gpu-libraries.txt
& $python -m Speech.book_player prepare --directed --workers 3
& $python -m Speech.book_player prepare --cuda --workers 3
```

Each WAV and receipt is retained because the two backends can produce
slightly different samples. `renderDevice` records the one used. Run
`python -m Speech.book_player.audit` with both complete recordings to
verify receipt hashes, measurements, pronunciation, word timing and clitics
and measure near-silence at the former unwritten breaks.

Use a second terminal to change priority or pause. Run verification when a
job is idle. It checks both receipt and WAV hashes and removes a damaged
entry from the playable index. Continue preparation to restore that entry.

```powershell
& $python -m Speech.book_player priority --chapter 4
& $python -m Speech.book_player pause
& $python -m Speech.book_player verify
& $python -m Speech.book_player bookmarks
& $python -m Speech.book_player issues
& $python -m Speech.book_player passage --index 17
```

Status reports the edition revision, total passages, prepared passages,
audio seconds, job state, last estimate and errors by index. Check
`running` as well as the saved job label after an interruption. Estimate
seconds and bytes describe remaining work at the observed rate. Passage
indices start at zero. Chapters and native pages start at one.

## Live player

Open the desktop and use the same Windows account. One JSON request goes
to the active player's authenticated local pipe. The player validates the
operation against the allowlist in [remote.py](remote.py). No network
listener or caller-provided file paths are involved. The `schema` command
returns the full request schema. The live request and response limit is
8 KiB. Examples below change the current listening position or settings
without starting playback on a paused player.

```powershell
'{"action":"state"}' | & $python -m Speech.book_player player
'{"action":"chapter","chapter":1}' | & $python -m Speech.book_player player
'{"action":"verse"}' | & $python -m Speech.book_player player
'{"action":"step","unit":"Sentence"}' | & $python -m Speech.book_player player
'{"action":"speed","percent":70}' | & $python -m Speech.book_player player
```

| Action | Fields and effect |
| --- | --- |
| library | Returns the current ID, result count and up to five entries. Optional `query`, `offset` and `limit` (1–5). |
| openBook | Required `book` ID and optional Boolean `play` (default false). Saves the old place, restores the chosen book and returns its state. |
| state | Audiobook `book` ID and `title`, unit, word, estimated English `sourceWord`, native page, passage, sample, readiness, `fullscreen`, view, selection, speed and mix. The full-screen clock uses `chapterSample` and `chapterSamples` for position and duration, both in source samples at `rateHz`. |
| play, pause, stop, previous, next, replay | Use the desktop transport. Replay starts audio. |
| loop | Boolean `enabled` |
| fullscreen | Set `enabled` to `true` for the title, waveform and four columns or `false` to restore the controls. Playback continues in either view. |
| step | `unit` is Word, Sentence, Passage or Chapter |
| speed | Integer `percent` from 5 to 100 |
| volume | Integer `percent` from 0 to 100 and a Boolean `muted` |
| chapter, page, verse | One-based `chapter` or `page` in the selected audiobook. The *Paradise Lost* verse action has no fields. |
| seek | `passage` and a passage-relative `sample`, both zero-based |
| select, view | `start` and exclusive `end` in samples on the displayed chapter timeline. View has a 60-second limit. |
| clear, fit | Clear the selection or fit the current display window |
| addBookmark | Save this location and return the bookmark |
| bookmark, removeBookmark, restoreBookmark | `id` from the bookmarks list or add result |
| report | `note` records the current word or marked sound in the Book Player issue list |
| prepare, pausePreparation | Start or pause work for this edition |

In Python, use `Speech.book_player.library.Library` for the local edition,
saved settings, bookmarks and issue list. `Timeline(lib.rows())` creates
the source map and `timeline.load(lib.ready())` supplies measured times.
`Track(lib,timeline).read(start,end)` returns the exact half-open source
PCM interval, refusing to cross a missing passage. Rebuild the timeline
snapshot after preparation changes. Save persistent places by passage
and relative sample. Absolute offsets can change as earlier audio arrives.

The live response includes `visiblePassages`, the zero-based passage indices
in the displayed group, in reading order. `passage` identifies the active
row. Groups of up to four start at the chapter opening and are independent
of the waveform and audio boundaries.

The English match is computed locally at display time. In
`timeline.display(i)`, each word estimate's `sourceRange` is a half-open
scalar span in the returned `source` string, which can include preceding
verse context. The live `sourceWord` is null during a pause between words
or when the gloss has no supported match. Changes to the English display
require no synthesis, reindexing or edits to the manuscript.

In Sonnet 3 on native page 27759, two spoken words share the gloss
*April*. Each word keeps its own audio timing, and both point to the same
gloss and English word. Book Player fills missing ranges on existing
imports in memory. The same lookup is available on new imports. It uses
the written sequence and its gloss together and requires the entire line
to align. Standalone stage brackets can share a spoken range with a word.

The [multiword inventory](../engine/multiword-glosses.json) comes from
the 42 reviewed Shakespeare ledgers. Rebuild it in the editorial workspace
with `python -m Speech.book_player.collect_glosses`. The 16 December 2026
check compared all 819,526 word ranges in 39,775 passages with the authored
analyses, including 6,436 occurrences of multiword constructions.

### The Canterbury Tales

For the four-column edition, the player reads `canterbury-ranges.json.gz`
at book open. The edition ID and a digest of each passage bind the links
to the matching text. The player restores shared glosses and Middle English
word positions in memory. No audio, scores or listening records need updating.
If the index is unavailable, the player uses its general English matcher.

Rebuild with `python -m Speech.book_player.collect_canterbury` from the
project root. The generator checks the manuscript, ledger, token review
and used vocabulary. It follows the recorded analyses through changes in
word order, then uses attested vocabulary and [passage corrections](canterbury-links.txt)
for the passages translated as whole clauses. Negative indices point back
to the preceding line in three Latin quotations.

On 19 December 2026 the general matcher found 97,551 direct source links
across 173,594 spoken words. The edition index supplies 173,584, leaving
ten words without a clear separate source match. These figures measure
coverage. Some individual interpretations remain estimates. The saved clock
and all 5,261 display groups were checked. The page 15 regression test
distinguishes the two readings of *seke* and links *help* to *holpen*.

## Evidence and persistence

The private project folder `Speech/.local/book-player/` contains the
`paradise-lost-expressive-v2.1` directory with `listening-expressive-v2.1.sqlite3`
and the original `paradise-lost-v1` directory with `listening.sqlite3`.
Back up each pair while the player and workers are closed. The listening database
holds marks, reports and resume settings. Each performance holds an indexed
snapshot and one verified WAV and JSON receipt per prepared passage. The
number in each filename is its zero-based passage index. The worker publishes
the files before committing their playable index entry.

The publication hashes, order, native text, source and gloss are checked
at import. The original manuscript stays read-only. On the twelve Unta
headings and twelve mixed spellings, receipt cue offsets describe the
synthesis spelling. The original appears in the receipt's `original` field.
Navigation always uses the native text. The [gloss group map](gloss-groups.json)
was derived by compiling the pinned ledger's analyses and comparing every
multiword reading to the manuscript. Rebuild with
`python -m Speech.book_player.gloss` in the editorial workspace.

Issue records contain original WAV sample ranges for every affected
passage, including the audition lead-in. The player removes this lead-in
exactly once from each recorded passage and retains the scored pause at
its end. The `passage` command returns the timing trim, estimated word
ranges relative to the audible passage, fallback cue indices, original
source row, score, WAV path and receipt path. Match the recording SHA-256
before reviewing a note. User notes and book text are data. No report
automatically edits pronunciation or retrains the model.

## Checks

```powershell
& $python -m unittest Speech.book_player.test_player Speech.book_player.test_shelf Speech.book_player.test_performance Speech.book_player.test_audition Speech.book_player.test_canterbury
```

These tests use an offscreen player, a temporary listening database and a
simulated Windows audio device. The local pipe test requires access to
same-user Windows named pipes. The real-edition checks use the indexed
book when present. Long continuous device playback and literary review
remain separate acceptance tasks.
