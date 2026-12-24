# Seven performances

Naraphim · 23 December 2026

[Play all seven films](Play%20Seven.html). Pick a performance, search either the transliteration or English, and click a line to hear its entrance. Accents are optional in search. The waveform and sonogram share a time axis. The smaller moving bars below the words follow five frequency bands. Green and amber distinguish concurrent lines.

The seven MP4 files sit one folder above this page. The player works locally with H.264 and AAC support. Each song also has an original-size PNG frame, a timed table, and WebVTT subtitles. The first column of the table uses the [Thimfora 79 character mapping](../Performances/Thimfora_79.ttf).

## Opening fades

On 23 December 2026 the shared renderer began holding the completed lyric sheet until the first scene change. The old transition returned to the title card for three frames. The six repairs after Rô’thür retain all six audio streams byte for byte. Each video returns to its original compressed stream by the next keyframe. Kül, āele uses the snowflake waveform and its matching poster. The [Polaris cut](North/Read%20me.md) also plays under the original Rô’thür filename.

The local production machine keeps the pre-repair copies in `Previous/Before fade repair`. These copies stay outside the release. Each performance folder contains `opening-repair.json` and `check.json`. Together they cover the frames around each transition, the compressed video changes, the audio hashes and all 30,340 highlight checks across 639 cues. The browser player decoded and sought through all seven tracks. On the production machine, run `python check_openings.py --installed` from Seven to repeat the six comparisons. The main player’s `check` command tests all released openings without those copies.

## Hearing the performances

The filenames and lengths identify the recordings against the source links, take IDs and audio hashes in the seven performance records. The selected recording of *Kül, āele* is B. The other six match A. Movie timing comes from the supplied MP3s. Each numbered folder contains both the submitted score and the reading used for the film. The notes below give listening judgments. High confidence means I heard the same word clearly in the mix and isolated voice or across repeated phrases. Medium means the context supports a reading despite some changed sounds. Low means the sounds are useful for following the voice but individual syllables remain uncertain.

| Movement and timed sheet | Listening evidence |
|---|---|
| 1 · [Rô’thür](Performances/12/lyrics.tsv) · Answering Stars | The ship turns twice at 0:46. The choir returns to the north question at 2:38, 2:59, 3:06 and 3:13. High confidence. I hear no distinct final *Kin*. The responses at 1:07 and 1:14 sound closest to *būorvel* on both passes. Medium confidence. The opening syllables around 0:29 have low confidence. |
| 2 · [Tē rô’trembārun](Performances/19/lyrics.tsv) · The Loom | The choir jumps back to the hands refrain and repeats the sail question at 1:38 and 1:41. The second possessive sounds closer to *zi* than *rô*. Medium confidence. The clipped *tē rô* fragments around 1:05 are grouped under the refrain. At 2:42 the words become difficult to separate from the string sound. The cloth reading has medium confidence, the final vowel divisions low. |
| 3 · [Kül, āele](Performances/15/lyrics.tsv) · The Ice Break | Four calls to open in the first rapid phrase at 0:31, recurring around 0:38, 1:12 and 1:19. High confidence. At 2:13 and 2:19 I hear clipped forms of *Rãnth nel rô lilowya*. Medium confidence. The high response after 2:22 is transcribed as vocalise with low syllable confidence. |
| 5 · [Rô’yelfal](Performances/10/lyrics.tsv) · Wild Honey | The short answers around 1:00 and the three cycles of tasting honey from 1:38 are clear. A final whispered *rô’yelfal* arrives around 2:47 after a pause. High confidence. The repeating high lead at 1:20 blends with the instruments. I only marked distinct vowel entrances there. |
| 6 · [Rô’swif](Performances/16/lyrics.tsv) · Echo Gorge | The question stretches *kãnib* with extra sounds in the first chase and the drop. I kept the sense “where” and wrote the audible extensions in both script columns. Medium confidence in the exact consonants. The choir continues against the higher voice near 1:52. The last whispered reply *Hüthin nel* is clear. |
| 8 · [Selin, hwōshe](Performances/09/lyrics.tsv) · Rain on Bronze | The fast rolling passage at 0:17–0:30 and the intervening syllables around 1:47 are grouped by sound. Low confidence in individual consonants and subdivisions. I hear an open vowel at 2:03, without a clear initial consonant for the written *Mav*. The late answer at 3:13 is clear. |
| 9 · [Merjong ni merjong](Performances/20/lyrics.tsv) · The Reed Choir | The door response repeats at 1:58, 2:02 and 2:05. High confidence. The foreground vowel and the returning question overlap from 2:32. Medium confidence in the quieter part. The final whispered *goryems* begins near 3:01.5. The intervening sounds at 1:07 have low syllable confidence. |

## Production and checks

I listened through the complete mixes, then compared difficult passages against the estimated UVR voice at normal and reduced speeds. Repeated phrases helped place word boundaries. Fast ornaments are grouped into singable gestures. Timings are editorial estimates, especially where vowels run together. In each performance folder, `performance.json` contains the word times, column order and highlight rectangles. The numbered text files store row keys, attack times and a final release in seconds. A slash selects individual words from a row using zero-based positions. An empty line advances the page.

The seven full films run 21 minutes 58 seconds including the closing fades. The tests cover 306 lines and 768 word or vocal cues. Decoding the final H.264 files yielded 35,452 sampled highlight checks in four columns with no missing highlights. The 329 audio windows had zero measured lag at 12 kHz against the original mixes. The smallest normalized correlation was 0.9994. These checks test synchronization against the timed reading. They cannot establish the words sung.

A muted browser run decoded all seven at 1920 × 1080, jumped to a middle line in each and advanced through the playlist. In *Kül, āele*, searching for “ice” returned ten lines. Selecting the first 0:31 chorus and clicking the sonogram near 1:55 both moved the film to the intended passage.

The renderer uses the existing Song Engine four-column typesetting, early row fades, NVENC muxer and [stream verifier](../Source/verify.py). The new [movements](movements.py) use measured audio, including separate stereo envelopes for Echo Gorge. The log spectrum runs from 45 Hz to 16 kHz. The original artist and title appear in the same face. The cards are frames decoded directly from the intros.

The build used FFmpeg 2024-11-06-git-4047b887fc, NumPy 1.26.4, SciPy 1.13.1, OpenCV 4.11.0 and Pillow 10.4.0. The [voice separator](../../Special%20Projects/Three%20Suno%20recordings/isolate.py) checks UVR-MDX-NET-Voc_FT before inference. Thimfora 79 SHA-256 is `a9bb4075285df9acf2bf75c08446d44cfd83b29f6940937671cc07bd68f9f6cc`.

Run the following from this folder in the production environment. Staged audio and film data live under `.local/Seven-20261223` in the repository. The numbered readings and submitted scores are included here. `session.py` measures the mix locally. Add `--layers` only for a new listening review using the separate UVR model. `install.py` is for an empty destination or identical masters. Keep the issued copies when checking a new encode.

```powershell
python -B -X utf8 session.py
python -B -X utf8 film.py proof
python -B -X utf8 film.py release
python -B -X utf8 check.py
python -B -X utf8 ../song_engine.py check
```
