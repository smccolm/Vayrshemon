# Song Engine

[Open the player](Song%20Engine.html) in a browser that plays H.264 and AAC. Use **Choose a song** below the film for twelve songs and thirteen performances. *Palila fāwe* has two takes, scores and separate audio layers. *Rô’nabūor*, the [seven December films](Seven/Play%20Seven.html) and the [three mountain films](Mountains/Listening%20notes.md) share the same four-column player, word seeking, loops and listening drawer. The seven-film playlist still advances automatically. Playback runs locally with no server. A Git checkout needs the actual Git LFS films.

The films keep their original playlist filenames. [Collection checks](Source/Collection%20checks.json) records the 25 December 2026 review of all thirteen performances, the tracker revisions and the standalone spring rebuild. [Listening notes](Seven/Listening%20notes.md) explain the distinctions between written lyrics and sung repeats, echoes and vocalisations.

## Try the same phrase three ways

1. In **Listening notes**, choose **Compare performances** and **Same hook, different floor**. Listen to how much accompaniment disappears in Take II. The player plays the two excerpts in order and stops. Use **Mix** to come back to the complete recording.
2. Open **Lyrics**, search for `fawe` or `sister`, then click a word. **Follow voice** clears the search and returns to the sung row. Shift-click a word to repeat its line. Two voices can light up independently. The submitted spelling appears below the four columns where a line can be matched.
3. Open **Score** and choose bar 48 in I or 41 in II. Shift-click the measure. Switch among **Mix**, **Voices**, **Backing** and **MIDI** without losing the loop. The two visible staves show the singers. The MIDI preview plays all seven written parts. Dots follow the actual beat grid, including the two-beat pickup in I. The chord, lead pitch and bar tempo describe the score.
4. **Files & card** opens the current film, original-size PNG frame, timed four-column sheet, subtitles, audio layers, full and vocal PDFs, MusicXML and both MIDI versions. The native column in the TSV uses the included Thimfora 79 character mapping.

Click anywhere on the water to seek. Use the take buttons to stay on the corresponding word when a shared line and occurrence can be identified. Otherwise the player follows the passage or the nearest common continuation. The presentations have different lengths and repetitions.

| Keys | Action |
|---|---|
| Space, left, right | Play or pause, back or forward five seconds |
| 1, 2 | Switch take |
| M, T, S | Film, lyrics, score |
| V, B, R | Toggle voices, backing, synthesized score |
| L, F | Loop, full screen |

The recording is the reference. UVR estimates the voices. Subtraction gives the complementary backing. The seven-part score is a transcription by ear and by instrument analysis. Its MIDI preview uses synthesized tones. The performance MIDI preserves extra attacks and bends. [Score methods and detector comparisons](Scores/Read%20me.md) and [the listening record](Listening%20record.md) document the decisions.

## Produce an edition

Run these commands from this folder with normal Python assertions enabled. Playback has no Python dependency.

```powershell
python song_engine.py check
python song_engine.py catalog
python song_engine.py refresh
python song_engine.py build Song.json --output "../.local/Palila proof"
python song_engine.py pack "../.local/Palila offline.zip"
```

- **check** verifies the approved film hashes, decoded card pixels, duration, layers, cue data, full score coverage and local links. On this master it runs the Node control tests. Use `python Source/verify.py` for a fresh decode of the two master films. The browser test in `Source/test_browser.py` uses Chrome in a temporary profile and Python websocket-client.
- **check --motion** also measures the birds in the six installed mountain shots, the village lights and their reflections, and the star's movement. It checks the packed Blender files and all 27 landscape passes. Run it on the Windows rendering machine with CUDA, NVRTC and Numba. It needs neither rollback copies nor a render cache. For a browser test of every local film, run `python Source/test_browser.py` with Chrome and websocket-client installed.
- **catalog** regenerates the main song selector from the approved transcripts, submitted lyrics, style prompts and timed sheets. It checks the main player and the separate seven-film playlist.
- **refresh** rebuilds the offline indexes, notation images, audition audio, subtitles, sheets and generated cards from the existing edition. Use it when changing the player or supporting material. Changing sung content or layout requires rendering a new film.
- **build** renders into a fresh directory. It measures the stereo mix, builds the tracker and lyric frames, checks decoded audio and highlights, and assembles a self-contained player. The output appears after validation. Add `--separate` to derive both audio layers when neither is supplied. It reuses the existing local UVR model. Without layers, the player offers only the available audio choices.
- **pack** takes the verified playback assets only. Add `--folder "path to edition"` for another build. Extract the ZIP together before opening the HTML. The repository player includes all thirteen films. A standalone build carries only its own takes. Production sources, caches and archives stay outside the listening copy.

Rendering uses the local Windows fonts, Thimfora 79, FFmpeg and FFprobe, CUDA 12 NVRTC and NVENC, Python with NumPy, SciPy, fontTools, Pillow and OpenCV. This installation uses the RTX 4090. Set `NVRTC_BIN` if the compiler libraries move. Score following uses PyMuPDF with the prepared LilyPond vocal layout. MIDI audition uses mido from the score environment. [Rendering notes](Source/Rendering%20notes.md) cover the original pair and shader geometry.

## Choosing a movement

Set `movement` on the take. The visual follows the actual recording, so different takes retain different clocks. The [snowflake example](Seven/Ice.json) builds from the reviewed *Kül, āele* recording and word times.

```powershell
python song_engine.py build Seven/Ice.json --output "../.local/Ice proof"
```

| Movement | What the listener sees |
|---|---|
| `sunset` (default) | Sun, water, moving reflections and gulls. Choose palette 0 or 1. |
| `stars` | Ten projected star figures above a measured horizon. The free star rises to Polaris. |
| `loom` | A threaded sailmaker’s needle catches the light as each stitch enters the weave. |
| `snow` | Six-fold crystals branch from peaks in the audio. Light passes through the tips. |
| `honey` | Gold curves and a honeycomb spectrum. |
| `echo` | Left and right channel envelopes face each other across the spectrum. |
| `rain` | A star glides over a village beneath the waveform. Windows light as it passes and their reflections ripple across the sonogram. |
| `reeds` | Tuned pipes light along the time axis. |
| `summer` | *Marin enif*. Clear sky, rock faces lit by the moving sun and a turquoise lake. |
| `winter` | *Az’mū thiril*. Snow across the entire range, blue shadows and a sun veiled by cloud. |
| `spring` | *Trembārun plesten’mū*. Snow in the Teton gullies and shafts of light through breaks in drifting clouds. |

The [three mountain movements](Mountains/Range%20preview.mp4) use real elevation profiles with a faint waveform across the foothills. The sun moves with the music. The lake carries both the reflected landscape and the log-frequency sonogram. The [title cards and codas](Mountains/Title%20flights.mp4) use textured Blender landscapes with wind in the branches, [gulls in flight](Mountains/Flight%20comparison.mp4) and rippling lake reflections. Rendering the mountain cards uses Numba for the animated meshes and falling snow. The [production notes](Mountains/Production.md) include all three editable scenes, timings and a [comparison with the earlier paintings](Mountains/From%20painting%20to%20Cycles.mp4). Try `python song_engine.py build Mountains/Performances/19/Song.json --output "../.local/Spring proof"` for a standalone edition.

The custom lunar presentation for [My Sky](My%20Sky/Listening%20notes.md) has its own production script. See [Rendering notes](Source/Rendering%20notes.md) for the opening regression and visual tests.

## A new song

[Song.json](Song.json) is the working example. Paths in the manifest are relative to its own directory. For a new song, put a manifest, audio and reviewed transcript together in a separate folder. Pass that manifest to **build**. Each take gets its own row times. There is no need to copy the renderer or edit the HTML.

```json
{
  "artist": "Naraphim",
  "title": "Palila fāwe",
  "scriptTitle": "Palila fÅwe",
  "subtitle": "Give the setting star a sister",
  "language": "Vayrshemon",
  "fileTitle": "Palila Fāwe",
  "takes": [
    {"id": "I", "audio": "mix.wav", "transcript": "heard.json", "palette": 0}
  ]
}
```

Use the script font’s character mapping for `scriptTitle` and column one. A short example of `heard.json` follows. The times illustrate the format. Provide a complete transcript of the new performance for publication.

```json
{
  "pages": [{"name": "Give her a sister", "rows": [0]}],
  "rows": [{
    "key": "18",
    "words": [
      {"a": 4.0, "b": 4.8, "cols": ["Palila", "Palila", "sister", "a sister!"], "order": 1},
      {"a": 4.8, "b": 6.0, "cols": ["fÅwe.", "fāwe.", "give (imp.)", "Give her"], "order": 0}
    ]
  }]
}
```

- Each word has start and release seconds, four display segments and an English position. Use `shared` for a repeated segment that spans consecutive sung units, such as `[2,3]` for shared gloss and English. Mark a vowel or hum with `kind` set to `sound`. A contextually resolved reading uses `kind` set to `likely`, a `nearest` form, editorial `confidence` above 50 and a `why` note. Only the performance appears on the film.
- Group one to six rows per page in chronological order, keeping simultaneous voices on the same page. The renderer allows two overlapping lines. Allow time for each outgoing row to release and the incoming row to fade up. It checks the measured row overlap. [Take I](Source/0.json) and [Take II](Source/1.json) include the computed boxes and scene timing, which the builder recalculates.
- A matching row `key` connects takes. Numeric keys index the nonblank, non-heading lines of the optional submitted `source` from one. Repetitions can reuse a key. Keep separate files for `canonical`, `source`, `style` and any returned embedded lyrics. [Listening.json](Source/Listening.json) shows the optional timed lessons, idioms, guided comparisons and passage notes.
- The palette can be 0 or 1. Optional `outro` is the release in seconds after all vocals. Optional `cardFrame` selects a zero-based 30 fps intro frame. A take that begins on the voice can start on the four columns and use frame zero. Optional `voices` and `backing` are time-aligned full-length MP3s.
- For score following, provide the matching `score` JSON grid, `systems` PDF in the layout produced by [systems.py](Scores/Source/systems.py), and `edition` path stem for PDF, vocal PDF, MIDI, performance MIDI and MusicXML. Set `rehearsal` to true for a synthesized preview using the established seven channels. The project’s score tools and listening ledger remain available for preparing and reviewing those inputs.

## Where the approach came from

Reviewed 16 December 2026 in Whitehorse. The [three recording study](../Special%20Projects/Three%20Suno%20recordings/Listening%20guide.html) supplies the voice, choir and pickup examples. The [two-take study](../Special%20Projects/Palila%20fawe/Listening%20study/Listening%20notes.md) connects the seven idioms, written prompts and actual performance. Use the player’s **Songwriting lessons** to hear the examples. The [original ledger](../Special%20Projects/Palila%20fawe/Song%20ledger.json) preserves the written forms. [Take I checks](Source/checks-0.json) and [Take II checks](Source/checks-1.json) document the released films. The [16 December integration checks](Source/Integration%20checks.json) record the matching render hashes, browser tests and 106 offline files.
