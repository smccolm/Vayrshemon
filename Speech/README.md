# Speech Engine

**[Launch Speech Engine](Speech%20Engine.bat)** on this Windows machine. It opens in
**Sound detail** with playback paused. The playback bar above the waveform
includes phrase navigation, play, pause, stop, replay, repeat, a timeline,
speed and volume. Type **5–100** in **Speed** and press Enter or drag its
slider to slow playback while keeping the voice's pitch. Press Space with
the plot focused to play or pause.
Click **…** beneath the spectrogram to open the [intonation editor](GUIDE.md#edit-intonation).
Move a round sentence point or a square word point. **Play edit** auditions
the phrase and **Save take** puts it into a separate recording.
The progressive columns below the plot follow the recording. Double-click
a timed word in the native script or Transliteration 7 to mark its sound.
Drag the divider above the columns to give a long passage more room.
For a whole phrase, choose
**Passages & notes** and click in the note box. Speech Engine pauses and pins your
note to that occurrence. Describe what you heard and choose **Save and try
a repair**. Compare **A** and **B**, then keep or decline the revision.
For subtler work, ask Codex to “review my open Speech Engine issues” and click
**Refresh** after the agent responds.

**Point out a sound.** In **Sound detail**, choose phrase 01 or 04 of
*The door is open* and click *rēowya*. Drag across the waveform or the
spectrogram, then choose **With context** to hear your selection in the word.
Hold **Left Ctrl** and drag to pan. Release it to restore your previous
tool. **H** toggles the hand tool. Playback preserves a manually zoomed
or panned view. **Fit phrase** resumes automatic phrase following.
Use **Save range note** to share the exact interval with a reviewing agent.
The [listening guide](GUIDE.md#mark-an-exact-sound) explains zoom and replay.
Two example selections from the original recording show a brief high-frequency sound in the
[first reading](Listening/reowya-first.png) and [return](Listening/reowya-return.png).

**[Compare the original and proposed first rēowya](Listening/reowya-comparison.wav)**.
Listen to the attack of the r and the movement from ē to o. The
[preview](Listening/reowya-preview.wav) changes that word alone. The
[record](Listening/reowya-comparison.json) gives the exact edit and score.

Start with [The door is open](Listening/door-welcome.wav). The default
reading carries the r into ē without the t-like attack on either occurrence.
The [correction record](Listening/door-corrected.json) gives both word edits.
In phrase 03, [compare the original and revised transition into *then*](Listening/then-comparison.wav).
The [local edit](Listening/door-clear.json) softens the hiss after *run*
and keeps the written *sz* earlier in *Rô’mayemszarunthenget*.
In [the two readings of phrase 03](Listening/stop-timing-comparison.wav),
listen for the shorter transition from *thenget* into *pel*. New readings
use [connected speech timing](GUIDE.md#direct-a-transition-between-stops)
in the local duration predictor.
In [lines 01 and 04 side by side](Listening/door-intonation-comparison.wav),
listen for the accent moving from *Darāel* (door) to *āel’mū* (open).
After the child has come inside and eaten, the speaker offers a welcome.
The [previous reading](Listening/door-connected.wav) remains available.
Compare [the two earlier endings](Listening/door-returns.wav)
or play the [hesitant reading](Listening/door-hesitation.wav) in full.
The [original audio](Listening/door.wav) and [record](Listening/door.json)
preserve the earlier performance and the timing of its notes.
For the mother's voice, select
**Hine e Hine** and listen to the last three calls.

The [listening and agent guide](GUIDE.md) covers the desktop, manuscript
selection, local models, evidence, Python, CLI and MCP. The author chooses
performances. No choice changes a manuscript or trains a voice.

## Author's vowel readings

[Hear the five barred vowels](Listening/barred-vowels.wav) in this order.

| Letter | Sound | Reference |
| --- | --- | --- |
| Ā ā | /eɪ/ | ace, aim |
| Ū ū | /juː/ | pew |
| Ē ē | /iː/ | glee |
| Ī ī | /aɪ/ | sky |
| Ō ō | /oʊ/ | go |

These author decisions apply to both cases. The [original Thimfora chart](../Inputs/Origins_2_Thimfora_2.jpg)
ends with *yalta*, Y/y. It has no barred Y. The [shared rules](pronunciation.py)
drive new readings and the directed poem and door scores. The [earlier performances](Archive/Before%20barred%20vowels.zip)
retain the prior pronunciation guesses for comparison.

## Continuous clitics

[Compare the two readings of *Darāel āel’mū rēowya.*](Listening/clitic-comparison.wav)
The earlier take plays first. In the revised take, listen for the uninterrupted
movement through *āel’mū*. The written apostrophe stays in place. The author
has specified that a clitic adds no pause. The [hesitant performance](Listening/door-hesitation.wav)
still waits after *Darāel*.

The [listening check](Listening/clitic-comparison.json) measures the voiced
interior of the word in all three performances. The [previous scores and
audio](Archive/Before%20continuous%20clitics.zip) remain available.

## Standalone listening studies

Open [Listen.html](Listen.html) in a local browser, or play any of the WAVs
below. The files are ready to play without a server, Python or network access.
The listening page can hide the text, switch to Thimfora when the font loads,
start from a selected passage and repeat from there. Keep the Listening folder
beside the HTML and player script.

**Explore the performance plan.** The [director’s atlas](Performance/Atlas.html)
compares measured pitch and level in two recordings. Its 42 proposed
registers each include two ways to perform a passage. The
[editor design](Performance/PLAN.md) describes how to direct a scene,
edit one vowel and control the same operations through an API or MCP.
The [rehearsals](Performance/rehearsals.json), [layered scene](Performance/scene-proposal.json)
and [sample change request](Performance/edit-proposal.json) are planning data.
The original study renderer supports the seven named studies below.

**Start with the [three calls](Listening/three-calls.wav).** Listen once
without reading, then compare the [first version](Listening/first-calls.wav).
The mother says *Pelena, ai pelena* each time. Where does the emphasis fall?
The three calls begin at 15.565 seconds in the new performance.

| Private listening study | Source and duration |
| --- | --- |
| [Hine e Hine · expressive](Listening/expressive.wav) | Anthology pp. 6,771–6,772, Letter p. 816 · 22.7 s |
| [Song of the Springbok Mothers · expressive](Listening/cradle.wav) | Anthology pp. 6,873–6,874, Letter p. 827 · 11.6 s |
| [Hine e Hine · melodic ending](Listening/cadence.wav) | Anthology pp. 6,771–6,772, Letter p. 816 · 26.0 s |
| [Hine e Hine · first reading](Listening/spoken.wav) | The same ten lines, with a spoken close · 23.7 s |
| [Song of the Springbok Mothers · melodic hum](Listening/springbok.wav) | Anthology pp. 6,873–6,874, Letter p. 827 · 12.9 s |
| [Leave the cord / Do not leave the cord](Listening/commands.wav) | Grammar p. 237, Letter p. 52 · 7.4 s |
| [Needle, reed, brook](Listening/echo.wav) | Grammar p. 233, Letter p. 51 · 6.1 s |

The [project plan](PLAN.md) describes the proposed spoken language, the
recording and synthesis programme, service design, cost drivers and release
tests. Speech Engine also reads short selections from supported native editions.
The five barred vowels follow the author's examples. Other readings remain
provisional. Full-book narration, a native trained voice, vowel-level editing and
finished singing remain research work.

## What is being heard

The texts are the Vayrshemon readings of the anthology's Māori lullaby
*Hine e Hine* and the ǀXam *Song of the Springbok Mothers*. Their [catalogue
records](../Saves/Poetic%20Anthology%20-%20Four-Column%20Progressive%20Edition/Working/works.json)
are `hinelullaby` and `springbok`. The first has three closing addresses in
the supplied version. The second has two stanzas. Both are retained. Titles,
dates, glosses and source columns are excluded. The melodic ending and hum
curves are new performance proposals. No original tune was imported.

The voice is a provisional synthetic blend of three [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M)
presets. No family recording or voice clone was used. [The score](score.py)
maps the exact written forms to explicit model inputs. [The renderer](render.py)
uses the local acoustic model and, for the earlier melodic experiments,
[Praat](https://www.fon.hum.uva.nl/praat/manual/Manipulation.html).
The composer can replace this backend independently
of the manuscript. Stress, pitch, rhythm and the other vowel sounds remain
open choices. There is still English influence in the sound, including some
vowel movement in *pelena* and a vowel-like onset in the hum. Test the final
breath for an apparent extra consonant. The command pair lets the listener
check whether the negative prefix is clear.

The earlier spoken and melodic studies share their first three takes before
whole-file peak normalization. All three versions have six playback cues.
Each complete WAV has an adjacent JSON record with the edition hash,
page, frame, half-open scalar ranges, model symbols, render controls, sample
ranges and audio hash. All recordings are mono 24 kHz, 16-bit PCM.

## How the return changes

In the new reading the mother first calls and waits. She speaks again
more quickly, reaching a little higher on *ai*. After a longer pause the
last *pelena* gets a small swell of sound in a much quieter line. The table
uses the [finished audio](Listening/calls.json). Cue duration includes a
short margin at each edge. Levels are unweighted RMS over each cue.

| Call | Cue duration | Level | Median voiced pitch | Strongest 100 ms falls on |
| --- | ---: | ---: | ---: | --- |
| First | 1.95 s | −24.1 dBFS | 192 Hz | First *pelena* |
| Second | 1.62 s | −21.0 dBFS | 187 Hz | *ai* |
| Third | 2.10 s | −28.4 dBFS | 175 Hz | Last *pelena* |

The two stanzas of *Song of the Springbok Mothers* share the same text.
Listen for the pause after the first hum and the longer pause after
*pel’hā* on the return.

The [directions](direction.py) are authored for these passages. Each group
is synthesized together. [Expression controls](expression.py) change
duration, pitch and energy inside the model in memory. Volume moves within
individual words. A single peak adjustment preserves differences across the
whole reading. Each performance is reproducible. Playing a file again
repeats that interpretation, including its changes of emphasis.

## Original study controls

Run all commands from the project root. Setup has already been done on this
machine. The Python API is the primary automation interface. The CLI prints
JSON to stdout, with failures on stderr. Paths are shell arguments chosen by
the caller. Use only trusted local books in this experimental process.

```powershell
$python = '.\.venv\Scripts\python.exe'
$poems = (Get-ChildItem 'Saves/Poetic Anthology - Letter Print Edition/*.vay').FullName
$spread = (Get-ChildItem 'Saves/Poetic Anthology - Four-Column Progressive Edition/*.vay').FullName
$grammar = (Get-ChildItem 'Saves/Comprehensive Vayrshemon Grammar - Letter Print Edition/*.vay').FullName
& $python -m Speech catalog
& $python -m Speech inspect $poems --page 816
& $python -m Speech score $spread expressive
& $python -m Speech directions expressive
& $python -m Speech verify $poems expressive Speech/Listening
& $python -m Speech verify $grammar commands Speech/Listening
& $python -m Speech audit $spread $poems
& $python -m Speech render $poems expressive Speech/.local/take-01
& $python -m Speech.comparison $poems Speech/Listening Speech/.local/comparison-01
```

Render accepts either corresponding edition. It refuses an already occupied
output name. A recording's source receipt belongs to the file used to make it.
The included receipts use the Letter editions. The audit also reads the
progressive Working ledger, page index and catalogue. The renderer needs none
of them.

```python
from pathlib import Path
from Speech.native import open_book
from Speech.score import CARDS, score
from Speech.render import render, export
from Speech.verify import verify
from Speech.direction import directions, groups
from Speech.expression import ExpressiveVoice, controls

book = open_book(next(Path("Saves/Poetic Anthology - Letter Print Edition").glob("*.vay")))
passages = book.at(816)
takes = score(book, "expressive")
voice = ExpressiveVoice()
wav_bytes, source_cues = render(book, "expressive", voice)
report = verify(book, "expressive", "Speech/Listening")

# Inspect or audition the closing group independently.
group, symbols = list(groups(takes, "expressive"))[-1]
curve = controls(len(symbols), group.knots)
raw_audio, frames = voice.perform(symbols, group.speed, curve)
```

- `open_book(path)` takes native 0.6 or packed 0.7, checks the document schema
  and supports recognized paired spreads and single-frame
  `letter-collected.1` print units. It rejects linked flows and ambiguous
  layouts. It materializes the document in memory. Use the plan's bounded
  worker design before exposing this to external files or large shared jobs.
- `book.units` and `book.at(page)` retain full units and their page spans.
  Page numbers start at one. Offsets count Unicode scalars with LF between
  blocks. An explicit U+2028 remains in the unit. Inspection includes
  navigation. The score selects only the cited body text.
- `CARDS`, `score(book, name)`, `Voice.synthesize(phones, speed)` and
  `render(book, name, voice)` expose study definitions, performance directions,
  raw acoustic inference and the final in-memory WAV. New cards require
  deliberate word readings, source anchors and listening tests. Do not feed
  Roman spelling to the acoustic API. Use one voice instance per worker.
- `render(book, name)` selects the right voice automatically. For a reusable
  worker, use `ExpressiveVoice` for `expressive` and `cradle`, and
  `Speech.voice.Voice` for the earlier readings. `directions(name)` returns a
  copy of the expressive score. Its knots are one-based symbol indices,
  semitone offsets, energy offsets and duration factors. Each level point
  is milliseconds from the cut and relative dB. The returned raw audio
  includes padding. Check onsets, releases and alignment after any edit.
  The renderer rejects changed symbol or frame sequences before applying
  the saved cuts. The input model file stays unchanged.
- `export(book, name, folder, voice)` and `verify(book, name, folder)`
  create and check study files. `Speech.audit.anthology(parallel, letter)`
  takes two Path objects. `Speech.listening.index(anthology, grammar, folder)`
  takes two open Letter books and verifies the cues for all seven files.
  `python -m Speech.listening $poems $grammar <folder>` writes a new cues.js
  next to a complete set of exported recordings.
- `Speech.comparison.compare(book, folder)` returns the two unaltered
  excerpts and their measurements. It uses the installed Praat bindings.
- In the page, `window.vaySpeech` provides `list()`, `select("expressive")`,
  `play(3)` for the first of the last three calls, `pause()`, `resume()`,
  `seek(seconds)`, `display({hidden: true, repeat: true})`, `cues()` and
  `status()`. Playback cues start at zero. Browsers may require a user action
  before audio playback. There is no listening port.

## Evidence and recovery

The [anthology check](anthology-check.json) compares 14,606 progressive blocks,
all 15,516 Letter unit hashes and 14,154 shared poem, title and date units.
The [rehearsal](rehearsal.json) compares fresh progressive renders against the
installed Letter WAVs. On this computer all seven matched byte for byte.
The expressive daughter study took 4.22 seconds to generate 22.71 seconds of audio
on CPU with the model loaded. This one measurement excludes document import
and startup. It is not a long-book benchmark. Cross-platform bit identity
is untested. The waveforms were auditioned. Matching files cannot certify
their pronunciation. The browser tool blocked file URLs. The player passed
script checks and simulated selection, cue jump and replay tests. Live
browser playback and layout remain unverified.

```powershell
& $python -m unittest -v Speech.test_speech Speech.engine.test_engine Speech.engine.test_ranges Speech.engine.test_controls
& $python -m Speech.engine.rehearsal
& $python -m Speech.rehearse
& $python -m Speech.Performance.check
```

To reinstall the optional rendering tools on Windows x64 with the project's
CPython 3.12 environment, use a fresh Speech/.local/packages directory.
The requirements pin Windows wheel hashes. The existing project supplies
NumPy, SciPy, packaging and document dependencies. Only setup needs network
access. The [model installer](fetch_voice.py) checks a fixed [ONNX revision](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/tree/1939ad2a8e416c0acfeecc08a694d14ef25f2231)
and verifies each asset before use. The model and the extra packages stay in
the ignored Speech/.local directory. Keep that directory private and trusted.

```powershell
& $python -m pip install --only-binary=:all: --no-deps --require-hashes --target Speech/.local/packages -r Speech/requirements-study.txt
& $python -m pip install --only-binary=:all: --no-deps --require-hashes --target Speech/.local/expression -r Speech/requirements-expression.txt
& $python -m Speech.fetch_voice
& $python -m Speech.engine.listener
```

The experiment changes no edition, Workbench setting, Reader cache or
language pin. Preserve the source credits and review permissions before
public distribution or training. No recordings or manuscript text were
submitted to an external synthesis service.
