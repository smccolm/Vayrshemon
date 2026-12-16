# Song Engine  ·  Palila fāwe

Reviewed 15 December 2026 in Whitehorse.

The working timeline stays in seconds of original sound. The MP4 images continue after the audio ends so the final held vowel in I can decay completely before the coda. The time display and sun stop at the recording length. The reflected water continues to move during the hold.

Both videos use a separate four-column layout for every lyric section. Compose the entire line on a common typographic baseline, including the Thimfora descenders. Keep the highlight's placement fixed through changes in letter height. Hold the bottom lyric above the transport bar. The previous version inserted three interior cutaways in I and four in II. The revised version has none. It crossfades each outgoing line only after release and prepares the next row before the first attack. The section jump and the clickable area of an incoming line can change at different times. Test both.

The moving sun and the small amber notch below it use the same left-to-right time mapping as the sound. Each horizontal pixel retains the corresponding peak and RMS measurements. The log sonogram uses the original scalar palette index before coloring. The CUDA shader applies a moving field of scattered light, angular ray noise and depth-dependent surface ripples to these measurements. Changes in color during playback indicate illumination. For quantitative readings use the underlying measurements. The horizon art appears at the two ends.

The tracker extends to row 444, immediately above the four headings. The waveform and the 160-pixel sonogram meet at row 226, with the time scale underneath the sonogram at row 386. Keep the section names in the player's navigation and in the transcript. The videos have no section title strip. The chapter positions and word hit areas stay fixed.

The five gulls are drawn in sea.py on every visible frame of the overture and coda. Use the local time of each scene to animate their shoulders, wrists and wingtips. Keep the flocks out of the cached sky so there are no stationary duplicates under the moving silhouettes. Their opacity follows the seascape during the lyric transitions.

## Rebuild locally

Run from the Song Engine directory. The source recordings and acoustic caches are in the Vayrshemon project. The CUDA runtime compiler for the RTX 4090 is loaded from the local imagesorter installation. Set NVRTC_BIN to the corresponding library directory to use another location.

1. Run `python Source/render.py both proof` to inspect stills under the project's .local/palila-audio directory.
2. Run `python Source/render.py both release` to stage dusk-0.mp4 and dusk-1.mp4 in that directory. These operations also regenerate the timing data from the heard transcripts.
3. Run `python Source/verify.py --stage` to compare the sound and all four highlight colors with the staged renders. Copy the two checked files to the active Palila Fāwe I.mp4 and Palila Fāwe II.mp4 paths. Preserve the author's archive.
4. Run `python Source/package.py`, `python Source/verify.py` and `node Source/test_controls.cjs`. The receipts checks-0.json and checks-1.json report the stream details, original audio comparison, checks of the decoded frames, baseline checks and minimum pre-roll. Keep the Scores folder beside the player so the take-specific links resolve.

The 4 min 40 s frame of I is the reference for horizontal alignment. The first title call and the held final voice test both ends of the transition schedule.
