# Mountain movements · 25 December 2026

[Compare flight and forest detail](Flight%20comparison.mp4). The first Cycles render is on top and the revised shot is below. Both show the same five seconds at the original frame rate, starting at 1.6 seconds. The crop keeps the landscape at native resolution.

[Compare each painting with its replacement](From%20painting%20to%20Cycles.mp4). The earlier picture is above, with the new scene below at exactly the same song time. [Watch the openings and returns](Title%20flights.mp4) for six seconds of the openings and the first 140 frames of each closing transition and card. The spring card continues for another 7.77 seconds in the full film. Both previews use the lower fields at their original speed without sound. Each card.png is frame 150 of the full film, at 0:05.

## Intro and outro timing

The clock is unchanged from the painted edition. The columns in this table give the length of time at full opacity and the total time visible, including transitions. Values are in seconds, rounded to hundredths from the edit timeline. The film samples that timeline at 30 fps.

| Song | Opening hold | Opening total | Closing starts | Closing hold | Closing total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Marin enif | 16.86 | 18.41 | 2:58.63 | 2.22 | 4.67 |
| Az’mū thiril | 18.47 | 20.02 | 2:13.39 | 2.23 | 4.68 |
| Trembārun plesten’mū | 6.76 | 8.31 | 2:01.26 | 9.99 | 12.44 |

Dissolves run for 1.55 seconds. The first lyric sheet reaches full opacity 0.60 seconds before the vocal. At the end, the title returns after the last voice, then fades to black over the final 0.90 seconds. The ending uses the video clock. The summer and winter recordings leave a little over four seconds of silence at the end of their respective films. The long spring coda includes music.

## Flight and forest revision · 25 December 2026

The first pass changed the wings while its largest bird drifted 16 pixels a second at a constant apparent size. The pine canopies closed into broad triangles, and the uniform spacing between the trees gave the slopes a planted look.

* In `gulls.py`, describe flight in metres with the lens, water level and camera height of the landscape. Position determines scale. Velocity orients the head and tail and turn rate controls bank. The flock passes behind the near shore. Keep a bird on its arc until it clears the image, even if it has passed the centre of the composition. The lower pass comes close enough to reflect on the water. [NatureScot’s flight measurements](https://www.nature.scot/doc/gn-7-guidance-support-offshore-wind-applications-marine-ornithology-collision-risk-modelling1) informed the scale and speed. These are choreographed paths.
* In `flight.py`, depth test the breast, bill, wing surfaces and overlapping primary feathers. Sample the wing joints during the shutter interval. The lower title fields use 30 fps. The original frames overlay each landscape exactly once under the native lettering.
* In the Lakeside study, opening animation starts at Blender frame 1. The return is at frame 651. Jump to frame 151 for the poster pose. These are two separate shots on one timeline. The full film uses the same mesh and flight equations, evaluated for every exposure by Song Engine. The study shows the whole camera without the film’s type and right-side shading. `pack_lakes.py --test` reopens the file, checks the lead bird’s travel and wing deformation in both shots and renders the scene.
* `spruce.py` builds branching whorls and lateral sprays with gaps before instancing the different crowns. Growth and rotation vary within each stand. An early test made the crowns so thin that some trees disappeared. A second attempt produced a dark, continuous band. Patchy clearings and a shorter layer of lakeside saplings give a more legible scale. Retain the secondary branches when the tree covers a few dozen pixels. Review the native crop after encoding.
* Render both lake cameras at 3,840 × 1,272. Average the alpha-weighted foreground and distant passes to film resolution. Use the daylight and shadow sides of the rock to judge the relief, and inspect the reflected silhouette at the shoreline. The foreground pinecones, curved leaves and petal edges are separate geometry. Three sizes of drifting snow have different focus and fall speeds.

Run `python Mountains/check_flight.py` for the [flight paths](Flight%20checks.json). Run `python Mountains/decoded_flight.py` after rendering for [measurements of the finished frames](Decoded%20flights.json). That test compares the decoded image at the predicted wing and body pixels with an independently rendered landscape without birds. It excludes very low contrast positions. Use the film itself to judge whether the flight looks natural.

## Cycles title scenes · 25 December 2026

Open [Summer](Blender/Summer.blend), [Winter](Blender/Winter.blend) or [Spring](Blender/Spring.blend) in Blender 5.3.1. Each file includes packed textures, a lakeside study with reflective water for direct rendering, a terrain scene with a water matte and a close view of the shore. The study lets the artist inspect the entire landscape behind the type. Song Engine handles the final water, motion, colour treatment, type and transitions.

Keep the weight of the mountain and overhanging branches on the left, a pass for the birds and uncluttered space for the native title on the right. The earlier pictures suggested that arrangement. The painted lake repeated its highlights while the branches stayed fixed. A second camera below the lake plane now supplies the correct reflected mountains and trees. The shader reverses the image vertically, displaces it with travelling waves, and changes its colour and glints with viewing angle. The reflected trees meet their roots at the shoreline. No part of the illustration is used in the new cards.

The mountains and wooded slopes are separate meshes. Cycles shades stone using height, slope and a tilted band of strata. Snow follows the ledges. The new forests have 44,858, 43,659 and 44,759 conifers respectively, plus smaller saplings. Close to the camera, summer has a gnarled pine and yellow flowers, winter has laden boughs, and spring has apple blossom. Seven positions of each bent branch provide motion at the tips with a firm base. In `flight.py` the wrists and primary feathers follow the shoulder at different phases. Each bird banks and glides on its own schedule. The flock returns in the other direction with a different wind and ripple phase. The native lettering is drawn separately at final size and composed once before the dissolve.

### Rebuilding the landscape

The ordinary player and video build use the rendered passes in `Lakes`. To rebuild the models use the following inputs. [Source hashes](Blender/Sources.json) identify the originals.

* Put Mapzen [Skadi elevation tiles](https://registry.opendata.aws/terrain-tiles/) N48W114, N45E007, N46E007 and N43W111 in `.local/Mountains-25/real` as compressed HGT files. The summer, winter and spring title views draw on Glacier, the Matterhorn region and the Tetons respectively. The near shores, water level, scale of the slopes and local rock relief are artistic choices. See the [terrain source attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). SRTM data courtesy of the U.S. Geological Survey.
* Use the 2K diffuse and displacement JPEGs from [Rock Face](https://polyhaven.com/a/rock_face), [Cliff Side](https://polyhaven.com/a/cliff_side) [Pine Bark](https://polyhaven.com/a/pine_bark), [Rock 06](https://polyhaven.com/a/rock_06), [Forest Ground](https://polyhaven.com/a/forrest_ground_01), [Rocky Terrain](https://polyhaven.com/a/rocky_terrain) and [Mossy Rock](https://polyhaven.com/a/mossy_rock). Use 4K HDR skies from [Rocky Ridge](https://polyhaven.com/a/rocky_ridge_puresky), [Kloofendal](https://polyhaven.com/a/kloofendal_28d_misty) and [Kloppenheim](https://polyhaven.com/a/kloppenheim_01_puresky). Put these [Poly Haven CC0 assets](https://polyhaven.com/license) in `.local/Mountains-25/cg/assets` with their original filenames.

* Put [Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01) in `.local/Mountains-25/cg/stones` with its 2K glTF, binary and textures subfolder.

Run from Song Engine with Blender and FFmpeg on the path. The animation renderer uses Numba for the software rasterizer and snowfall. Save any independent work on the three Blender studies under new names before repacking them.

```powershell
python Mountains/lakes.py
foreach ($season in 0,1,2) {
    foreach ($pass in 'clay','full','forefull') {
        blender -b --factory-startup --python-exit-code 1 -P Mountains/scene.py -- $season $pass
        if ($LASTEXITCODE) { throw "Could not render $season $pass" }
    }
}
python Mountains/lakes.py --collect
blender -b --factory-startup --python-exit-code 1 -P Mountains/pack_lakes.py -- --test
python Mountains/build.py proof
```

Compare the front clay view, oblique view, clean render and composited proof. The paired MoGe-2 check of a 1,050 × 436 crop put the shoreline in front of the middle slopes and the slopes in front of the summit in every clay and textured view. These estimates only establish order within each picture. The [card checks](Card%20checks.json) include each model hash, render hashes, timing, motion samples and comparisons against the previous films. `check_titles.py` uses the originals saved under `.local/Mountains-25/before-flight` and the staged new masters. The engine checked 112 audio windows and 12,648 highlight positions. The AAC packets, timing sheets, durations and frame counts matched. The full player check covered 13 performances and 156 offline assets. Use `python Mountains/preview.py --compare --flight` with the local originals to repeat the visual comparison.

## From the soundtrack to the lake

The source is the selected MP3 in `../mp3s`. The numbered timing sheets count distinct submitted readings from zero, in order of occurrence. After a slash the digits select which words survive and how often they repeat. A new paragraph turns the page. See [Listening notes](Listening%20notes.md) for the editorial choices.

Use the manifests in `Performances` with `song_engine.py build` to render a standalone edition. To repeat the listening and production work from the Song Engine directory with the source projects available, run

```powershell
python Mountains/analyse.py
python Mountains/build.py proof
python Mountains/build.py release
python Mountains/install.py
python song_engine.py catalog
```

The production scripts stage the films in the local cache and refuse to install over a different release. The analysis step uses the takes list in *Across the Sound* and the local voice separator in *Three Suno recordings*. The stereo source drives the song clock. Each release receipt includes comparisons with the mix, highlight checks and page timings.

## Revised range geometry

The [moving comparison](Range%20preview.mp4) samples six seconds of the three installed trackers at 1:50, 0:47 and 1:12 respectively. The first design used maxima in the audio to set the skyline. The resulting small peaks and spiky forest repeated across the frame. Keep the terrain and sound on separate layers. In `ranges.py`, use the fixed ridge as the silhouette. In `alpine.cu`, draw a translucent, symmetric trace near the shore from each time bin’s peak and RMS. Keep it out of the reflection pass. The lighter center and tapered tips help the trace survive video compression without turning it into an opaque band.

The ridge heights use [Mapzen terrain tiles](https://registry.opendata.aws/terrain-tiles/) from the [Skadi source](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). Elevation data courtesy of the U.S. Geological Survey. The views are interpretations with fitted vertical scales, synthetic lake levels and seasonal textures. For an ordinary build the committed `ridges.json` and `ranges.png` are sufficient.

To reproduce the projection, place [N48W114](https://s3.amazonaws.com/elevation-tiles-prod/skadi/N48/N48W114.hgt.gz), [N63W152](https://s3.amazonaws.com/elevation-tiles-prod/skadi/N63/N63W152.hgt.gz), [N63W151](https://s3.amazonaws.com/elevation-tiles-prod/skadi/N63/N63W151.hgt.gz) and [N43W111](https://s3.amazonaws.com/elevation-tiles-prod/skadi/N43/N43W111.hgt.gz) in `.local/Mountains-25/real` under the repository root, retaining the .hgt.gz extensions. Run `python Mountains/elevations.py` from Song Engine. It samples 421 sections from front to back, changes the vertical datum and projects 1,889 vertices across each span. Blender 5.3 runs `landforms.py` to render front and oblique views. The three front renders stacked vertically guided the generated texture atlas. The renderer anchors texture coordinates at the ridge and shore, letting small offsets at the crest decay before they reach the foothills.

The paired MoGe-2 probes on 520 × 202 summit crops placed the foreground before the middle slopes and those before the peak in all six views. The subpixel residual in the [review](Review.json) compares rasterized terrain coverage with the projected mesh before encoding. It measures registration only. `check_ridges.py` also compares the audio packet hashes, transcript bytes, frame counts and sampled decoded regions with the first edition preserved in the local cache.

The GPU samples the sky and ridges again below the shore in reverse vertical order. In `alpine.cu` apply displacement only to that reflected view. Moving the sonogram with the waves would make a sustained pitch wobble. For spring, sample the drifting cloud field at the moving disc to dim the rays and the reflected light together. For winter, spread three layers of falling snow across the whole plot independently of the sun.

## Previous illustrated edition

`plan.py` builds the three stacked orthographic fields in Blender 5.3. The front and oblique views establish the skyline, foreground and title space. The front render guided the [paintings](panoramas.png). `plates.py` registers the three summit landmarks and puts the shoreline at row 460 of the 636-pixel title field. The backgrounds stay still during flight. Each bird has a separate trajectory, bank, glide and wingbeat with a delayed wrist and wingtip.

[Review data](Review.json) includes the paired MoGe-2 depth probes. Use them only to compare near and far order within a view. The plain lake in the layout gave no valid estimate. All three finished views place open water in front of the trees and trees in front of the main peak.

* Examined bird silhouettes at 0.1-second intervals from 3.0 to 3.7 seconds into each opening and coda. The silhouettes change shape through both strokes and glides.
* Compared decoded frames at 3 and 3.2 seconds in a 54-pixel band of mountain slopes. Across twelve equal horizontal sections of the revised plot, every winter section had at least 25 pixels brighten by more than 48 levels. The same test found zero in summer and spring. This checks distributed snow movement in the sampled interval.
* Checked fourteen spring positions. Cloud softens the light at 0:26 and 1:36. Openings around 0:47 and 1:06 illuminate the slopes and lake together.
* The three films passed 112 audio comparisons at 12 kHz and 12,648 highlight checks. The first full lyric page was ready 0.6 seconds before the first vocal in each. Tested real browser playback by selecting each new film and clicking “the sail”, “Az’mū” and “Trembārun” respectively. Built the spring standalone project from its saved manifest and verified the resulting player.

## Original painting brief

Create an original detailed cinematic landscape background atlas from the attached Blender layout. One SQUARE canvas of THREE WIDE horizontal panorama paintings stacked directly atop each other, each exactly one third of total height, no gutters at all. Keep precisely three scenes, same cameras, same different mountain silhouettes and exactly same shoreline positions as the reference. Left thirds are focal, right halves quieter. Each gray horizontal strip at bottom of each scene must become the lake with mirror reflections of that scene's mountains and thin horizontal ripples. No birds (will be animated separately), no people, no words, no typographic marks, no watermark, no borders or dividers. All scenes extend entirely to edges. Richly layered, luminous, exquisitely detailed Japanese shin-hanga color woodcuts, little chiseled marks, bold planes of dappled light, crisp ridges and tiny dark individual pine trees, fine gold light. The reference's vertical streaks are graybox placeholders, replace them with natural diagonal climbing rocky crags with bright sunlit edges and receding atmospheric hills.
TOP THIRD scene is high summer in an alpine lake. Cloudless transparent azure sky fading to pale butter light. Sunlit ochre rocky twin summit and lush verdant emerald and blue pine forest. Turquoise water. Overhanging windswept pine at far left, a few golden wildflowers at bottom left. NO snow or clouds.
MIDDLE THIRD scene: Winter. Towering sharp white snow capped peak at left quarter. Soft pale apricot glow filtering through layers of luminous overcast clouds, a hushed snowy world of periwinkle shadows, white draped evergreen boughs bearing snow on left edge, receding blue forest. Dark blue open lake, mirror reflections with white snowy rocks at bottom left. No falling snow dots as those will be animated.
BOTTOM THIRD scene: Early spring. Twin triangular peaks with streaks of melting snow above a jade green valley, broken golden cream clouds with soft shafts of sunlight reaching through into mist from upper left, bright peach and clear blue sky. Gorgeous pink and white apple blossom branches coming in from lower left edge as a frame. Soft luminous green and peach reflections on lake. Strong design and atmospheric depth. Make all three paintings equally tall and full bleed.
