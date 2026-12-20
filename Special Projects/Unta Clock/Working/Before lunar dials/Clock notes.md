# Unta clock studies

Reviewed 17 December 2026. The four designs explore ways of showing a day of 4,2000 in base twelve. The divisions and colors are proposals. The clocks use local civil time with an ordinary second. Midnight starts the count at zero. The sun and moon denote the fixed halves 06:00 to 18:00 and 18:00 to 06:00. They do not predict sunrise or moon phase.

The comparison shows 10:07:47, or 36,467 ordinary seconds from midnight. Its Unta reading is 1,912B in the interchange notation of tools/unta_language.py. B represents eleven. The 12 digits come from the 0 through 9, À and Á slots of data/runtime-fonts/Thimfora_79.ttf. The upright grouping triangle is the period glyph. The title uses the four shapes in the heading of Inputs/Origins_3_Unta_2.jpg, with spacing taken from that image.

The Regulator decomposes 86,400 as 50 × 12 × 12 × 12 in ordinary decimal arithmetic. The fan advances one position every 1,728 seconds and represents a pair of base-twelve digits from 00 to 41. Its outer sectors separate groups of twelve plus a final pair. The three smaller dials advance every 144 seconds, 12 seconds and second respectively. The central window reads the whole count, grouped after the leading digit. At the end of the day 4,1BBB rolls directly to 0,0000.

## Lunar visibility review, 17 December 2026

The author noticed a star inside Meridian’s dark lunar limb. The earlier shape only drew the light. The revised symbol puts an opaque disk in front of the entire sky, then adds the lit crescent between a semicircle and a half-ellipse sharing both tips. This keeps both the stars and the guide arcs behind the Moon. Porcelain uses the same geometry in its night indicator.

Run node lunar-check.cjs after the export. It compares the complete Meridian PNG with a rendering of the Moon alone, omitting two pixels around the antialiased rim. All 43,748 interior pixels were opaque and unchanged when the sky was removed. The measurements are in lunar-check.json.

## Reuse and verification

These are flat vector dials. Their tick spacing, glyphs and rotations are defined in faces.js. Native strokes and interior fills are separate. For a static export, snapshot.js expands glyph references and resolves colors into paths. The standalone gallery works offline. It can save a vector copy of any face at a chosen time.

Run outlines.py with the project Python, followed by node build.cjs, node proof.cjs --export, node sheet.cjs, node check.cjs and the project Python on verify.py. The browser scripts use Playwright and the locally installed Chromium headless shell. Run them in this folder. The tests write their own local previews.

The checks in verification.json cover all 86,400 readings per face, dial rotations, the midnight playback transition, the numeral comparison, the native paths in the four SVG exports, margins and file hashes. All twelve unfilled numeral outlines matched their own chart digit most closely. The maximum nearest-ink distance for the digits was 1.42 chart pixels or less after integer alignment. For the title it was 3 pixels. Expanded SVG exports produced the same Chromium PNG hashes as the referenced originals. Tests apply to the mockups and their displayed time. No physical clock movement has been built.
