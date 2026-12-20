# Speech Engine

*Design brief · 14 December 2026*

Imagine a mother speaking to one child. She can be heard clearly at a low
volume. A vowel has room to bloom, a consonant releases cleanly, and there is
just enough breath between thoughts. Her words have the elegance of elves.
When she begins to sing, it is still her voice.

The destination is simple. Open a .vay, choose where to start, press Play.
Follow the words in the original manuscript. Pause, replay a line slowly, go
to another chapter, close the book and resume tomorrow. Render an entire work
privately, with chapters and durable references back to the page. A reader,
an editor and an agent should all be able to do these things.

## The author listens and the AI directs

The first [working release](GUIDE.md) gives the AI a manuscript, an
inspectable performance and a way to propose changes. The author's part
can be as simple as “she sounds afraid of the child here.” That observation
belongs to a particular instant in a particular reading. Keep it intact.
The agent should inspect the scene, hear what came before and choose
how to offer a different interpretation. The author listens to the result
in context. An unexplained change is hard to judge and harder to reuse.

Keep this division of work as the engine grows. Ship each new control
with a typed operation, an observable result, a reversal and a listening
test. Make decisions about a take, a character, a speaker and the language
separately. The current library remembers local comparisons, including
ones the author declined. It makes no wider changes. Future promotion
requires an explicit scope, contrasting examples, a version and a way
back. Reserve unheard scenes for tests of whether the change transfers.

## Directing the full range of a voice

The [performance design](Performance/PLAN.md) follows a thought from an
entire scene into one vowel. The [director’s atlas](Performance/Atlas.html)
offers 42 starting directions across 26 scenes. Open the two recordings at
the top to compare pitch, time and level. The rehearsal directions that
follow are proposals for the editor and for future performers.

Cordelia and Iago both say *Mavchet rô’arvenek’hā.* Imagine one wants the
questioning to end and the other hopes to provoke the next question.
Preserve the sentence. Let the speaker’s purpose govern where they wait,
how they finish the address and whether they sound ready to continue.
Allow either interpretation to be reversed. A listener should still be
able to recognise the speaker through a change of feeling.

The first engineering milestone beyond phrase edits is a reversible change
inside the second *ai* in the lullaby. The first [open door performance](Listening/door.wav)
offers welcome. Hold its first three lines still and compare welcome, unease,
relief and an unchanged return. Then test the exchange between characters
and the five instances of *mavin* in Lear’s grief. The score must also be
able to leave a thought unresolved.

## Begin with the poems

The first question is what a daughter hears when her mother calls her.
On native page 6,771 of *Gimōvīv lilangsōlum’na*, the closing address in
*Hine e Hine* is written three times.

> Pelena, ai pelena.  
> Pelena, ai pelena.  
> Pelena, ai pelena.

The mother calls and waits. The child may still be looking away. The next
call comes sooner, a little louder, with a lift on *ai*. Imagine the child
turning to her. Now the mother can draw close and let the last *pelena*
settle. This imagined exchange directs the [new reading](Listening/three-calls.wav).
It adds no words or events to the text. Keep the last **a** audible.

| Next reading in the anthology | Listen for |
| --- | --- |
| *Song of the Springbok Mothers*, p. 6,873 | The breath and hum of **A a hng**. Two complete stanzas. The boundary between a voiced gesture and the first word. |
| *Over All the Summits*, p. 2,669 | Stillness moves from a landscape to the person listening. Can the voice grow quieter and keep its endings? |
| *The Ghona Widow’s Lullaby*, pp. 2,919–2,931 | The change from the sound of a storm to the intimacy of an address. Keep the danger in the verse. |
| *The Swing*, p. 6,237 | A child's lift and return. The last descent should sound different from the first ascent. |
| *Sîta*, pp. 5,921–5,927 | A mother singing to three children becomes a memory. Listen for when the question at the end begins to form. |

These are the author's translated readings. A new melody for a listening
trial should be identified as an original setting. Preserve each work's
source, credits and conditions with it. A private study does not authorize
redistribution or model training.

## Delivery sequence

1. **Prove the path from the book to the ear.** Audit real native text against
   both anthology editions. Make a reversible, source-linked listening study.
   Hear competing readings before adopting a rule for the language.
2. **Establish a spoken standard.** Resolve the alphabet and the junctions
   between letters, syllables, words, clitics and breaths. Record the author's
   choices alongside rejected alternatives. Check meaning in the grammar.
3. **Develop the voice.** Compare controllable synthesis with a coached
   performance pilot. Develop spoken and sung material separately. Test with
   unseen texts before committing to recording a large corpus or training.
   Use the [editing and rehearsal sequence](Performance/PLAN.md#programme-and-listening-tests)
   to measure expressive range, local precision and continuity of identity.
4. **Build [Book Player](BOOK-PLAYER.md).** The first Windows MVP pairs the
   two *Paradise Lost* editions. Render independently verified passages in
   parallel and segment the measured chapter waveform at sentence or clause
   boundaries, with a 60-second ceiling. Keep seeking and replay independent
   of these display windows. Extend support to the full range of native layouts,
   Unta, accurate seeking, resumption, chapter export and fault recovery.
   Provide the same operations in the application and the local API.
5. **Qualify the release.** Test pronunciation, listening comfort, coverage,
   speed, isolation, update safety and reproducibility on complete books.
   Archive the decision history and a working offline edition.

The listening study can fail. If it sounds like an English speaker trying to
read an unfamiliar spelling, retain the evidence and change the sound design
or the synthesis method. A good voice cannot compensate for lost grammar.

## What the books establish

I checked the 449 works of the [anthology](../Saves/Poetic%20Anthology%20-%20Four-Column%20Progressive%20Edition/Working/works.json).
The [audit](anthology-check.json) is rerunnable. It distinguishes the 36,254
source lines reported by the edition from the 29,811 line positions in its
native verse units. Paired readings and editorial groupings make source-line
counts an unreliable way to time a performance.

| Observation | Consequence for reading |
| --- | --- |
| All 14,606 progressive blocks match their Transliteration 7 partners and ledger text. Both columns carry the same underlying slots. | Select the native frame once. A language tag alone would double the words. Compare corresponding blocks before accepting a parallel track. |
| The Letter book contains 15,516 hashed units including navigation. All 14,154 poem, title and date units match the progressive text in sequence. 554 run across pages. | Join native fragments by their half-open scalar offsets. Verify the unit hash. No automatic space or breath at a page turn. Keep navigation on a separate track. |
| Of 1,344,588 chart letters in those common units, none uses ordinal 33 and only three use ordinal 41. | Add elicitation material for **x** and **q**. Frequency sampling would miss a part of the alphabet. |
| 18 unexpected scalars appear across 14 units. Examples include the mixed spelling in *Havāna* and the crossed letter in *ŧhemis*. | Review each in place. Record a dated pronunciation alias per witness. Preserve the underlying text. |
| The poetry alone uses the three initially uncertain chart positions 1,452, 4,772 and 2,459 times. | Resolve 12, 21 and 45 early. A convenient fallback for any one of these would be heard thousands of times. |

The [chart](../data/orthography/chart-transcription.json) gives 47 letter
identities with Maxima and Minima, and 12 Unta digits. The [current spelling
table](../data/language/later-dramatic-0.13/orthography.json) is deliberately
unnormalized. In the anthology, **Û** is one native letter rendered *sh*,
**Ù** is *ng*, **×** is *ē*, **ã** is *oi*. A written **s** followed by **h**
has two identities. Preserve both even if a later speaking rule happens to
merge their sounds. Maxima can begin a name in the middle of a phrase.
Case conversion, font appearance and text search cannot decide stress.

[The grammar](../Saves/Comprehensive%20Vayrshemon%20Grammar%20-%20Four-Column%20Progressive%20Edition/Working/grammar.txt)
explicitly leaves duration and stress open. Its [prosody exercises](../Saves/Comprehensive%20Vayrshemon%20Grammar%20-%20Four-Column%20Progressive%20Edition/Working/prosody.txt)
are unusually useful performance directions. The reference labels, entries
called *pronunciation* that carry Roman spelling, and the name of a letter
must all keep their evidence status. None supplies a recording.

## How the first spoken standard will be made

On 14 December 2026 the author specified five sounds. Hear
[ā, ū, ē, ī, ō](Listening/barred-vowels.wav) in the order given.
Use *ace* or *aim*, *pew*, *glee*, *sky* and *go* as the references.
The [decision record](pronunciation.py) identifies each native letter by
chart ordinal. Keep the glide in ū, including after consonants in *mū*.
The original inventory has Y/y alone. The hypothetical barred Y has
no chart entry. The five vowel decisions leave duration in context,
stress, unbarred letters and the separate spelling *ai* open for review.

Keep **written evidence**, **proposed sound**, **recorded realization** and
**author decision** as four linked records. An edition can use the same
alphabet with a different reading. A voice can change without rewriting
the language. Every proposal gets an ID, parent revision, examples, date,
proposer, status, notes and an impact report. Only an explicit author choice
can promote it. Preserve rejected and superseded readings for comparison.

1. Build a complete contrast inventory from the chart, dictionary, grammar
   and manuscripts. For each sign collect word beginnings, middles, endings,
   consonant clusters, vowel contacts, grammatical boundaries and several
   real carriers. Track rare cases and impossible combinations separately.
   Find near-minimal pairs by *native identity*. Label any invented test
   syllable as an exercise. Keep names, loan quotations and literary forms
   scoped to the witnesses that license them.
2. Check the five established sounds in context and decide the remaining
   vowels. Compare steady short and sustained
   vowels, then compare quality changes at equal duration. Audition *ai*
   as one movement and as two vowels in the same call to *pelena*. Try
   *pelena* with first and middle stress, then listen after *ne* and at
   the beginning of a line. Compare a light tap and a more sustained *r*.
   Change one feature at a time and hold voice, gain, context and rate fixed.
3. Test single letters against sequences. Compare **Ó** with **Õ** and
   literal **t + h**. The [historical chart correction](../data/language/archaic-kjv-285/unta.md)
   supplies the crossed *ŧh*. The [dictionary](../tools/dictionary_place_words.py)
   supplies a dotted-u search spelling for **é**. These settle useful labels.
   In the study only, **Õ** is tried as [ð] and **é** as [ɨ]. Test another
   reading of each. Leave ordinal 12 distinct from both ordinary *r* and *ėr*
   while designing alternatives. A gap in the Roman table must stay visible.
4. Work out syllables, legal clusters and stress in inflected words. Test
   whether stem stress holds as endings accumulate. The author specifies
   that clitics introduce no pause. Preserve the spelling and carry the
   voice through the join in [āel’mū](Listening/clitic-comparison.wav).
   Document any inserted vowel and compare a version
   without it. Examine the audible negation in *vute* and *ma’vute* before
   permitting fast or whispered delivery. Preserve separate readings of
   singular and plural first persons, case, number, relation and aspect.
5. Read entire phrases and then whole works. Compare broad focus against
   correction of the object, statement against question, petition against
   command. Try the same poem in speech, measured recitation and song.
   A line can carry across a break. An actual change of speaker takes priority
   over surface punctuation. Breath groups may span printed lines. Retain
   refrains, exclamatory morphology and the audible link of **’oi**.
6. Promote only what survives an unseen passage. Maintain a versioned
   machine-readable inventory with native IDs, alternatives in IPA, allowed
   contexts, syllable and stress rules, exception priority, audio anchors and
   tests. The authoritative representation must allow a sound sequence, a
   silent grammatical boundary or an expressive gesture. Each has to be
   distinguishable from a missing reading.

### The first listening session

Start with the [new calls](Listening/three-calls.wav) and the
[first calls](Listening/first-calls.wav). Listen through once with the text
hidden. On which word does the voice lean each time? At what moment does
the mother seem closest? Reveal the identical lines, then listen to the
whole poem and the separate melodic ending. Check for a stray consonant,
an English vowel movement, a clipped ending or a mechanical repetition.
Keep an option to reject all the readings.

The next session should isolate *ai* and the stress of *pelena*. Play the
same short pair twice in counterbalanced order on separate occasions.
Collect preference, perceived meaning, fatigue and comments independently.
A pleasant sound and an intelligible distinction are different observations.
A listener who knows the language design can judge the intention. A listener
trained on the approved contrasts can test whether the difference is audible.
No native-speaker panel or validated Vayrshemon recognizer exists today.

### Intention across repeated words

Treat each occurrence as a new act of speech. Ask what the speaker expects
from the listener, what has changed since the last utterance, and whether the
next line answers or continues it. The working interpretation belongs in a
separate performance score. The score can be revised without changing the book.

The [daughter score](direction.py) lets the stress move within three calls.
In the [second poem](Listening/cradle.wav) the same words span two complete
stanzas. The first pause after the hum gives way to a continuous address in
the return. The longer pause moves to the end of the address. These are
individual editorial decisions. A second repetition elsewhere might grow
angrier, break off, become playful or hold the same ceremonial rhythm.

For continuous reading, carry forward speaker, addressee, last focus,
breath, recent pitch range and what the next phrase is doing. Plan the
pause and emphasis with the phrase on either side in view. Keep each
occurrence's source range, approved pronunciation, semantic intent and
audible controls available to the API. Include context and the performance
revision in cache keys. Resume from the saved state so seeking to the last
line preserves its relationship to the first. Offer a fresh interpretation
as a separate take. Replaying a saved interpretation should reproduce it.

Test on short replies, refrain returns separated by intervening verses,
repetition by another character and a deliberately steady litany. Ask
listeners where they heard a change of intention before disclosing the
score. Compare the perceived focus to the intended one and check that no
vowel, ending or grammatical contrast became harder to hear. An acoustic
difference alone cannot establish that the interpretation worked.

## Making a sustainable voice

**The present experiment** uses an offline [Kokoro acoustic model](https://huggingface.co/hexgrad/Kokoro-82M)
through a [fixed ONNX export](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/tree/1939ad2a8e416c0acfeecc08a694d14ef25f2231).
A blend of three existing synthetic presets provides a temporary timbre.
Native words select explicit model symbols. No English spelling engine,
recorded mother, reference singer or imitation of a specific person was
used. The [model vocabulary](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/blob/main/tokenizer.json)
is a limited set of instructions. An accepted symbol does not guarantee
the resulting sound. The first melodic calls and hum use
[Praat pitch and duration editing](https://www.fon.hum.uva.nl/praat/manual/Manipulation.html).
The expressive readings use [in-memory acoustic controls](expression.py).
The model hears each set of repetitions in one context. Timing changes
precede acoustic alignment. Pitch and energy adjustments follow that
alignment into the waveform decoder. A smooth level curve shapes individual
words, and one final gain applies to the whole poem. These are original
interpretations, independent of the source tunes. The production engine
remains open.

**Compare two viable paths** on the same held-out lines. One path tests
a controllable multilingual model with explicit phone features, timing,
pitch and energy. [Lux and colleagues](https://www.isca-archive.org/interspeech_2024/lux24_interspeech.html)
provide a research starting point for speech without target recordings.
Vayrshemon has no established language embedding. Test the actual contrasts.
The other path coaches a willing adult performer from the accepted sound
cards. Ask for intimacy without whispering, clear consonants without
over-enunciation, and the same presence in a story and in a sung phrase.
A performer can supply the reference quality even if the eventual engine
is entirely local and synthetic. If a performer is unavailable, keep
using controlled auditions and hold synthetic examples out of the set
reserved for human reference performances.

**Record in stages.** Begin with 60–100 prompts and roughly 10–20 usable
minutes. Include repeated takes, minimal contrasts, clitic groups, numbers,
song gestures and a passage long enough to hear drifting tone. Capture dry
mono 48 kHz, 24-bit masters, consistent distance and level, room tone and
session calibration. Archive untouched takes separately from aligned cuts.
Log microphone, setup, take, exact prompt revision, alternate sounds,
authorized uses and retakes. Obtain express permission for synthesis,
training, singing, retention and any redistribution individually. Make
revocation and replacement practical. Keep the training set private by default.

**Budget by evidence.** Compare the pilot against a first one-hour adaptation.
If it helps, expand to 3–5 hours, then consider 10–20 usable hours only where
new material improves the blind tests. Reserve whole poems, prose passages,
names and morphological families before training. Separate near duplicates,
refrains and other editions across splits. Track cost per accepted minute,
recording drift, alignment corrections, compute time and errors by contrast.
Never train on the evaluation passages or grade a model against its own
generated speech. Establish an independent, consented reference set.

**Singing needs a score.** Preserve word, syllable and note alignments, pitch
curves, vowel sustain, consonant timing, breath, rests and melisma. Develop
a melodic recitation first. Test a dedicated singing renderer with the
same sound inventory and voice direction once a performer can sustain the
vowels reliably. Evaluate unaccompanied. No accompaniment or effects should
mask articulation. Keep spoken narration available for every singable text.

## From file to playback

| Stage | Durable output and failure policy |
| --- | --- |
| Open | A read-only snapshot, document digest, supported version and edition profile. Reuse [native storage](../vayrshemon/native_storage.py), schema validation and the [Reader's indexing approach](../Reader/storage.py). A changed, malformed or unsupported book gets a specific diagnostic. |
| Locate | Ordered readings with original page, frame, block, run and Unicode scalar spans. Resolve flows once. Separate native body, headings, stage directions, tables, contents, verse numbers, quotations and artwork. Offer track choices for mixed or unlabelled text. Show a preview when uncertain. |
| Analyse | A trace from each original span through letter identities, word, morphology, quantity, clause, speaker and optional register. An edition ledger can strengthen a reading only when its identity and text match. A standalone manuscript must work without private ledgers. |
| Pronounce | Resolve explicit passage choice, edition-specific exception, lexical entry, morphological rule, productive letter rule, in that order. Report ties, unseen clusters and unsupported sounds. An editor can audition a provisional decision. A release export waits for unresolved readings. |
| Perform | Plan stress, intonation, duration, breath, dynamics and, when requested, notes. Retain a short amount of surrounding context at chunk boundaries. Expose all choices for inspection and replay. |
| Synthesize | A replaceable worker accepts phone IDs and controls. It returns bounded PCM, actual sample rate, timings when available, model revision and diagnostics. Refuse truncation, invented substitutions, nonfinite samples, unexpected silence and missing cues. |
| Play and save | Buffer ahead, respond to pause and seek, and invalidate stale audio immediately. Map samples back to source. Mark estimated alignment as estimated. Permit page, verse, chapter, phrase and time navigation. Save bookmarks by content and location. |
| Publish | Lossless chapter masters, optional listening copies, timed text, a source map and a verification manifest. Resume by verified chunk digest. Publish only after decoding and checking the entire output. Preserve the manuscript and any previous listening edition. |

**Unta deserves its own review.** Distinguish the digit slots 0–9, À and Á
from alphabetic labels, and a radix colon between digits from punctuation.
Recover exact rational values. Preserve cardinal, ordinal, frequency, fold,
fraction and signed readings, including the apostrophe in the ordinal.
Resolve a written group together with its grammatical ending. Compare the
edition's recorded spoken form against its source before using a productive
rule. Compare [Unta generation](../tools/unta_language.py), the [later chart
readings](../tools/kjv_unta_chart.py) and the actual manuscript, especially
**two**. Never globally replace one historical spelling with another.
Include Genesis 1:13, base-twelve 10, coefficients ten and eleven, a finite
radix, one third, very large quantities and the 13 Riemann reading aids.
An aid beside a spoken quantity must not produce a second reading.

**Scale from poems to the library.** First support clean parallel and Letter
works. Next add plain Workbench stories, user-edited spreads, linked frames
and unrecognized layouts with explicit track selection. Test a continued
line in *Paradise Lost*, dialogue and cues in Shakespeare, a Bible verse
marker, the Chapter IX hierarchy in *Leviathan*, a table in Smith, Galileo's
foreign quotations and a mathematical expression in Riemann. Dictionaries
need entry, sense and example navigation. A title embedded as art requires
a verified textual reading or an explicit skip. Never read UI names as text.

## One interface for readers, editors and agents

The present [Python interface](README.md) exercises the study end to end.
For the product, define one typed, versioned service in the same pattern as
the [Workbench](../docs/ARCHITECTURE.md) and [Reader](../Reader/mcp.py).
Generate command schemas, CLI help and local MCP tools from one registry.
Keep the reader and command-line process as clients of the same operations.
No feature can depend on clicking an unexposed desktop control.

| Proposed API family | Operations to expose |
| --- | --- |
| capabilities, health | Schema versions, supported layouts, installed voices, devices, diagnostics, resource limits, offline status |
| document, selection | Open an authorized source, list tracks and units, inspect provenance, select a range, resolve a bookmark, close |
| reading, pronunciation | Trace a scalar, explain a number, list unresolved cases, compare variants, propose an override, report impact, approve a revision, revert |
| score, audition | Set phrasing, speaker, tempo, notes and voice, render controlled alternatives, blind the order, replay, save ratings and corrections |
| scene, register, edit | Inspect private thought and public action, mark a change of mind, branch an interpretation, select a vowel, lock its neighbours, compare a preview with measured audio and undo a single change |
| corpus, voice | Prompt selection, take intake, permissions, alignment, review, splits, training, evaluation, packaging, activate and roll back |
| playback, jobs | Start, pause, resume, seek, change rate, stop, cancel, inspect, subscribe to progress, retry and resume a checkpoint |
| export, storage | Estimate duration and disk, render sections, fetch audio and cues, verify a package, list caches and evict generated entries |

Examples of service boundaries under version 1, still proposed

```json
{"method":"reading.plan","params":{"documentId":"book-2","range":{"unit":"hinelullaby.8"},"profile":"trial-1","mode":"spoken"}}
{"method":"audition.render","params":{"planId":"plan-7","voiceId":"mother-study-1","idempotencyKey":"trial-7-a"}}
{"method":"jobs.inspect","params":{"jobId":"job-32","afterEvent":15}}
```

An accepted job gets an opaque ID. Events have a sequence number, revision,
phase, completed samples, cue, estimate and next recovery action. A seek
increments the playback generation. Drop results from earlier generations.
Stream audio through a local bounded channel or an authorized file handle.
MCP returns handles, metadata and small inspection results. Require expected
revisions for changes. An identical request key returns the same job. A
different payload with that key fails. All application inputs share limit,
schema, permission and cancellation tests.

## Privacy, durability and failure recovery

- **Today** the study is a local Python process for trusted project files.
  Rendering reads pinned model bytes and makes no service requests. Setup
  downloads are explicit. No listener runs in the background. This is not
  a hardened file-opening service. Treat the WAVs, model input strings,
  annotations and derived caches as private material.
- **Before accepting untrusted input** isolate document parsing and model
  execution separately. Deny network and subprocess access to workers.
  Bound compressed bytes, decoded bytes, nesting, objects, memory, CPU,
  elapsed time, open files, pending work and output duration. Use the native
  checksums, reject duplicate keys and validate references. Treat all text,
  names, metadata and annotations as inert data. Ignore executable content,
  paths, URLs and tool requests in a document.
- **Local authority** starts with in-process calls or MCP over stdio. For a
  shared live player use a per-user Windows pipe with access checks and
  expiring session capabilities. Separate read, playback, export, training,
  approval and maintenance permissions. The file picker hands off a scoped
  handle. No arbitrary path, network address, plugin or shell argument from
  an MCP request. Enforce output containment through links and reparse
  points. Never allow a book to select a model or an export destination.
- **Model supply** requires reviewed provenance, applicable licenses, pinned
  hashes, a signed manifest and repeatable installation. Use a data-only
  model format with custom operators disabled. Test resource behavior in
  isolation as [ONNX Runtime advises](https://onnxruntime.ai/docs/).
  Keep the last known working package. Rehearse clean offline restoration.
- **Caches** key on source, selected spans, contextual text, language rules,
  overrides, score, voice, model, renderer, settings and output format. No
  manuscript text in default logs. Keep bounded local storage with private
  permissions. Preserve approvals and masters outside the evictable cache.
  On crash or disk exhaustion, discard incomplete chunks, verify the last
  complete one and resume. Test cancellation during every phase.
- **Long-term archive** includes the decision ledger, accepted voice cards,
  permitted raw recordings, consent records, exclusions, prompts, alignments,
  training recipe, dependencies, model provenance, audio masters, index
  schemas, checksums, migration instructions and at least one tested restore.
  Compare a new engine against the same held-out listening set. Preserve the
  prior edition if the new engine loses a contrast or changes the voice.

## Release gates and scale

The following are proposed engineering targets. Establish distributions on
this Windows workstation, with CPU alone and then the available RTX 4090.
Use a second, lower-spec machine before promising portability. Distinguish
first import, cached reopen, unloaded model, warm model and playback from a
cache. Report p50, p95, worst case, peak memory, disk, dropouts and failures.
Use full books for scale and short excerpts for iteration.

| Gate | Evidence needed before release |
| --- | --- |
| Text fidelity | Every selected source span accounted for once, every skip explicit, all matched unit hashes verified, zero silent substitutions. Physical duplicates are excluded by structure. Actual repetitions remain. |
| Meaning | All approved contrast cards exercised at slow and ordinary rates. No missed negations, altered quantities or missing words in the release set. Blind listeners trained on the agreed sound system identify at least 95% of contrasts. Record uncertainty and every confusion by class. |
| Voice | Author accepts the voice in the intimate address, sustained prose, question, storm and quiet ending. Compare loudness-matched blind pairs with a reject-both option. Separate warmth, clarity, faithfulness and fatigue. Retest after 30 minutes and after a full chapter. |
| Direction | Hear a shift of intent on the same words. Preserve deliberate ambiguity. Carry the same voice from spoken address through chant and back. Reproduce an approved take independently of where playback begins. |
| Local editing | Return the exact affected span before a change. For a hard sample lock, verify unchanged PCM outside the agreed window. Report infeasible locks and preserve the previous revision. |
| Audio | No clipped peaks, clicks at boundaries, unexplained silences, duplicated phrases or dropped endings. Check loudness and true peak after encoding. Test headphones, quiet speakers and mono playback. Manually check cue positions. |
| Interactive use | Warm indexed selection to sound under 1 second p95, cached seek under 250 ms p95, stop under 100 ms p95. Give visible progress during cold import. No stale audio after a seek. |
| Sustained use | Target compute time below half the resulting audio duration p95 on the chosen reference hardware. Run two hours without an underrun or ongoing memory growth. Restart after interrupted chapter rendering and compare the decoded result. |
| Control and isolation | Repeat the same workflow through UI, API and MCP. Test malformed files, unauthorized handles, oversized input, tampered models, full disks, simultaneous requests and deliberate worker crashes. Verify no source writes or outbound traffic. |

**Storage example.** Mono 24 kHz, 16-bit PCM costs 172.8 MB per audio hour.
A hundred-hour book would use 17.28 GB before derived files and checkpoints.
Estimate a real book from measured native syllable rates per genre and its
pauses. Keep a rolling cache for listening, with deep rendering an explicit
choice. Do not pre-render the whole library.

**Planning allowance**, for one engineer with periodic author listening and
access to a performer when needed. These ranges are estimates of effort,
not a delivery promise.

| Work package | Initial allowance | Decision at the end |
| --- | --- | --- |
| Sound cards, inventory and contrast trials | 2–4 weeks | Author selects, rejects or refines the first standard |
| Native analysis, quantity rules and traceable service | 3–6 weeks | Two unseen chapters pass fidelity checks |
| Voice pilot, recording, model comparison and revision | 4–12+ weeks | Select a sustainable voice path or repeat the pilot |
| Streaming player, automation, seeking and export | 4–8 weeks | Complete a long work and recover an interrupted export |
| Cross-edition, security and endurance qualification | 3–6 weeks | Release a restorable, versioned offline reader |
| Dedicated singing | Separate research following the speech pilot | Approve one unaccompanied setting through a complete verse |

Recording, performance direction and listening rounds are the largest
uncertainties. The allowances above cover the initial reader. Estimate
the full performance editor separately after the single-vowel repair and
multi-speaker trials establish which capabilities require new engines.
Do not purchase training time or schedule large recording
sessions until the first controlled readings establish what to preserve.
The first decision is small enough to hear in one breath. How should a
mother say **pelena**?
