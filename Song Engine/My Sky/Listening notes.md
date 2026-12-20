# Rô’nabūor · My Sky
Naraphim · Recorded performance review and film verification · 17 December 2026

[Play the film and jump to any sung line](Play%20My%20Sky.html) · [Timed comparison with the submitted words](Timed%20lyrics.tsv) · [Film checks](Film%20checks.json)

## Listening

The seed hears a storm from inside a pocket. It reaches dry land and still hears thunder. The heartbeat answers the question. The return of the opening words when the hand opens is the reason to hold the last page through the vocal decay.

The stereo MP3 beside this folder supplies the soundtrack and clock. The submitted singing sheet is in Special Projects/Beyond Ragume/02. Compare its 33 lines with the 42 entries in the timed sheet. The additions include sung repeats, echoes and separate vowel sounds. I checked the full mix and used slower listening, attack markers and an estimated vocal track to distinguish the parts. The estimated track can lose consonants or pick up instruments. Confidence in [Performance.json](Performance.json) records editorial judgments about the closest words. The four displayed columns follow the performance, with the meaning inferred from context where needed.

| Time | Reading |
| --- | --- |
| 0:07.31 | I hear a breathy Hô in the position of Rô, the speaker’s “I”. The initial consonant is uncertain. |
| 0:40.24 | Ambūorson has a compressed onset. Compare the longer thunder word at 1:30.81. |
| 0:53.96 and 1:52.15 | Both refrains add an “Oh” and return to the opening three lines before “Carry me”. The repeat entries are at 1:01.19 and 1:59.36. |
| 1:19.12 and 2:17.31 | I hear showya, then the shorter shuya, for the verb “sleep”. |
| 1:25.64 | The short ütsen fits the wind behind the hills. The submitted word is hüthin. |
| 1:35.39 | Kin… in… n… recedes into the question about the heartbeat. Treat these as echoes of “here”. |
| 1:43.74–1:52.15 | Ai nel’sevar carries into the high refrain. I cannot distinguish a separate Rô’nabūorson (“My thunder”) here, so the film leaves out submitted line 24. |
| 2:27.31 | The whispered question starts while “You open your hand” is still sounding. The two highlights overlap for about half a second. The end of ojzhoi? is uncertain. The vocalise that follows has its own entry. |
| 2:32.17–2:37.62 | The last Rô’nabūor trails off. The text remains visible until the transition to the card. |

## Film

Both Palila Fāwe films supplied the reference for the sailing scene, typography, four columns, sound display and timing. In this edition the lower title animation uses the same local frame clock at both ends, starting at 0:00 and 2:47.10. All 155 pairs of title frames matched before compression. The moon, waveform, spectrum and elapsed time above the card follow the recording continuously. Mean absolute difference across the decoded card region was 0.334 on a 0–255 scale.

Lunar texture from [NASA’s CGI Moon Kit](https://science.nasa.gov/svs/cgi-moon-kit/) · NASA Goddard Space Flight Center, Arizona State University and Ernie Wright. [LROC color map](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/lroc_color_2k.jpg). The renderer checks the map’s hash and projects it onto the visible lunar hemisphere.

## Reuse and verification

- The local listening estimate uses UVR-MDX-NET-Voc_FT.onnx through Special Projects/Three Suno recordings/isolate.py. The model digest starts with 534b2070fcc7. The rendered film uses the full 48 kHz stereo mix. The pulse is about 132 BPM. Locate entries by ear against the MP3 before quantizing anything.
- Python 3.12.7 and FFmpeg build 4047b887fc. The scripts use Song Engine/Source and the local GPU libraries. For a fresh build, run prepare.py, nocturne.py release, verify_film.py and publish.py in that order. Use a fresh staging location in prepare.py and publish.py for any revision, and preserve the current master and checks. Staging for this edition was .local/MySky.
- The comparison with the MP3 found no lag in 44 decoded windows at 12 kHz. All 5,508 column checks passed across 119 cues. All native tokens read back as the displayed transliteration after normalizing the ellipsis. These tests verify the encoded result against the listening decisions.
- The browser played the H.264 master, followed the sung text and sought to the heartbeat, closing card and opening lyric. On retest the entire video stayed in view after selecting a line or chapter at 1280 × 720.
