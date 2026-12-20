# Half for You

[Listen to the song](Half%20for%20You.wav) · [Isolated lead](Half%20for%20You%20-%20Solo.wav) · [Hear the earlier and revised melody](An%20Answer%20in%20D%20-%20Before%20and%20After.wav)

> I can sing the moon into your room,  
> slice it like an apple.  
> Half for me and half for you.

The moon and the apple came from our conversation. The first line keeps the original melody in D. The second climbs back up to the B, then the last line reaches D5 on “me” and comes home to D4 on “you.” All the harmony parts are sung.

The synthesized vocalist on every new part is **Nishiren Gard AI DiffSinger v2.1**, voiced and managed by **Gardanana**. This is a noncommercial study. [The creator's terms](https://github.com/Gardanana/Nishiren-AI-Diffsinger/blob/main/terms-of-service.md) require the voicebank name when publishing and individual approval for commercial use. The terms prohibit feeding the vocals into singing voice converters. Using the audio for machine learning requires the author's approval. Some subject matter is also restricted. Review them before reuse. The bank includes a vocoder fine-tuned from [tigermeat's Potluck Vocoder](https://github.com/mrtigermeat/potluck-vocoder).

## What to listen for

In the comparison the first recording plays in full. The revised solo starts at 8.20 seconds, with the first vowel at 8.74. Both recordings use D4, E4, F♯4, A4, B4, A4, F♯4, E4, D4 with the same beat spacing. The original has layered synthetic harmony. I left the new voice exposed to make the breath, tongue and vowels easy to hear. The comparison tests the overall sound, so it does not isolate the effect of any one technique.

The song starts with a lone voice. Listen for the lower voices entering under “moon,” the swell inside “me” and the three notes carried by one vowel on “you.” The solo file preserves the same vocal performance and gain shaping without harmony or room effects.

## The lessons behind this take

- **Give the beat to the vowel.** [GALA Choruses on diction](https://www.galachoruses.org/resource/diction) suggests beginning the consonant in advance. The score lets the /s/ of “sing” begin 111 milliseconds early. I changed the last part of “your” to an r-colored vowel to make the onset of “room” distinct.
- **Shape a held note.** Manuel García's [*Hints on Singing*, p. 39](https://el-atril.com/partituras/Garcia/Garcia_-_Hints_on_Singing.pdf#page=46) describes *messa di voce*. I adapted that exercise to give “me” a small rise and fall in intensity.
- **Decide when vibrato should arrive.** I used the [transcript of Roger Love's video lesson](https://rogerlove.com/hollywoods-top-coach-advanced-vibrato-techniques/), the description of [Jeff Alani Stanfill's YouTube lesson](https://www.youtube.com/watch?v=Fb-SquuMCEg) and the [transcript excerpt on delayed vibrato in jazz](https://glasp.co/youtube/z-vfwb5XC_A). I could read these sources but could not play the YouTube videos directly. I let the long notes settle before adding vibrato and kept the short passing notes straighter.
- **Sing through the change of pitch.** [Saitou, Goto, Unoki and Akagi](https://www.isca-archive.org/interspeech_2007/saitou07_interspeech.html) and the [Japanese discussion of pitch motion](https://www.jstage.jst.go.jp/article/jjsai/24/2/24_325/_pdf/-char/en#page=4) informed the small dip before a leap, the brief overshoot and the slight variation between sustained notes. I heard a hand-shaped take and a mostly model-shaped take before blending the two pitch contours for the final render.
- **Use a singing model for the vowel and consonant detail.** I followed the [DiffSinger paper](https://arxiv.org/abs/2105.02446), [OpenVPI's implementation](https://github.com/openvpi/DiffSinger), [OpenUtau's model interfaces](https://github.com/openutau/OpenUtau/tree/master/OpenUtau.Core/DiffSinger) and [Gardanana's voice guide](https://github.com/Gardanana/Nishiren-AI-Diffsinger/blob/main/usage-guide.md). The pitch, variance, acoustic and vocoder models run locally from the unmodified archive. The score mixes Standard, Emotional and Soft colors for the lead and Soft and Sweet for the lower voices. No models were trained.

## Checking the result

The three stereo WAV masters are 44.1 kHz, 24-bit PCM. FFmpeg measured both comparison excerpts at −17.0 LUFS integrated. The [waveform checks](Listening%20checks.json) include file hashes, levels, peak readings and 33 note centers across the wordless solo and the lyric lead. The two readings of the first melody count separately.

The check uses periodicity in the finished audio, independently of the requested pitch contour. It samples the inner part of each note, measures the median pitch of the periodic frames and compares it with the equal-tempered target. The median absolute difference was 4 cents. The largest was 24 cents on “for” in “for you,” where the pitch is already moving down. Pitch accuracy alone cannot measure expression, so I also auditioned the individual lines, the comparison and the final mix.

## Repeating the study

From the project root, run the following in PowerShell. These commands overwrite the local renders. Keep any takes you want to compare first.

```powershell
python -B 'Special Projects/An Answer in D/sing.py'
python -B 'Special Projects/An Answer in D/mix.py'
python -B 'Special Projects/An Answer in D/check.py'
```

The score and pronunciation timings are in [sing.py](sing.py). [mix.py](mix.py) sets the balance, stereo positions, room sound and comparison levels. [check.py](check.py) checks the saved audio. Edit the notes, syllables and harmony together for a new lyric. Use a new output folder to keep this edition intact.

This setup uses Python 3.12, NumPy, SciPy, FFmpeg and the project's existing ONNX Runtime. The renderer accepts `--cpu`. The working takes, the original comparison reference and the verified [Nishiren v2.1 archive](https://github.com/Gardanana/Nishiren-AI-Diffsinger/releases/tag/v2.1) live in `.local/singing/`. The archive is kept out of the publication folder. The scripts check its SHA-256 and that of the original reference. The rendered WAVs are the listening masters. New inference runs can vary with runtime, model sampling and hardware.
