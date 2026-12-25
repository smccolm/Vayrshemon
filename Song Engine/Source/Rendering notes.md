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

## Collection review, 23 December 2026

Keep rendering choices local to a film. The core renderer owns the clock, pages, rectangles, opening, highlighted voices and output encoding. Seven/film.py supplies a chart, card, page colours and tracker per take. The submitted song text and its style prompt stay separate from the heard words. Use the recording for sung timing. An unplanned sung response can be a vocalise even when the submitted score had words nearby.

The old opening finished the dissolve 0.60 seconds before the voice. The page index changed 0.50 seconds before it. At 30 frames per second the title card returned for three frames. Hold the incoming sheet in that interval. The verifier decodes every frame in the handoff and compares the lyric region with the fully visible page. All ten issued films passed. For repairs, keep a verified copy, join the corrected frames to the original footage at independent keyframes and compare the audio stream, timestamps, frame count and video packets outside the affected groups. For the earlier three films the per-film checks contain the previous hashes, recovered frames and packet comparisons.

Keep a continuous peak and RMS profile when drawing spatial motifs. In [Rô’thür](../Seven/North/Read%20me.md), 74 Hipparcos records from [D3-Celestial](https://github.com/ofrohn/d3-celestial/tree/master/data) give each figure its internal proportions. In Kül, āele the crystal sizes follow local maxima and the six arms share a branching rule. The revised snowflake build from Seven/Ice.json produced identical H.264 and AAC stream hashes to the released film. No film needs an online service during playback.

Run `python Seven/preview.py --catalog` from Song Engine for a temporary loopback test. Open its printed URL. The test mutes playback, selects each song and take, clicks a word near the middle, and waits for the live highlight. The server stops after four minutes. The same command without the flag checks the independent seven-film playlist.

## Tracker review, 24 December 2026

Compare the two versions of each film at 82.7 seconds, then watch through the next few attacks. The recordings, performance ledgers and song times stay fixed. Both renderers compute particle phases directly from song time so that seeking reconstructs the same frame.

- In [Selin, hwōshe](../Seven/tide.py) the upper edge records the peak in each of 1,824 time bins. The lower edge follows RMS. The existing `rain` key selects this treatment. In the first version the bell swung in response to individual attacks, which made the tracker jerk. The revised light travels at a constant height and speed. A 140 ms Gaussian filter smooths the audio envelope that controls its brightness. Interpolate the glow between adjacent columns to keep the motion smooth at 30 fps.
- Reflect the finished skyline around the boundary between rows 225 and 226 of the 1080p film, counting from zero. The windows and their reflections share a single lighting pass. Displace the reflected layer with crossing ripples while leaving each sonogram bin in place. Keep the displacement at zero where the houses meet the water. The quieter version at 82.7 and 160 seconds retains the outlines of the reflected belfries and separates their lamps from the moving path of light. The previous bell cut and renderer are under `Seven/Previous/Before reflected village/09`.
- In [Tē rô’trembārun](../Seven/needle.py) put the needle point at playback time. Let the eye rock behind it, with a metallic bevel, fine thread and a short spray of sparks. Keep the entire drawing above the sonogram. Across 131 evenly spaced times the source pixels outside the moving needle region matched the previous renderer exactly. The region extended 190 pixels left and 64 pixels right of the point in the upper 148 rows.

The local rollback folder is `Seven/Previous/Before water and needle`. The older `opening-repair.json` files describe the original three-frame repairs. Run `python Seven/check_openings.py --installed 09 19` with the local rollback copies to test the current handoffs, audio and timestamps and then verify the historical splices. Use `python song_engine.py check` to verify the current collection without rollback copies.

## Mountain scenes and motion review, 25 December 2026

The [production record](../Mountains/Production.md) gives the six shot lengths, elevation and texture sources, Blender settings and comparison clips. Use the landscape for the skyline and layer the waveform lightly at the foothills. Break up the tree outlines with gaps, fine branch tips and variation in age. Inspect them at the final display size. Keep each wingbeat independent of the bird's path, with glides and banking. View a fixed crop over time to catch flight that stalls against the background.

Run `python song_engine.py check --motion` on the rendering machine. The flight test first projects each trajectory against the frame and checks for gaps or abrupt appearances. It then compares samples of the encoded film to the same scene rendered with and without birds. All 280 measurable lead bird positions passed across the intros and outros. The village test measures reflected lights and tracker motion in the decoded film. These checks read the installed copies and leave the production receipts intact.

The spring standalone build reproduced the original video and audio packet hashes. The [collection review](Collection%20checks.json) includes those hashes and totals from the individual performance checks. Use `python Source/test_browser.py` after changing the player or catalog. It plays each local file and verifies that clicking a word activates its four linked highlights.
