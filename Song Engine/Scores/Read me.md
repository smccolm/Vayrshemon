# Palila fāwe  ·  Scores and MIDI

Naraphim  /  Vayrshemon  /  Suno v6-mini

Each take has its own transcription. Start with the full score to see the ensemble, or print the smaller vocal score for rehearsal. The PDF bookmarks give each rehearsal letter, the bar number and its position in the recording.

| Recording | Duration | Bars | Ensemble, A3 | Voices, Letter | Timed words and vocal gestures |
|---|---:|---:|---:|---:|---:|
| [Take I](https://suno.com/song/b8630329-8f89-4cd3-8fcf-22dbd86f17b3) | 5 min 32.80 s | 189 | 20 pages | 7 pages | 277 |
| [Take II](https://suno.com/song/b81c3dae-0162-40c2-9269-f9b3c3a2e786) | 4 min 33.48 s | 155 | 15 pages | 6 pages | 250 |

## Playing the scores

* **Full score.** The seven staves give lead, supporting voices, upper instrumental line, plucked accompaniment, sustained strings, bass and drum kit. Guitar and bass use octave clefs. The descant uses a flute sound in the score MIDI. Assign another treble instrument to taste.
* **Vocal score.** Both vocal staves, words in transliteration, chord symbols, tempo and the same bar numbers. The lower staff carries independent words where voices overlap. Elsewhere it supplies harmony. A 5 after a chord name calls for an open fifth.
* **MusicXML.** Edit the seven parts in a notation program. The LilyPond files in Source preserve the printed layouts. The JSON files give each sixteenth's time in seconds and the original event data before splitting ties for printing.
* **Score MIDI.** Type 1, 960 ticks per quarter. Import the tempo map and put the audio at time zero. This MIDI follows the printed rhythms, including the opening two-quarter measure in I. Its tempo follows the measured beat more closely than the rounded rehearsal markings. Channel 10 is percussion.
* **Performance MIDI.** A second reading with finer instrumental attack timing, more of the doubled notes in the recording, and pitch bends derived from the lead. Use a pitch bend range of two semitones. This version includes more detail and also more separation artifacts. Use the score MIDI for an exact note comparison with the notation.

Take I opens on a D–A figure and settles around G with a frequent natural F. Take II uses a two-flat signature. The three large refrain entrances are at bars 48, 88 and 140 in I, and 41, 75 and 115 in II. Listen for the final *Kinos neksus* in I and *Kino neksus* in II. The music files stop at the end of the original sound. The videos hold the final seascape a little longer.

## Transcription and checks

Reviewed 15 December 2026 in Whitehorse. These are full-length ensemble reductions made from the stereo performances, separated vocal estimates and their complementary backing tracks. Suno's original instrumental parts were unavailable. The inner voices, individual instruments, chord names, dynamics and occasional syllable placements are editorial readings. Very fast ornaments are simplified to sixteenths. The word cues follow the earlier Song Engine listening review.

I ran [Dettato](https://github.com/kobimusic/dettato) 2.0.1 on vocals, backing and the complete mix, then compared the estimates with [Basic Pitch](https://github.com/spotify/basic-pitch) 0.4.0 and the vocal pitch trace. On the held B4 in I from 188.22 to 191.58 seconds, Dettato covered all 30 sampled sixteenths and Basic Pitch gave a mean note activation of 0.81. The opening B-flat 4 in II from 12.67 to 14.29 seconds appeared in just one of 14 sixteenths in the first detector, while the second sustained a mean activation of 0.63. The transcription keeps the held pitch. These measurements compare detectors and do not give a probability that every note is correct.

I auditioned the opening refrain of each take against a simple synthesized reading of the score MIDI. In II the quick title calls needed distinct sixteenths for *Pa-li-la*. The final underlay reserves those attacks and keeps the song's separate word timings.

[GNU LilyPond](https://pypi.org/project/lilypond/2.25.12/) 2.25.12 engraved the PDFs. The editable files passed the [W3C MusicXML 4.0 schema](https://github.com/w3c/musicxml/tree/v4.0/schema). Verification.json records each file's counts. A second pass reassembled ties, checked every bar length and compared all 20,300 note starts, pitches and releases against the score MIDI. It also checked the original lyric inventory, the tempo map, the duration and all note releases. These are file consistency checks. They cannot establish perfect agreement with a mixed recording.
