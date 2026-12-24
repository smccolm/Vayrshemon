# Rô’thür · Polaris

Reviewed 23 December 2026. The [playlist](../Play%20Seven.html) plays the [Polaris cut](../../Naraphim%20-%20R%C3%B4%E2%80%99th%C3%BCr.mp4). [Opening.mp4](Opening.mp4) shows the first fourteen seconds, with a short audio fade at the end of the excerpt. [Waveform.png](Waveform.png) is the upper panel from frame 2186. The production machine preserves the first cut, poster and verification report in `Previous/12` outside the published tree.

## Sky and sound

The earlier version used audio peaks as points in a constellation and tethered the moving star to a second marker. The revised waveform carries peak and RMS levels along the horizon. The gold star crosses the horizon with a pool of light on the sonogram. On the last “Where is my north?” it rises toward Polaris.

The ten figures from left to right are Cassiopeia, Cygnus, Lyra, Orion, Gemini, Leo, Corona Borealis, Delphinus, the Big Dipper and the Little Dipper. Each has its own tangent plane, scale and orientation. Their internal proportions follow the stars. Their placement across the screen follows the song. The full strip is an artistic arrangement.

The 74 records in [north.json](../north.json) are indexed by Hipparcos number. Position, magnitude and colour index come from Olaf Frohn’s D3-Celestial [bright stars](https://github.com/ofrohn/d3-celestial/blob/master/data/stars.6.json) and the figure references come from its [constellation lines](https://github.com/ofrohn/d3-celestial/blob/master/data/constellations.lines.json). See the [licence](../D3-Celestial-LICENSE.txt). Rendering uses the compact local file offline. To reproduce that file, save the two inputs under `.local/Seven-20261223/12/Pole/` as `stars.json` and `figures.json`, then run `python sky_catalog.py` from Seven.

| Input | SHA-256 |
| --- | --- |
| stars.json | 0297b8fa3adfbce1dc26566f61c4abcc1df4f29c6a28729ca06b56d1c6d25602 |
| figures.json | 294f66bef5d5cf50b1e17f16d2efa1d97a15131612c68dd935adef6e7373e13c |

## Opening and playback

The opening fade finished 0.60 seconds before the first attack. The lyric scene became current 0.50 seconds before it. Keep the completed lyric page visible until that switch. For Rô’thür this removed a return to the compass card on frames 278 through 280 at 30 fps, counting from zero.

On the production machine with the first cut present, `python check_north.py render` stages the revised film and compares it with the original using the prepared audio analyses. Without `render` it tests the staged copy. [Opening check.json](Opening%20check.json) records every frame from 7 to 10.5 seconds, the identical AAC stream hash and the seven rendered scene changes. The other six films subsequently received [the same fade repair](../Listening%20notes.md#opening-fades). The [film report](../Performances/12/check.json) covers all 129 cues and 5,112 highlight checks. The local browser player decoded all seven titles at 1920 × 1080 and sought to their middle cues and endings.
