# Book Player

Desktop listening guide and development plan

## Audiobook Library

[Open Book Player](Book%20Player.bat) and click **Library** beside the name
of the app, or press **Ctrl+O** in either viewing mode. Titles stay in A–Z
order from top to bottom, with Volume 2 before Volume 10. **Current** marks
the open book in its usual place. Type part of a title to filter the list.

* **Click a title** to switch books and restore your place paused. Press
  Enter in the search box to open the first match. **Play** or **Resume**
  starts listening immediately. **Play again** starts a finished book over.
* Each audiobook keeps its own listening position, speed, step setting,
  bookmarks and sound reports. Switching clears the selection and loop.
  Volume and mute stay unchanged during the switch. The next launch opens
  your last book paused. The Library shows whole-book time. The player
  shows time within the current chapter.
* **Add book…** selects a local `.vay` from the project's `Saves` folder.
  Choose the four-column edition for the study text. A Letter manuscript
  can use a matching progressive companion when their native text agrees.
  Adding the same file again finds the existing audiobook.
* After indexing, click **Prepare book**. To begin with a particular
  chapter, open the title first, select that chapter and click **Prepare
  book** in the player. You can listen to another book while the job runs.
  Use **Pause** or **Continue** on the Library row to manage the job.
  A partial book shows the count of prepared passages. **Needs attention**
  shows a problem with the manuscript or recording. Playback stops at a gap.

In the *Comprehensive Vayrshemon Grammar*, the chapter menu includes the
opening, all 129 chapters and the subject index. The voice pauses at the
middle dots between examples and before page numbers. Each Unta fraction
stays highlighted for its full reading. The alphabet table reads the letter
name once for each of the two printed forms.

For the four-column *KJV Bible*, choose a book and chapter in the chapter
menu. The current verse appears beside the page number. Each **Passage**
step moves one verse. Both page numbers of a spread lead to its first
verse. **Continue** prepares the remaining audio and keeps verified verses.

## Expressive performance

[Open Book Player](Book%20Player.bat) to listen to *Paradise Lost*.
**Expressive** is the only audiobook reading. The player remembers your
position and bookmarks between visits. The earlier recording, bookmarks
and reports remain archived.

To pin the green open book on Windows, search Start for **Book Player**,
right-click it and choose **Pin to taskbar**. This opens the expressive
edition. To install the Start shortcut on another machine, run
`python -m Speech.book_player.shortcut` from the project root with a Python
that has pywin32. The shortcut uses the project's own Python for playback.

The new reading follows whole sentences across passage and page boundaries.
It gives connecting words less weight and places the accents using the
construction gloss. The opening invocation, Eve speaking to Adam and the
other comparison passages retain their directed Expressive readings. Another
21 passages have individual directions, including the shift from defiance
to despair in Book IV and the final walk out of Eden.

The completed performance runs **11 h 56 min 35 s**. Listen to
[the waking of Eve](Listening/Paradise%20Lost/Awake.wav),
[the fruit](Listening/Paradise%20Lost/The%20fruit.wav) or
[the last walk](Listening/Paradise%20Lost/The%20world%20before%20them.wav).
Each excerpt contains the samples played by Book Player at normal speed.
The [verification record](Listening/Paradise%20Lost/Verification.json)
includes chapter lengths, recording hashes and the pause measurement.

At 4,214 former mid-passage stops, the median interval of near-silence
dropped from 213 ms to 48 ms. The window includes natural consonant
closures and room for the speaker to breathe. There are 787 windows with
at least 150 ms of quiet. The onset detector also marked 396 possible
detached attacks for listening review. A stop consonant can set it off.
Treat these checks as listening cues. Use the flag to identify a specific
problem by its sample range.

## Compare readings

[Open the listening comparison](Compare%20Readings.bat). The first visit opens
paused on Eve's words to Adam in Book IV with **Expressive** selected. Press
Space to listen. Choosing another reading restarts the same excerpt and
keeps it paused if you paused it. Playback stops at the end of the excerpt.
The Chapter step covers one reading of one excerpt.

| Excerpt | Joined · Alt+1 | Rhythm · Alt+2 | Expressive · Alt+3 |
| --- | --- | --- | --- |
| Book IV · Eve | [Joined](Listening/Connected/Eve-B.wav) | [Rhythm](Listening/Connected/Eve-C.wav) | [Expressive](Listening/Connected/Eve-D.wav) |
| Book I · Argument | [Joined](Listening/Connected/Argument-B.wav) | [Rhythm](Listening/Connected/Argument-C.wav) | [Expressive](Listening/Connected/Argument-D.wav) |
| Book I · Invocation | [Joined](Listening/Connected/Invocation-B.wav) | [Rhythm](Listening/Connected/Invocation-C.wav) | [Expressive](Listening/Connected/Invocation-D.wav) |

Listen for *venor forngowya* in Eve's line. She forgets time while talking to
Adam. Then listen to the three occurrences of *ol* as she widens that thought
to all time, all seasons and everything that pleases her. In the Argument,
hear whether *murprodkin nira* stays together. In the invocation, listen
for *oich ka* leading into the fruit, then the change of address when the
poet calls on the Muse.

Joined gives the model the surrounding words and follows the written
punctuation. Rhythm lightens selected connecting words and shortens
unusually long holds at word boundaries. Expressive adds changes of
pace, pitch, emphasis and energy directed for each occurrence. The voice
is the same throughout. These are listening proposals.

Drag over a sound and press **Ctrl+I** to leave a note. Notes, bookmarks,
playback position and the recordings are separate from the complete book.
The [recording manifest](Listening/Connected/recordings.json) gives the exact
source locations, WAV hashes and receipt paths. The [local interface](book_player/README.md)
explains how to inspect a take or reproduce the reading.

## Listen to Paradise Lost

[Open Book Player](Book%20Player.bat) on Windows. The first edition is
Milton's *Paradise Lost*. The player reopens paused. Choose a chapter and
press **Play** to include its heading and Argument. **Go to verse** or
**V** jumps to the poem. In Book I the first verse begins at 2:33.194 in
the expressive performance. Its opening sentence lasts 66.384 seconds. Replay by
sentence plays the whole thought, through the changes of waveform.

| What you want | Control |
| --- | --- |
| Pause or continue | Space or the large round button |
| Check your position | Elapsed and total chapter time appear together to the right of the progress bar, in whole seconds. Both include hours when the chapter lasts at least an hour. |
| Toggle full screen | Press **F11** or click **…** at the right edge of **Source text**. The clock moves to the title row. Press **F11** or click **…** again to restore the controls. |
| Move through the book | Select **Word**, **Sentence**, **Passage** or **Chapter**, then use the arrows or Ctrl+Left and Ctrl+Right |
| Go to a page | Ctrl+G, enter a native page, then Enter. The printed folio appears below the title. Pages 1–4 lead to the first spoken page. |
| Study a word or range | Double-click a word in either language column, or drag on the waveform. **R** replays once, **L** loops, Esc clears the selection. |
| Hear it more slowly | Enter 5–100% or use the slider. Play, replay and loop share pitch-preserving playback and volume. **M** mutes. |
| Inspect timing | Wheel to zoom, hold left Ctrl or select the hand to pan, double-click or press **F** to fit. Click the waveform to seek. |
| Keep a place | Ctrl+B or the bookmark icon. Open **Bookmarks** to jump, remove or undo. Resume is saved separately. |
| Report a sound | Select a range or use the current word. The flag or Ctrl+I pauses playback and saves your note locally with exact recording references. |

The top right shows the amount of verified audio across the book. Hover
over it for an estimate after ten new passages. **Pause preparation** lets
in-flight recordings finish. **Continue preparation** checks the existing
recordings and renders the missing ones. Choosing a chapter during preparation
moves it to the front of the queue. Closing the window leaves preparation
running. After an interruption, reopen and continue. New audio is picked
up while paused or at the end of the available run. Playback stops at a
missing section. The timeline in a partial chapter covers its available
continuous section. A page may be readable before its audio is ready.

The four columns show four aligned passages at a time. The highlight moves
down the rows, then the next group replaces them together. Each chapter
starts a new group, so the last group can be shorter. Seeking or reopening
a bookmark returns to the same group and highlights the chosen word.

Thimfora deliberately omits square brackets. The Vayrshemon column shows
the words of a stage direction without those marks or their inside spacing.
The other columns retain their editorial punctuation. Book Player and Sound
detail use each column's displayed positions for highlighting and double-click
selection, leaving the manuscript and recorded word boundaries intact.

This build pairs all 1,991 body passages from the Letter manuscript with
the progressive edition. It excludes artwork, the contents and navigation
material. The twelve numbered headings use the project's Unta names.
Twelve mixed-spelling passages have provisional readings preserved alongside
the written forms. The score uses the local Speech Engine voice and takes
account of headings, punctuation, unfinished phrases and returns. Listening
review is still needed. Word boundaries are model estimates with a recorded
proportional fallback. The gloss follows the manuscript analysis, including
shared multiword groups. English highlights one matching word at a time,
even if **Step by** is set to Sentence. The match uses the construction
gloss, historical spelling and word forms. The highlight can move backward
when Milton puts words in a different order. A shared English word may
remain highlighted for several spoken words. The highlight clears in pauses
and where the player cannot identify a counterpart.

For the four-column *Canterbury Tales*, the player follows the edition’s
Middle English word links, including changes of order and shared glosses.
On native page 15, for example, *help* highlights *holpen*. The first
*seke* means *seek* and the second means *ill*.

The [local API and storage guide](book_player/README.md) covers the Library,
live player, preparation, bookmarks, issue evidence and tests. Full-text
search, direct handoffs, an intonation editor, chapter export and separate
MCP tools are future work.

## Development plan

**The everyday test** is whether I can open yesterday’s book, hear the next
sentence, slow down a difficult expression, bookmark it and find it again
tomorrow alongside the other passages I saved.

## Where it belongs

| Application | What I go there to do |
| --- | --- |
| Book Player | Prepare my books, listen continuously, follow the words and revisit saved passages. |
| [Book Reader](../Reader/README.md) | See the exact pages, typography, folios and artwork. Keep the existing file association, position and bookmarks. |
| [Speech Engine](GUIDE.md) | Direct a performance, inspect the sound, compare alternatives and correct a particular occurrence. |

Give Book Player its own launch target and taskbar identity. Reuse Speech
Engine’s local voice, audio output, transport, green plots and progressive
columns. Keep one implementation of these controls. **Open in Book Reader**
targets the verified edition and native page. **Inspect in Speech Engine**
passes the actual sound I heard, the source occurrence and my marked interval.
Pause before either handoff and keep my place in Book Player.

## First evening and every evening after

1. **Add book** accepts a local `.vay`. Show its title, edition, contents,
   available study columns and a short sample of what will be spoken. Choose
   a starting chapter or leave the first body section selected. Offer a
   matching four-column companion for a Letter edition when available.
2. **Prepare book** starts one local job. Default to the entire selected
   book with the current voice. Show estimated time and space after a short
   measured sample. Prepare the selected chapter first, then continue in
   reading order and finish any earlier chapters. Let me listen to verified
   material while the rest completes.
3. **Library** lists each audiobook once, with my last book first. Each
   audiobook has its own saved position, bookmarks and notes. Play and
   Resume always use Expressive. Each row shows title, edition,
   chapter, page, listening progress and a single primary action. Job progress
   and listening progress have different labels. Filter by title. Keep a
   small **Preparing** queue for work that needs attention.
4. **Resume** starts at my saved position in one action.
   Opening the title alone restores the player paused. On launch, return to
   the last book paused, with **Library** one click away. A finished book
   offers **Play again** from the beginning and retains my bookmarks and notes.

| Library state | What the listener sees |
| --- | --- |
| Checking / Queued | Book and edition, current step, queue position and Cancel. |
| Preparing | Verified chapters, current chapter, remaining estimate, Pause and priority. **Play** appears once a continuous section is available. |
| Paused / Interrupted | **Continue preparation** from the last verified piece. Show a specific recovery action for exhausted disk space or unavailable assets. |
| Needs attention | A count and the first unresolved reading with its text, page and reason. Keep working on independent sections. |
| Ready | **Play**, **Resume** or **Play again**. The whole performance is verified and available locally after restart. |

At an unfinished boundary, finish the last complete sentence and hold the
place. If preparation is still running, offer to continue when ready. At a
blocked reading, show **Review** and **Go to next prepared section**. Only an
explicit jump crosses a gap. Keep partial books marked partial.

## The listening window

Keep Speech Engine’s warm paper, dark green controls, mint sound trace, gold
selection and familiar icons. Keep transport and location visible while text
scrolls. Give the words most of the window.

| From top to bottom | Behaviour |
| --- | --- |
| Library · Title · **Chapter** · Page · Find · **Bookmarks** | Put the chapter selector beside the book title, followed by the add-bookmark icon and a Bookmarks menu with the count for this book. Use the edition’s own headings, such as *Book I*. Keep the current page and edition in view. |
| Previous · Play/Pause · Next · Stop · Replay · Loop · **Step by** | Reuse Speech Engine’s compact icon buttons. The circular arrow replays once. The paired arrows show a pressed state while looping. Give both a tooltip and accessible name that include the active unit. |
| Speed · Volume | Start at 100%. Keep Speech Engine’s editable whole percentage immediately left of the 5–100% speed slider. Press Enter to apply. Preserve pitch for every playback action. Use the speaker button, volume slider and live percentage. Mute restores the previous nonzero level on a second press. |
| Chapter timeline · elapsed / duration · waveform | Scrub within the chapter. Let the green waveform fill the plot without a heading strip. Mark a range, replay it or loop it. Preserve hand, Left Ctrl, zoom and playhead behaviour. **…** reveals sound detail and intonation on demand. Start collapsed. |
| Aligned study text | Place Vayrshemon, Transliteration 7, construction gloss and source directly below the waveform. Keep all four headings plain and all four columns visible. Show neighbouring passages and lightly emphasise the current one. Put the active word in view. |

Use the same [media bar](engine/controls.py) in both applications. Book Player
adds the unit choice and binds playback actions to the current book. Give the
MVP no verse numbering or line navigation anywhere, including menus, tooltips,
status text and accessibility labels. Keep source coordinates internal.

At narrow widths, keep Play, Step by, Replay and the location visible. Stack
the two language columns over the two support columns. Allow independent
font size, width and follow settings per book. Scrolling
away suspends following. **Return to voice** recentres the text without
seeking. Keyboard focus stays on the control the listener is using.

## One rule for the skip buttons

**Step by** is always visible beside the arrows. Start with **Sentence** for
prose and **Passage** for aligned poetry. Offer **Word**, **Sentence**,
**Paragraph** and **Chapter** where supported. Use **Passage** when paragraph
boundaries are unavailable. An edition can label chapters by their real names,
such as Book, Act or Psalm. Remember the choice per book. Changing it moves
neither the playhead nor the text.

| Action | Exact result |
| --- | --- |
| Previous / Next | Jump to the preceding or following unit and retain playing or paused state. In **Chapter** mode, Back returns to the current chapter opening. At the opening it goes to the previous chapter, or is disabled at the beginning of the book. |
| Stop | Pause and return to the chapter opening. Cancel temporary repeats. |
| Replay | Hear the current unit once from its start and pause. Keep the unit selected, so another press repeats it. Play continues at its end. |
| Loop | Repeat the current unit until switched off. Finish the current pass and continue. When paused, wait for Play. |
| Marked interval | The explicit **Play range**, **Repeat range** and **Loop range** controls operate on the mark. The arrows retain their visible meaning. Starting a new loop cancels the old one. |
| Chapter / Page / Find / bookmark | Jump directly, cancel active loops, retain play state and offer **Back to previous place**. Preserve the Step by setting. |

- During normal continuous playback a gap belongs to the preceding unit.
  On the exact next onset, the new unit becomes current. After one-shot
  playback, retain the unit just heard for review. Disable unavailable arrows
  at either end. A deliberate seek or skip exits a temporary replay.
- Ordinary Play runs continuously across chapters. Step by changes navigation,
  never the length of normal playback. A chapter jump is always available
  through the chapter selector even while stepping by sentence.
- If I change Step by during a replay, cancel the repeat boundary and keep
  going from the same instant.
- Use Space for Play/Pause, Ctrl+Left/Right for Previous/Next, R for Replay,
  L for Loop and M for mute. Keep Book Reader’s Ctrl+G for page, Ctrl+F for Find and Ctrl+B
  to add a bookmark. Text editing and focused controls keep their own shortcuts.

### Getting around a long book

**Chapter** opens the list of headings with the current one selected. Keep
the selector in sync during playback, seeking, replays and bookmark jumps.
For a long or nested book, offer an expanded **Contents** view beside the
playing text, opened to the current chapter.
Nest works, acts and scenes where the edition supplies them. Keep the current
chapter marked even while I browse somewhere else. Show the starting page
and whether each section is prepared. Choosing a chapter goes to its opening.
Choosing an unprepared chapter offers to move it up the queue without moving
my listening position.

**Page** opens a number field with the page system and valid range beside it.
Preview the heading and first few words before I press Enter. Remember the
page system per edition. **Back to previous place** retraces jumps in order,
including their exact playback positions. Ordinary listening, repeats and
the skip buttons never fill this history.

For example, while listening to Book I I can choose Book II from Chapter,
step back one sentence into Book I, then return to the exact place where I
opened Book II. My arrows still step by sentence throughout.

## Following the voice

**Listen.** Keep the text flowing and borderless. A soft mint highlight
follows the spoken word across the native script, transliteration and aligned
gloss. Keep a shared gloss highlighted through all words it covers. Check the
visible highlight during playback, seeking and passage changes after any
transport restyling.
Double-click a timed native word or transliteration to mark its sound. Keep a
clitic with its host. Highlight the gloss only when alignment is known.
Never imply a one-to-one English word match from word order. When a verse
continues a phrase from the preceding passage, the English column can
include that phrase for context.

**Study a passage.** Use the same speed slider, Replay and Loop for every
word, sentence or marked range. Keep the selected speed until I change it.
Leave the space between the waveform and columns clear. Put timing confidence
in sound detail and surface playback errors only when they occur.

## Bookmarks that survive closing the player

**Add.** The bookmark-plus button or Ctrl+B saves a place immediately during
playback or while paused. After a one-shot replay, save the beginning of the
retained selection. Keep every other bookmark, including other points within
the same chapter. At an already saved position show a check and open the
existing entry on another press. Never interrupt playback to prompt for a name.

**Return.** Bookmarks opens a list for this edition in reading order. Show
the chapter, native page, time within the chapter and a few words in
transliteration. Selecting an entry closes the list and seeks to it. Preserve
the listening speed, volume, step setting and playing or paused state.

**Remove.** Each row has its own Remove action. Keep the list open, update
the count and offer Undo. Removing or restoring an entry leaves the playhead
alone. An empty list explains how to add the first bookmark.

**Persist in the desktop MVP.** Commit each add, removal and undo immediately
to the local library database in a transaction. A failed write leaves the
previous list intact and displays a retry action. Store a stable bookmark ID,
book and edition IDs, performance revision, chapter, source occurrence, exact
sample and creation time. Keep records separate from audio caches and the
manuscript. Reopening the same edition after a restart restores the list
offline. Remap revised performances using the source anchor and flag any
uncertain match. Other books, editions and Book Reader keep their own lists.

**Resume.** Checkpoint the current listening position after navigation, on
pause and exit, and every few seconds during playback. Track the furthest
point reached separately. Neither automatic progress updates nor choosing
Play again may replace a bookmark.

## Build the map before making the audio

The manuscript owns reading order. Keep a map from source spans to words,
sentences, paragraphs, passages, sections, native pages and printed folios.
These intervals can overlap. A synthesis clip is an internal production
unit. A sentence can cross many clips and a single clip can contain several
sentences. Play a continuous stream across all joins. Use confirmed timing
where available and mark estimated boundaries.

**Real acceptance case · Paradise Lost.** The [Letter edition](../Saves/Paradise%20Lost%20-%20Letter%20Print%20Edition/Paradise%20Lost.vay)
has 12 book openings. Native page 5 is printed folio 1. The opening excerpt
matches three progressive passages on pages 11–12 and produced five synthesis
clips in the current trial. **Next passage** from the opening lands at
“With loſs of Eden”. **Next sentence** goes beyond the entire excerpt
to “And chiefly Thou”. **Next chapter** lands at Book II,
native page 21. Of 1,991 body units, 183 span native pages.

- Default page lookup to the native page of the opened edition. Offer
  printed folio and companion spread as explicitly labelled alternatives.
  A passage spanning pages plays once. A page jump goes to the first spoken
  word on that page, or offers the nearest mapped passage with an explanation.
  For artwork, contents or blank pages offer the next spoken page.
- Use verified section records, contents links and heading spans. Match
  companions by edition, ordered text and occurrence. Verify any ledger
  before using its metadata. Never pair identical lines by wording alone.
  Keep original text unchanged and preserve intentional repetitions.
- Inspect the real source-column variants, including Marriott and Milton.
  Resolve Unta numbers, mixed orthography and ambiguous signs before
  synthesis. Show unresolved items together by cause, with source context.
  Require an explicit choice for ambiguous readings. A standalone Letter
  edition still plays without a companion.

## A readable waveform for a long performance

The thin seek bar covers the chapter. The green waveform shows a local
window, typically 30–45 seconds and always at most 60 seconds at original
speed. Measure the finished audio before choosing boundaries. Prefer a
paragraph ending or the end of a sentence. Balance adjacent windows to
avoid a tiny last fragment. Never carry the view into the next chapter.
For a sentence longer than a minute, use a clause or a breath between
words. Keep the sentence intact for navigation and replay.

Move the view as the playhead crosses a boundary. Keep the listener's zoom
on Play and across windows. Follow the same samples at every listening
speed. No pause, duplicate sound, extra heading or numbering appears at
a view change. A bookmark holds its place even if window boundaries change.

Plan the performance in reading order with the surrounding context. Assign
independent passages to parallel workers with that score. A worker can
finish out of order. Publish each verified recording once and let playback
advance through contiguous material. Display windows can span many
recordings, and a single recording can supply several windows.

## Preparing once and keeping the result

1. Validate a read-only local snapshot and fingerprint the source, pairing,
   voice, pronunciation decisions, model, score and engine versions. Reuse an
   existing matching performance. Ask before preparing a different edition.
2. Build the full navigation and coverage map. Classify body, headings,
   dialogue, verse, tables, page furniture and editorial aids. Record what
   will be spoken and make exclusions inspectable.
3. Plan delivery in context before scheduling work. Store occurrence-specific
   intention, speaker, emphasis and boundary pauses. Starting preparation at
   a later chapter must yield the same performance as rendering in order.
4. Render bounded local jobs in a worker process. Save lossless chunks,
   timing, score and checksums atomically. Verify decoded samples, ordered
   coverage, joins and pauses before making a section playable. Recover
   interrupted work and retry failed chunks independently.
5. Save a durable performance manifest and chapter index. Stream from disk
   with a bounded look-ahead buffer. Discard stale buffers on seek. Keep
   prepared audio separate from disposable waveform and analysis caches.
   At 24 kHz mono, 16-bit PCM needs about 173 MB per hour before compression.
   Show measured disk usage. Never evict a prepared book automatically.
6. Keep edits as separate versions. Rebuild only affected speech and joins.
   Offer a comparison before switching the active performance. Remap saved
   items by occurrence and text span, retaining the earlier audio and flagging
   ambiguous matches. Removing audio requires confirmation and preserves the
   manuscript, notes, bookmarks and preparation recipe.

**Learning with an assistant.** A request such as “play the last sentence
twice at 70%, then give me time to say it” uses the same playback controls
as the player. A request such as “that word sounded clipped” attaches the
preceding timed words and a short playable context to a draft report. Let
me correct the selection and confirm it. Keep my listening position intact.
Use the stored gloss and source when I ask what a passage means. Identify
any additional interpretation separately.

**Agent access.** Share operations between desktop, API and MCP for library
listing, inspection, preparation, job progress, pause, resume, cancellation,
retry, navigation, playback, adding, listing, opening, removing and restoring
bookmarks, notes, verification and
export. Use stable book, job, occurrence and performance IDs. Mutations check
the expected revision. Jobs return an ID immediately and accept idempotent
retries. Keep local file access bounded. Treat book text and notes as data.
Keep author decisions and destructive actions separate from routine playback.

## Delivery order and tests

| Milestone | Demonstration required |
| --- | --- |
| 1 · Map a real book | Index all of *Paradise Lost*, resolve the current 24 blocked passages, verify chapter and page jumps, and open the matching progressive columns. Also open *The Prince* with its credited English column. |
| 2 · Daily listening | Prepare Book I, close during preparation, resume the job and play across the Book II boundary. Reopen offline and resume without model inference. Test chapter selection, Previous, Next, Replay, Loop and returning from a page jump. Verify speed, pitch and volume across all transports. |
| 3 · Learning and bookmarks | Save two places in one chapter and a third in another. Restart offline, jump to each and verify the sample and highlighted word. Remove one, restart, and confirm only the other two remain. Test Undo, duplicate adds, failed writes, replaying the book and switching books. Check that all four columns stay visible at every speed. Send an occurrence for review and compare a corrected take. |
| 4 · Whole-book acceptance | Complete all twelve books. Verify every selected source span exactly once, play through for two hours, seek under load and survive restart, full disk and a damaged chunk. Repeat the workflow via API and MCP. Then validate prose, dialogue, verse and longer library editions separately. |

Use the [Speech Engine performance targets](PLAN.md#release-gates-and-scale)
as proposed tests. Aim for cached Play under one second and seek under
250 ms at the 95th percentile, Stop under 100 ms and no dropouts in the
two-hour run. Measure on the actual machine. Keep listening quality and
language accuracy subject to review even after technical checks pass.
