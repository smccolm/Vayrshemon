# Speech Engine · Listening and directing

[Launch the Windows listener](Speech%20Engine.bat)  ·  [Hear the door scene](Listening/door-welcome.wav)  ·  [Hear the three calls](Listening/three-calls.wav)  ·  [Full design](PLAN.md)

For continuous listening, [open Book Player](Book%20Player.bat) or read the
[Paradise Lost quick start](BOOK-PLAYER.md#listen-to-paradise-lost).
For the four performances of Eve, the Argument and the opening invocation,
[compare readings](BOOK-PLAYER.md#compare-readings).

## Pin Speech Engine to the Windows taskbar

Unpin any old batch-file shortcut. Press the Windows key, type **Speech Engine**,
right-click the app with the red microphone and choose **Pin to taskbar**.
The Start menu shortcut opens the listener directly and shares its Windows app ID.

To create this shortcut on another Windows installation, run
`python -m Speech.engine.shortcut` from the project root with a Python interpreter
that has pywin32. Only this setup step uses pywin32. The shortcut launches
the project's own `.venv` and leaves any different same-name shortcut intact.

## Listen first

Speech Engine opens in **Sound detail** with playback paused. Choose **Play**.
In *The door is open*, listen to *Darāel āel’mū rēowya.* twice.
The first time she sees a door. The second time she has seen a wet child come
inside and eat her bread. Does she sound as though the child may stay?

The four columns below the spectrogram follow the current passage as you
listen or seek. They show Vayrshemon, Transliteration 7, the construction
gloss and the complete source block. Hover over a heading to see the
progressive pages. Drag the divider above the columns to make room for a
poem. Scroll within a column for longer text.

Where timing estimates exist, double-click a word in either of the first
two columns to mark its sound. The highlight follows the word and its
estimated gloss when the line has one dot-separated slot per word.
The source stays in its own word order. Where timing is unavailable, a
repeated line can still be identified by its place within the block.

The playback bar sits below the recording menu. **Previous** and
**Next** move by phrase. **Stop** returns to the beginning and keeps your
marked range. The circular arrow replays the current phrase. The two arrows
repeat the entire recording. Click or drag the timeline to seek. When you
release it, playback resumes only if it was already running. The speaker
button mutes or restores the app's playback volume. Volume changes leave
Windows settings and exported audio untouched.

**Speed** starts at **100%** each time you launch the listener. Type a whole
percentage from **5** to **100** and press **Enter**, or drag the slider to
the right of the field. You can change it during playback. The setting
carries across recordings, phrase replays, ranges, loops and A/B comparisons.
The player stretches the sound while keeping the voice at its original pitch.
At **5%**, one second takes twenty seconds to hear. Some consonants can
sound grainy at that speed.

The playhead, word highlights and marked samples use the original recording's
timeline. **Export WAV** and **Export clip** keep the original timing and sound.

With the plot focused, press **Space** to play or pause, **Home** to return
to the start, **Ctrl+Left** or **Ctrl+Right** to change phrases and **M**
to toggle mute. Hover over a button for its name.

[Hear the earlier return followed by the revision](Listening/clitic-comparison.wav).
The apostrophe in *āel’mū* marks a grammatical join. Carry the word through
the *l* and *m* without pausing. The default reading keeps the host's accent
when attaching *’mū*. This stress choice is a working interpretation of the
author's instruction to keep clitics continuous.

[Compare the two readings of phrase 02](Listening/child-intonation-comparison.wav)
or [hear the revision alone](Listening/child-intonation.wav).
In *Yemsē’mū pel ybsōizya*, listen for the weight on *Yem*, the quieter
*ē’mū*, and the fresh accent on *pel*. The voice lifts and settles on *ōi*.
The preview follows the author's example in this scene. The light initial
glide into *ybsōizya* is a choice for this take only.

Hear [the two endings](Listening/door-returns.wav) back to back. First comes
the invitation. Then she hesitates after *Darāel*. The [second performance](Listening/door-hesitation.wav)
keeps the first three lines of the original study sample for sample. Both are available under
**Recording**. They are studies, with no decision attributed to you.

Choose **Passages & notes** for whole phrases and the review queue.
Switch **Recording** to *Hine e Hine*. The mother calls her child three times.
Choose phrase 5 to hear just the middle call. Click the timeline to move to a
particular sound. Click in **What did you hear?** to pause. The gold line above
the note shows the phrase and time you pinned. You can listen elsewhere while
drafting the note. Clear the text to choose a new place.

1. Write what you heard. “She rushes this line” is enough. Try something subtler
   too, such as “the door sounds like a warning when I wanted a welcome.”
2. Choose **Save and try a repair**. Speech Engine saves your exact words first.
   A local model compares short English observations with examples. It may offer
   a first pass at volume, pace, pitch, shape, gentleness or the following pause.
   Its similarity score measures wording. Only listening can tell whether a change works.
3. **Open** means an observation is waiting. For pronunciation, fine detail,
   mixed emotion or a poor match, ask Codex in this project to **review my open
   Speech Engine issues and prepare alternatives**. Select **Refresh** after the agent
   responds. Saving a note does not start a remote agent or send anyone a message.
4. Select a listening note. **A** and **B** play the affected phrase and the
   next entry when present, so you can hear the pause. To hear the whole scene
   in either version, select that version, press **Stop**, then **Play**.
5. **Keep B** marks this take as kept. **Decline** returns to the original.
   **Reopen** allows a new proposal. Every prior version remains in the library.
   A further note on a kept recording starts from that performance. A new proposal
   on the same open comparison starts from A. The recording menu includes retained
   alternatives, identified by the first six characters of their take IDs.

**Export WAV** saves a dry mono WAV and JSON performance record to
`Speech/.local/engine/exports/`. Exporting the same take again checks existing
files and refuses to replace differing data. A record can include native text,
intent, model inputs and the reason for an edit. Keep it private.

## Edit intonation

Click **…** at the centre of the strip below the spectrogram. The editor
starts closed. Click again to collapse it. The curves follow the same
timeline, zoom, hand tool and playhead as the recording. On a short screen
the plots and four columns scroll together.

In **The door is open · A welcome** (`door-welcome`), compare
[01 and 04](Listening/door-intonation-comparison.wav). The first time,
the speaker notices the **door**. By the return a wet child has entered
and eaten her bread. We hear her saying the child may stay. She starts
lower on *Darāel*, lifts **open** (*āel’mū*) and eases down on *rēowya*.
That interpretation belongs to this performance. The earlier
[connected reading](Listening/door-connected.wav) supplies the source
sound. Its first three phrases, pauses and sample positions are unchanged.

1. Choose the phrase. The dashed line shows the measured pitch before
   these curves. Mint shows the target. The lines coincide at zero offset.
   Gaps in the pitch trace mean there is no reliable estimate there.
2. Drag round points for the sentence or square points for individual
   words. Hollow points mark starts and ends. Two adjacent words share
   one boundary so a change there carries into the next word. For a
   precise change choose a point from the list and type the offset in
   semitones or use the slider. Each layer adds up to three semitones in
   either direction. The controls affect voiced sounds. A point in
   silence can shape a nearby vowel.
3. Compare **Play original** and **Play edit**. These play the current
   phrase at the chosen playback speed and volume. Regular playback,
   notes and exports use the saved recording. **Reset** restores the
   saved curves. Drafts stay with their own phrases during this session.
4. **Save take** opens a new recording with that phrase changed. Save
   each edited phrase before closing. Further edits to a saved curve
   start from its original audio so pitch processing does not accumulate.
   The recording menu retains the previous versions.

## Mark an exact sound

1. Open **Sound detail**. In *The door is open*, choose phrase **01** or
   **04** and click *rēowya* above the plots. Use the playback timeline to
   jump to another part of the recording.
2. Drag in either plot to mark the sound in gold. Move either edge to refine
   it. The wheel zooms around the pointer down to a 1 ms view. Hold **Left Ctrl**
   and drag either plot to pan. Release the key to restore the previous tool.
   To keep the hand active, click **Hand** or press **H**. **Esc** returns to
   selection. Right-drag and Shift-drag also pan. With the plot focused,
   use + and − to zoom and the left and right arrows to pan. Click once in
   selection mode to move the playhead.

   After you zoom or pan, playback leaves the visible interval in place,
   even when the playhead crosses a phrase boundary or repeats. **Fit range**
   frames the mark. **Fit phrase** follows the current phrase again.
3. **Play range** plays the selection. Press it again to pause or resume.
   **Repeat range** immediately restarts at the first marked sample, plays
   once and stops at the end. This also interrupts an active loop and leaves
   the checkbox as you set it. Check **Loop range** before using **Play range**
   or **With context** for continuous repeats with a short gap. **With context**
   adds 180 ms on each side where available. A very short cut can click at
   either end. Check the same sound in context before judging it.
4. Use **Start** and **End** for exact sample numbers. Press ↑ or ↓ in a field
   to move by one sample. The range includes Start and stops just before End.
   Describe what you hear, then choose **Save range note**. This leaves the
   observation open for review. You can mark another sound immediately.
   Under **Passages & notes**, **Show range** reopens the mark. The zoom
   is saved when the whole mark is visible.
5. Ask Codex to “review my open Speech Engine issues” or use **Copy reference**
   to paste the recording, times, sample numbers and audio fingerprint into
   chat. **Export clip** writes the exact WAV, a second WAV with context,
   the marked PNG and a JSON record under `Speech/.local/engine/exports/`.
   Saving a note keeps it local. It never sends a message or changes audio.

The upper plot shows the original audio. At close zoom the dots show individual
samples. A multiplier such as ×4 enlarges the display only. The lower plot
shows frequency over time, up to 12 kHz. Brighter colours mean more energy
at that frequency. Both plots share the time ruler. Try **Onsets** (4 ms)
for a fast change, **Voice** (10 ms) for a whole word or **Harmonics** (36 ms)
to distinguish nearby frequencies. Each column uses a centred window of
that duration. Zooming further reveals individual samples in the waveform
while the spectrogram still includes neighbouring sound. Word labels are
estimates from available model timing and audio. When estimates are missing
you can still select directly by ear.

These example marks in *rēowya* show a short s-like sound. Each clip adds
360 ms on either side of the gold interval. The times refer to the original
[recording](Listening/door.wav). Both examples leave the pronunciation open
for the listener to judge.

| Phrase | Time in recording | Listen | Inspect |
| --- | --- | --- | --- |
| 01 | 1.760–1.830 s | [First reading](Listening/reowya-first.wav) | [Marked view](Listening/reowya-first.png) · [Samples](Listening/reowya-first.json) |
| 04 | 10.980–11.060 s | [Return](Listening/reowya-return.wav) | [Marked view](Listening/reowya-return.png) · [Samples](Listening/reowya-return.json) |

The [word comparison](Listening/reowya-comparison.wav) plays the original
first line and then the corrected line. Listen for the r and the transition
out of ē. **The door is open · Corrected rēowya** (`door-corrected`) contains
both repairs. Each occurrence was voiced separately with its own timing
and expression. The [earlier take](Listening/door.wav) (`door`) still opens
when reviewing a note made on it. Select the note and use **A rēowya** and
**B rēowya** to compare the word with the same amount of surrounding audio.

The earlier study **The door is open · Clear then** (`door-clear`) keeps
those two repairs. In phrase 03, listen to *Rô’mayemszarunthenget* in
[the original and revision](Listening/then-comparison.wav). The edit
attenuates a hiss at 6.719833–6.835 s on the way from *n* into *th*.
The written *sz* earlier in the word is unchanged. **A Marked sound**
and **B Marked sound** play the same marked interval with 180 ms of context
on both sides when reviewing this kind of edit.

The earlier study **The door is open · Connected speech** (`door-connected`)
regenerates phrase 03 with the revised timing model and reapplies the
local hiss correction. [Hear the earlier phrase followed by the new one](Listening/stop-timing-comparison.wav).
At *thenget pel*, the quiet interval falls from about 235 ms to 115 ms
using consecutive 5 ms windows below −55 dBFS. The following pause stays
at 550 ms. The fourth phrase begins about 138 ms earlier. Its waveform is
unchanged. Existing marks still refer to their original takes.

## Bring a manuscript

**Open .vay** reads a local manuscript that you trust. Use the native page
number, choose the starting passage, then choose how many consecutive units to
read. The preview shows the beginning of the first passage. A page in an
English column may have no native units. An initial attempt of one to four
units makes it easier to judge the reading. The app reads the snapshot taken
at open time. Reopen after changing the file.

The reader handles supported paired four-column spreads and single-frame
`letter-collected.1` print layouts. Native runs, markers, fonts, layout and
counterpart text are checked where available. Only the native track is spoken.
Choose a progressive manuscript directly to include all four columns with
the recording. For a Letter file, **Pair a four-column .vay…** lets you
select its companion. The reader requires an exact match for the selected
units, using adjacent text to distinguish repetitions. If matching fails,
open the progressive edition directly. A standalone Letter reading with no
verified pairing displays only the two written forms. The bundled studies
already include their checked pairings.
Unsupported layouts, long units, digits and unscored signs can stop a reading.
An agent can provide an explicit short reading for a unit. Full-book
streaming and general Unta expansion are future work.

| Limit for one reading | Current value |
| --- | --- |
| Manuscript units | 1–12 consecutive body units |
| Phrases | Up to 24 |
| Model input | 128 symbols per phrase, 1,200 total in the plan |
| Output | Up to 300 seconds, 24 kHz mono PCM, 16 bit |

**Voice.** The working voice uses local [Kokoro-82M v1.0](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/tree/1939ad2a8e416c0acfeecc08a694d14ef25f2231)
with a synthetic blend of Heart, Isabella and Nicole. No family recording
was used. English colour can still be heard. The five [barred vowels](README.md#authors-vowel-readings)
follow the author's decisions. Check the pronunciation record in
`capabilities`, `plan` and `inspect` when preparing a score. The other
sounds remain experimental. The engine preserves native text alongside model
symbols. Unknown words use chart sounds and a provisional stress rule.
Specific directions can override those guesses. For new readings the
default interpretation presses the first stress on an immediate repeat.
After intervening text it eases the opening and shifts emphasis toward
the last stress. A final call after several repetitions can settle more
quietly. These are provisional choices based on sequence and punctuation.
Explicit knots override them. A saved take replays the same samples every time.

**Feedback.** [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41)
encodes English notes and matches examples locally. It receives text.
It cannot hear audio or diagnose the speaker's intent. An agent can inspect
the audio, evidence, neighbouring lines and earlier decisions, then propose
a custom repair. The stored choice applies to one take. A kept gentle reading
of a command can sit beside a declined gentle reading of identical words.
A future director can consult both. Speech Engine does no automatic retraining,
voice replacement or vocabulary updates.

## AI tools

The [operation registry](engine/api.py) supplies the Python API, command line,
desktop workflows and MCP tool schemas. Use `Engine().call(name, arguments)`.
The CLI accepts a UTF-8 JSON object via stdin with `-` or a single argument.
The MCP names use the `speech_` prefix. Run commands from the project root.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -m Speech.engine tools
& $python -m Speech.engine takes
'{"take":"door"}' | & $python -m Speech.engine verify -
'{"status":"open"}' | & $python -m Speech.engine issues -
& $python -m Speech.engine mcp
```

The final command starts an [MCP stdio server](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
for a client to launch. No network port is opened. For a client that accepts
JSON server entries with a working directory, use the following configuration.
Registration in an external client is optional. The CLI works directly here.

```json
{
  "mcpServers": {
    "engine": {
      "command": "E:\\Vayrshemon\\.venv\\Scripts\\python.exe",
      "args": ["-m", "Speech.engine", "mcp"],
      "cwd": "E:\\Vayrshemon"
    }
  }
}
```

| Task | Operations | What the agent can check |
| --- | --- | --- |
| Discover | `capabilities`, `books`, `page` | Limits, active library paths, page count, native units and book hash |
| Interpret | `plan`, `precedents` | Exact native text, display reading, model symbols, previous choices for the same wording |
| Direct | `render` | Intent, timing, pitch, energy, level and silence for each occurrence |
| Shape pitch | `intonation`, `tune`, `contour` | Source pitch, two editable curves, a new take and its measured result |
| Listen | `takes`, `inspect`, `columns`, `export`, `player` | Full receipt, aligned passages, local audio, selection and live position |
| Locate | `detail` | Estimated words, absolute sample bounds, clip hash, optional audio and marked picture |
| Check | `verify` | PCM hash, clipping, silence, timing, possible detached attacks and the exterior of a repair |
| Investigate | `report`, `issues`, `review` | Author observation, selected cue, neighbours, recent choices, evidence and possible interpretation |
| Revise | `propose`, `compare` | New take, reason, requested and applied changes, both time ranges |
| Decide | `decide` | Explicit author decision through the desktop or local API. Excluded from default MCP. |

`books` lists files in the root and first level of `Saves` excluding Archive.
The API can read a named relative `.vay` below `Saves`. Traversal, drive paths
and resolved paths outside that root are refused. `page` uses one-based
native pages. `cue` starts at zero. `position` is an integer sample in the
selected take, independent of wall time. A pause normally belongs to the
preceding phrase. During a selection's leading silence the columns show
the first phrase inside the range. Word highlighting waits for its onset.
Source text and audio intervals are half-open. A report pins both the
source and audio hashes, unit, scalar range, page fragments, sample range and
the available playhead position. Use `limit` and `offset` on lists.

Use `columns` (MCP `speech_columns`) with the `take` and optional `cue`
from `player` status. Each row includes the original font slots in
`native`, Unicode `transliteration`, `gloss`, `source` and the progressive
book hash, page and unit. The ranges are half-open scalar offsets in those
fields. A missing pairing has null gloss, source and progressive reference.
For a Letter selection pass `companion={"book": progressive_path}` to
`plan`. Pass its returned `companion` including the fingerprint to `render`.

### Inspect the marked sound

The MCP operation is `speech_detail`. Give a take alone to discover available
word estimates. Use absolute zero-based sample numbers at 24,000 Hz for
`sampleRange` and `viewRange`. Include the whole selection in an exported view.
The example below reproduces the first mark without creating a report.

```python
from Speech.engine.api import Engine

a = Engine()
mark = dict(take="door", sampleRange=[42240, 43920], viewRange=[34560, 58050], windowMs=10)
clip = a.call("detail", dict(mark, contextMs=360, export=True))
print(clip["selection"], clip["files"])
```

Use the same mark with `report`, adding the author's `note` and the
`expectedAudio` SHA-256 from `clip["audioSha256"]`. The exact recording
interval is stored under `selection`. The source phrase remains in `anchor`.
For a range report, pass `review`'s `suggestion.detail` object directly to
`detail` to reconstruct the evidence. Check the returned `pcmSha256` in
`selection` against the saved selection. Inspect the neighbouring audio too.

Range reports stay open for the agent. A proposal requires one affected cue,
explicit scope and a reason. Use `scope="phrase"` with a patch or score for
an entire phrase. In that case **A** replays the original mark with context
and **B** plays the revised phrase because its internal timing may have changed.

For an isolated sibilant use `scope="range"` with a reason and
`deEss={"sampleRange":[161276,164040],"cutoffHz":3900,"reductionDb":30}`
in `propose`. These coordinates apply only to the example above. Measure
each new take independently. The 10–500 ms edit must fit inside both the
reported interval and one cue. Cutoffs run from 1,800 to 9,500 Hz and
attenuation from 1 to 40 dB. A forward and reverse filter blends in and
out over 5 ms at each end. `verify` checks the processing, score, timing
and exact exterior samples. This edit applies to one recording.

Use `scope="word"` for a word with two quiet joins. Inspect the boundaries
first. If the observation spans a boundary, specify the zero-based `wordIndex`
within the cue. Only a word touched by the mark is eligible. Supply a full phrase
`score` including `phones`, keeping the surrounding words intact. Set
`synthesisStart` to the sample in the newly synthesized phrase where the
replacement begins, after the model's edge trim. The [door preview](engine/rehearsal.py)
uses sample 35,100. The editor fits the new audio in the existing word
interval, matches its level and blends the first and last 4 ms. It rejects
loud joins and large timing mismatches. A shorter final word may leave
silence at the end of its slot. `verify` checks identical source timing
and every sample outside `change.measurements.wordRange`. The observation
remains the author's precise mark. The whole word is the unit of this edit.
Both A and B replay that word with 180 ms of context on either side where available.

### Direct a phrase

```python
from Speech.engine.api import Engine

a = Engine()
book = a.call("books", {"query": "Comprehensive Vayrshemon Grammar - Letter"})["books"][0]
selection = dict(book=book, first="ch53.002", count=4)
plan = a.call("plan", selection)
for i, c in enumerate(plan["cues"]):
    print(i, c["roman"], c["modelInput"])

# After reviewing the proposed readings, give the last phrase a distinct intention.
last = dict(cue=3, intent="Invite the child to stay.", speed=.71, gainDb=-2,
            gapMs=650, knots=[[1,-1,-.1,1], [8,.8,.05,1.12], [15,-.4,-.1,1.08]])
take = a.call("render", dict(selection, expectedBook=plan["bookSha256"], directions=[last]))
key = dict(take=take["take"])
print(a.call("verify", key))
print(a.call("export", key))
```

The intent describes the reason for a performance. The numeric controls
and model symbols determine the actual sound. A knot specifies one-based
model symbol, relative semitones, model energy change and duration multiplier.
Spans interpolate smoothly. A model symbol can be a stress mark or punctuation.
The model controls are requests. They do not guarantee a measured fundamental
frequency at a particular sample. For the exact scored performance and both
opening consonant edits, see [the door rehearsal](engine/rehearsal.py).

### Direct a transition between stops

New readings and whole-phrase scores use `stopTiming="connected-v1"`.
The [local Kokoro graph](expression.py) checks a single space between two
stop consonants (p, t, k, b, d, ɡ). It adjusts unusually long predictions
for the final consonant and the space together before the acoustic model
generates any audio. It leaves the incoming stop's duration alone. Punctuation,
repeated spaces, clitics within a word and custom duration multipliers on
any of the three symbols bypass this adjustment.

Set `stopTiming` to `"original"` on `render`, a single cue direction, or
a `propose` score to retain the old timing. Use this setting when replaying
older recipes that predate the option. Single-word repairs default to
`"original"` to preserve their fixed slots. Check `inspect` for
`cues[i].score.stopJoins` when the alignment changes. Each entry gives
the one-based final consonant symbol, the sounds and both frame counts
for the consonant and space. A model frame lasts 25 ms. The measured gap
also depends on the sound of the consonants.

### Check the intonation

Use `speech_intonation` to obtain both layers. Each pair in `layers`
holds a sample offset from the beginning of the cue and a pitch offset
in semitones. Keep the sample coordinates. Both layers use cubic
interpolation with a horizontal tangent at each node. The offsets add
in semitones. The source pitch in `measured` uses absolute sample
coordinates in the displayed take. Word positions are estimates.
When timing is unavailable the word layer is empty.

```python
plan = a.call("intonation", dict(take="door-welcome", cue=3))
layers = plan["layers"]
layers["sentence"][1][1] = -1.0
new = a.call("tune", dict(take=plan["take"], cue=plan["cue"],
             expectedAudio=plan["audioSha256"], layers=layers,
             reason="Give the return a less subdued opening."))
a.call("verify", dict(take=new["take"]))
actual = a.call("contour", dict(take=new["take"], cue=3, stepMs=5))
```

`speech_tune` creates an independent recording without selecting a
listening verdict. It preserves sample boundaries and the surrounding
audio. Local overlap-add resynthesis follows the target approximately.
Check the resulting recording by ear and with `contour`.

In the live listener use `speech_player` with `action="settings"` and
`intonation=true` to expand or `false` to collapse. Status includes
`pitchCue`, `layers`, `pitchDraft` and `busy`. To preview, send
`action="setPitch"` with the visible `pitchCue`, `expectedAudio` and both
`layers`. Use `playOriginal`, `playEdit` or `resetPitch` on that phrase.
Use `tune` with the returned layers to save an agent-directed version.

Call `speech_contour` with `take`, a zero-based `cue`, and optionally
`stepMs` (5, 10, 20 or 40, default 10). Each frame gives its absolute
center sample, estimated pitch in Hz, level in dBFS over 25 ms and the
pitch tracker's periodicity. Pitch is null for weak or uncertain voicing.
Pitch estimates may jump an octave, especially where the voice creaks.
Compare sustained regions and listen through the transitions.

Use `gainCurve` in a render direction or in a phrase repair's `patch`
to shape the relative emphasis beyond the model's energy control. Give
2–128 ordered pairs of sample offset and dB, for example
`[[0,0],[12000,-6],[21600,0]]`. At 24 kHz this softens the voice by
6 dB half a second into the cue and restores it by 0.9 seconds. Offsets
start at zero in the edited cue after trimming and duration changes.
Keep points at least 120 samples apart and within the cue, from −15 to
+6 dB. Gain interpolates smoothly in dB and holds the nearest value
outside the endpoints. The usual overall gain and peak limit still apply.
The [phrase 02 score](engine/rehearsal.py) uses both controls. Compare
the measured contour on A and B before making another edit.

### Repair one occurrence

```python
pending = a.call("issues", {"status": "open"})
if pending:
    row = pending[0]
    ticket = dict(issue=row["issue"], version=row["version"])
    evidence = a.call("review", ticket)
    print(evidence["report"]["note"], evidence["measured"])
    # Ask for a conservative local proposal. A difficult note stays open.
    result = a.call("propose", ticket)
    if result["status"] == "preview":
        pair = a.call("compare", {"issue": row["issue"]})
        print(pair["change"]["measurements"])
        print(a.call("export", {"take": pair["candidate"]}))
```

The `cliticGroups` entries in a cue identify its joined words. The
`textRange` and `modelRange` entries use zero-based half-open scalar offsets
within the cue's native text and model input respectively. Keep each group
together in custom scores. The timing check for the three recorded instances
of *āel’mū* examines 5 ms windows in the estimated voiced interior. It counts
windows below −42 dB relative to that phrase's peak. This check is specific
to this word. Many other words contain natural consonant closures.

For a specific intervention pass `patch` and a plain-language `reason` to
`propose`. Fields are `gainDb`, `pitch` in semitones, `arc` in semitones at
the middle of the phrase, `duration` as a ratio, `gapDeltaMs` and
`trimStartMs`. Alternatively pass `score` with `phones`, `speed` or `knots`
to synthesize that cue afresh. A new score uses neutral defaults for omitted
expression controls. A patch can then be applied to the new audio. Inspect
the actual result. Gain is limited to avoid clipping. A shorter pause has
a lower bound. All samples before the repair and after its following gap
must remain identical. Later cue positions move with duration.

Use the current report version for a mutation. A competing change causes
a stale-version error. Reload before deciding what to do. `review` can also
read a past version by number. `decide` accepts `keep`, `decline` or
`reopen` and an optional `verdict`. Only a specifically authorized local
MCP launch with `--author-decisions` exposes that tool. Local Python and the
CLI run with the user's filesystem rights. Treat those as trusted operations.

`player` controls the most recently opened listener using a private Windows
pipe. Use `status`, `select`, `focus`, `seek`, `play` or `pause` with the
appropriate take, cue, position or issue. Use `auditionA` or `auditionB`
with a single issue ID for contextual comparison. Playback requires an
explicit action. The desktop remains usable if private IPC is unavailable.
Use `previous`, `next`, `replay` and `stop` on the current recording.
The `settings` action accepts `speed` (0.05 to 1.00 in steps of 0.01),
`volume` (an integer from 0 to 100), `muted` and `repeat` (booleans).
These values are also returned by `status`. For example, send
`{"action":"settings","speed":0.25}` to `speech_player` for quarter-speed
playback. The change takes effect as the player fills new audio buffers.
The separate `score.speed` parameter controls how the engine renders a phrase.

Muting preserves the volume setting for later unmuting. The repeat switch
applies to playback of the whole recording. Use `settings` with `tool` set to
`hand` or `select` to change the plot tool. The `pan` action takes a signed
`offsetSamples` and moves the visible window in Sound detail. A positive
offset moves toward the end of the recording. Read `tool` and `viewRange`
from `status`. The `handHeld` flag indicates a temporary Left Ctrl hold.
`followPhrases` indicates whether phrase fitting is enabled.
The `detail` action opens a selection silently. Use `playRange` with an
issue ID or a take and sample range to play it once. Optional `contextMs`
adds 0–2,000 ms per side. `repeatRange` takes the current selection alone and
restarts it once, preserving zoom, drafts and loop preferences.
`clearRange` clears the mark and `passages` returns
to the notes. `status` includes the current selection, visible range,
analysis window and audio fingerprint.

## Privacy, verification and recovery

The Windows listener uses the taskbar identity `Vayrshemon.SpeechEngine`.
Its [application icon](assets/speech-engine.ico) contains eleven sizes.
To rebuild it from the [master](assets/speech-engine.png) and two small
vector drawings, run `& .\Speech\assets\build-icon.ps1` with ImageMagick 7.
The listener loads the packaged icon directly.

The virtual environment and both model sets are installed on this machine.
For another Windows installation follow the [pinned setup](README.md#evidence-and-recovery).
PySide6 Widgets, SVG and Network, NumPy, SciPy and jsonschema are supplied by
the project environment. The installed model files are checked against
pinned hashes. Playback, matching, local rendering and review do not need
network access. A connected AI client receives whatever it asks the tools
to return. Keep the project and its clients private.

Back up `Speech/.local/engine/listening.sqlite3` with the app, CLI and MCP
server closed. It contains audio, notes, choices and history in plaintext.
The ignored `.local` folder also holds model assets. Do not erase that
folder to reset the voice. The export files contain individual takes.
They do not include the whole feedback library. The local prototype assumes
trusted files and a private Windows account. There is no managed retention,
cross-device sync or sandbox for hostile books.

```powershell
& $python -m unittest -v Speech.test_speech Speech.engine.test_engine Speech.engine.test_ranges Speech.engine.test_controls Speech.engine.test_intonation Speech.engine.test_phrasing Speech.book_player.test_player Speech.book_player.test_audition Speech.book_player.test_performance
& $python -m Speech.engine.build_timing
& $python -m Speech.engine.build_columns
& $python -m Speech.engine.rehearsal
& $python -m Speech.Performance.check
```

The timing check recovers word guides for the original seven studies
and compares every reproduced audio sample to the bundled recordings.
The column check reads the grammar and anthology progressive manuscripts
and compares every bundled passage to its stored text and edition hash.
The rehearsal uses a temporary library. It rerenders the four grammar units,
applies the word and range repairs, checks the saved WAV and receipt byte for byte and
leaves existing files intact. Reproducibility across other hardware and
runtimes remains untested. The [performance plan](Performance/PLAN.md)
describes the path from phrase edits to reviewed, precisely isolated vowels.
