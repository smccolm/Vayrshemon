# Vayrshemon book fonts

## In use from 19 December 2026

Reader and Workbench now share [one resolver](../vayrshemon/book_fonts.py). Exact file hashes take priority. If the older Times file has disappeared, both applications can use the supported later revision. When neither revision is available, they can use Vayrshemon Companion. A missing Malgun Gothic maps to Vayrshemon Source Signs where needed. The resolver can omit unreferenced test, Transliteration 5 and Malgun declarations. A wrong file selected by the user, an unknown missing identity or a damaged bundle still fails validation.

**Compatibility view** is a review copy. Its tooltip identifies the changes. Workbench keeps the source protected through save and recovery. **File → Reopen with original fonts** checks explicitly selected files against the recorded identities. **Save as new edition** writes a distinct document with a new preview. **File → Open verified print PDF** in either application checks the native and PDF hashes against a neighboring `edition-manifest.json`. Without a matching pair the command reports that verification failed.

### New books

1. Run `python -m tools.verify_runtime_fonts` after installing the pinned dependencies. The [bundle](../data/book-fonts/README.md) and [specimen](research/book-font-specimen.png) describe the designs and original sources. Keep the approved native, transliteration, numeral and title treatments.
2. Use `book_fonts.open_template(session)` for four columns. It loads the portable spread in `data/book-fonts/four-column.json`. Use `book_fonts.production_punctuation(state)` on the working template of a new Letter volume. Keep specific source-language fonts ahead of the general signs fallback when needed. A missing character requires a proved face. A font transition never authorizes changing source text, moving issued pages or shrinking type.
3. Check the saved font identities with `book_fonts.receipt(state)`. Run the title’s own native and duplex proofs. Run `python -m tools.book_font_proof "path/to/book.vay" --full --pages 1 2` with representative page numbers. Repeat with `--without-windows-fonts` for the retirement test. The tools write local reports under `.local/book-fonts/`. Review the actual marks in context at print size.
4. Refresh the active-library inventory with `python -m tools.book_font_inventory --workers 3`. Recheck an existing scan with `python -m tools.book_font_inventory --check .local/book-fonts/inventory.jsonl`. The scan counts runs assigned to the relevant faces. For Letter books it also estimates implicit marks from non-space characters outside the Thimfora master after the title. This is a coverage test. It cannot certify the page design of every book.

### What the trials established

The [validation record](research/book-font-validation-20261219.json) lists the tested identities, samples and exceptions. All trials used separate working files.

| Check | Outcome |
| --- | --- |
| Active library | 375 native files and 454,962 pages. The bundled faces cover all 481 distinct companion characters and 1,016 sign characters observed. The scan found actual sign use in 40 of 180 books declaring Malgun. |
| Older books | 64 Reader checks in ten files with both Windows families hidden. These include Bacon’s angle brackets, the anthology, Chaucer, Shakespeare, Riemann, KJV 285, two dictionary volumes and both Inventory formats. Repeated reads hit the cache. |
| Staged four-column Inventory | All four columns, 1,795 rows, 490 pages and 51 subject openings survived. Twenty rows moved across 16 spreads compared with the issued edition. A fresh layout using the supported Times revision gave identical row counts, paragraph settings and alignment in all 345 measurement groups. The difference from the issued book therefore also occurs with the Windows control. |
| Staged Letter Inventory | All 1,744 source rows, 5,145 line records, 51 subject destinations and 135 native pages matched. The duplex file has 136 physical pages with the initial blank. Both PDFs preserve all 3,306 × 4,281 approved title pixels. At 72 dpi only physical pages 115 and 123 differed. Side-by-side inspection at 216 dpi showed the new parentheses and square brackets. |
| Portable fonts | A separate rebuild reproduced both binaries and the manifest byte for byte. An isolated packaging test without Inputs reproduced the specimen exactly. The test excluded the historical language archive. It did not run a complete Windows installation. |
| Letter templates | In-memory conversion of 18 issued Letter volumes to the new companion passed. The historical Bible retains its distinct native layout. The individual Letter builders record their font identities in the edition manifest. |
| Application and file checks | All 168 sampled Reader and Workbench renderings agreed, including a repeat with both Windows families masked for the three earlier Inventory files. All 375 active native files retained their starting hashes. The regression run passed 63 tests and skipped one unavailable private play fixture. For standalone Qt offscreen tests set `QT_QPA_FONTDIR` to the absolute path of `data/book-fonts`. |

Cross-application agreement checks that the two programs render the same view. An exact historical font or issued proof remains necessary for historical fidelity. The compatibility notice stays visible, including when the original proof is unavailable. The sampled results do not certify every page of the library. No book was republished.

## Original implementation plan • 18 December 2026

The following is the design proposal retained for comparison. The operating instructions and measured scope are above.

Start with legacy opening in Reader and Workbench. Then make each new four-column and Letter book reproducible from the Vayrshemon installation, its source material and its approved artwork. A Windows font update must never force an editorial change or a reduction in type size.

## What the reader will experience

| Situation | Result |
| --- | --- |
| The original font is present, even in a different location | Open normally after verifying the file against the book’s recorded hash. |
| A known Windows revision is gone and an alternative has passed the book’s proof checks | Open automatically. Show a quiet **Compatibility view** indicator with the original and effective faces in Details. The book stays unchanged. |
| A template declared a missing face that the book never uses | Ignore that declaration in the working view after checking all references. Record the reason. |
| An alternative covers the text but changes line endings, alignment or character shapes beyond the approved proof | Keep the published edition intact. Offer its verified PDF when available, or a clearly marked review copy and the option to locate the exact file. Identify the affected pages. |
| The source is damaged, an explicitly selected file fails its hash check, or an unknown font is missing | Explain the specific problem and offer exact-file recovery. Keep unrelated validation failures visible. |

A useful notice would read **“Opened with the verified companion font. Your original file is unchanged.”** No repeated prompt for a previously verified combination. An editor who wants to revise a compatibility view gets **Save as new edition**. Preserve normal editing of exact-font documents, existing protections for sealed editions and the ability to work on a separate copy.

## Books produced during the transition

Apply the [standing font checks](../AGENTS.md#font-checks-for-new-books-and-revisions) immediately. Start from a working copy of the approved template, check it before layout, and record every required face by its actual hash. Where the companion is still under development, use the currently verified face for that role and list any remaining Windows dependency in the proof record. Reopen and proof both formats as applicable. Keep those interim identities in the legacy test set so these books also open after the next Windows update.

Once the bundled set passes the pilot, every new book must build and reopen without Windows book fonts. Keep the legacy resolver available for as long as older files depend on it.

## What the local review established

The scan covered 375 native files under `Saves/`, excluding directories named `Archive` or `Working`. It counted exact identities in `engine.fonts`. These are file counts, including individual volumes. A recorded identity can be unused.

| Recorded Windows faces | Files |
| --- | ---: |
| Earlier Times New Roman only | 190 |
| Earlier Times New Roman and Malgun Gothic | 180 |
| Later supported Times New Roman only | 4 |
| Neither of these faces | 1 |

The local Workbench preflight reported missing Times on `Saves/Archive/Black on white.vay`, the 490-page Idiom Inventory and its archived 135-page Letter edition. The current 135-page Letter edition passed. Its title update preserved the other 135 physical PDF pages. See the [verification record](../Saves/Vayrshemon%20Idiom%20Inventory%20-%20Letter%20Print%20Edition/Working/title-art-verification.json).

I checked representative four-column text runs by assigned style and Letter line spans against the Thimfora master character map. This sample guides the pilot. It does not establish library-wide fidelity.

| Sample | Finding | What to test |
| --- | --- | --- |
| Idiom Inventory | 12 distinct characters assigned to Times in four columns. No Malgun runs despite its declaration. Four marks outside the master in the Letter line spans. | Separate unused dependencies from marks drawn by the print renderer. |
| Bacon | Malgun supplies 64 occurrences of `〈` and `〉`. Both are missing from the five local Noto files checked. | Include U+3008 and U+3009 in the companion. Preserve their original character values. |
| Poetic Anthology | 393 distinct characters assigned to Times, including Greek, Cyrillic, Hebrew and Arabic script. Malgun supplies 1,014 distinct characters across 3,172 occurrences. | Together the current Noto subsets cover the latter 1,014 character values. Test language-appropriate forms, mark position, joining, direction and line fit. |
| Collected Shakespeare and Riemann Letter editions | Shakespeare has 20,777 non-space characters outside the master across nine distinct values. Riemann has none in the line spans examined. | Test heavy use and a book that may carry an unnecessary declaration. Check headings, marks and indirect uses separately. |

## Release 1 • Open older books safely

### 1. Establish the reference evidence

- Create a read-only inventory of the current library and the templates used by builders. Scan archives on demand. Record source hash, layout version, actual text runs by font and language, implicit print marks, styles, layered paint, page numbers, titles, and file availability. Include the older test and Transliteration 5 entries inherited from templates. Keep private text and page proofs local.
- Capture the reference evidence available for each edition. Prefer a rendering made with the exact face, followed by issued proofs, saved line geometry and the corresponding published PDF. A newly rendered candidate cannot serve as its own historical reference. Record any gaps.
- Make fixtures for both a missing `WinSxS` location and a changed `Windows/Fonts/times.ttf`. Include an unused missing declaration, a wrong explicitly selected file, a damaged bundle, and a document that loads more than one edition of a face.

### 2. Resolve the problem before the generic missing-font dialog

Add a single resolver shared by [font registration](../vayrshemon/fonts.py), [Workbench preflight and open](../vayrshemon/authoring.py), [Reader](../Reader/render.py) and publication tools. Keep exact registration strict. Return a decision for each required role with its recorded hash, effective hash, evidence and reason. Preflight and open must agree.

1. Validate the original document. Search the recorded location, verified bundles, document fonts and known local locations for the exact bytes. Recognize historical component-store paths even when their directories have vanished.
2. For a known retired identity, try a verified alternative. Use the existing second Times identity as a bridge where it passes. Add the bundled companion and script-specific faces after their proofs pass. Match by identity, role, script and edition evidence. A filename alone grants no compatibility.
3. Apply changes to a separate working view with the **real** effective font IDs. Map font declarations, affected styles, run references and paint bindings consistently. Split mixed-script runs only in that view, retaining source offsets, search, copy and links. Never replace hashes by global text substitution. A missing file and an updated Windows copy may enter the compatibility path. A malformed identity, corrupt package or failed user-supplied override may not.
4. Keep the source file and its preview, history and original identities intact. Protect it from in-place save, autosave, recovery, and command-line overwrite while a replacement is active. A new edition gets its own identity, preview, proof record and destination. Make the same distinction when exporting a new PDF.
5. Key compatibility results and rendered caches by source hash, effective font hashes, mapping version and renderer version. Cover Reader’s lazy page loads, frames and glyph tiles, plus Workbench and builder measurements. Restoring the original face must restore exact mode on the next open.

Reader already has a narrow in-memory exception for the KJV 285 four-column book. Preserve it until the shared resolver passes the same tests. Keep the first visible pages responsive and do the full comparison in a separate verification pass. Only mark a replacement verified when its evidence covers the relevant book and configuration.

**First milestone.** Open the old Inventory and the four-column Inventory in both apps with the old Times file unavailable. Demonstrate matching preflight results, proper handling of a failed proof, cross-app page agreement, cold and warm cache behavior, and unchanged source hashes after close and recovery. Include the current Letter edition as the exact-font control and KJV 285 as the regression case.

Run the inventory and comparison tools in batches to prepare compatibility records before users open the books. Report each file as exact, verified substitute, unused declaration, or needing review. List the evidence for each affected role. Keep first-page and cached-open timings alongside the Reader baseline. A verified book should not need full pagination at every open.

## Release 2 • Give new books a stable font set

### 3. Design the companion and package the source fonts

Keep Thimfora 79, its 80 and 81 layers, Transliteration 7, Maxima and Minima, Unta and the engraved title face unchanged. Preserve the actual legacy character slots even when a code point has a different meaning in ordinary Unicode text.

- Draw an original static TrueType companion for punctuation, quotation marks, dashes, brackets, editorial signs, mathematical marks and common gaps identified by the inventory. Keep editable outlines, spacing and build instructions. Proof the marks beside the approved letters in real lines. Compare baseline, weight, curve, spacing, advance, line ending and ink clearance at the sizes used by each book.
- Use project-supplied fonts for extended scripts. Check the local Noto subsets first. Select additional redistributable faces for remaining coverage, including joined Arabic and Persian, Hebrew, Greek and Cyrillic where needed. Choose by language and script run. Test combining marks and the zero-width non-joiner in context. Preserve original strings, normalization, direction and UTF-16 offsets.
- Add a versioned book-font manifest beside the four existing [runtime fonts](../data/runtime-fonts/README.md). Record role, version, checksum, license, source, coverage and proof ID. Retain earlier bundle versions required by published books. Ship the files and notices through setup and release packaging. Verify the bundle with private Inputs unavailable. No operating-system font installation is needed.

**Acceptance.** A proof sheet at actual sizes and representative full pages show the approved typography. Every intended mark renders in its intended face. Where a new shape changes an older page, keep that change visible in comparison and restrict it to separately proofed editions.

### 4. Use one font selection rule from composition through printing

| Area | Planned change |
| --- | --- |
| Template loading | Prepare a clean, versioned template before font registration. Preserve the archived template unchanged. Eliminate unused declarations and machine-specific requirements from new templates. |
| Four-column composition | Update `tools/compose_historical_book.py`, `riemann_layout.py`, `dictionary_layout.py` and their callers. Replace direct Times and Malgun lookups with role-based choices. Keep source-script runs separate from native legacy slots. |
| Letter composition | Update `vayrshemon/print_edition.py`, `tools/shakespeare_collected.py` and the individual builders. Replace hard-coded Times selectors with the book’s explicit role mapping. Preserve distinct Bible and collected layouts. |
| Reader, Workbench and export | Use identical resolved faces in measurement, preview, actual drawing and `tools/shakespeare_collected_pdf.py`. Check the actual Qt glyph runs for unplanned system fallbacks. Preserve PDF searchable text, vector drawings and approved title pixels. |
| File format and distribution | Store the actual font identities in native records. Resolve them from the installed bundle by hash even on a different drive. Version any new required metadata and keep earlier formats readable. Test a clean installation without the author’s Inputs folder. |

Run coverage checks before pagination and after reopening. If the source introduces a new script or a missing mark, identify the exact location and supply a verified face for that role. Keep the approved size, leading and column geometry. Avoid reducing spacing to force a match. Record effective fonts, renderer versions and proof results with the edition.

## Release 3 • Prove the transition and make it the default

1. **Pilot in staging.** Rebuild both Inventory formats, then exercise Bacon, Shakespeare, Chaucer, the anthology and a mathematical title. Include KJV 285 for scale and a multi-volume reference work for navigation. Do not republish these books as part of the pilot.
2. **Simulate the next Windows update.** Run with each legacy revision present, missing and changed in place. Run clean installations with both Times and Malgun unavailable to the book renderer. Change the host’s fallback set in a test environment. For a fixed bundle and renderer, new books must give the same text, layout and rendered pages in every case.
3. **Compare the output.** Check every source span, required glyph, line break, column start, bound, folio, page side, blank, contents destination and link. Confirm unbroken Unta quantities. Reopen in both apps, compare selected pages in each palette and single and facing views, and inspect punctuation and multilingual passages at print size. Compare the PDF independently. A title-only change preserves the other pages’ drawing commands and all approved artwork. A full rebuild reports page or glyph differences individually.
4. **Roll out in order.** Enable the new defaults in common templates, individual builders, then bulk publication tools. Add a regression check against direct system-font selection in book production. Keep optional literal Times inspection and ordinary interface fonts outside the publication path.
5. **Keep rollback simple.** Stage outputs separately, verify before promotion and keep the last working bundle and mapping. A failed candidate leaves the previous software configuration and publications available. Reverting a mapping invalidates its cached proofs and frames. Never batch-resave the library to fix a reader problem.

Extend `test_bundled_fonts.py`, `test_touch_keyboard.py`, `test_book_loading.py`, `test_reader.py`, `test_native_storage.py`, `test_parallel_translation.py` and `test_native_print_edition.py`. Add focused tests for compatibility saves, recovery, cross-script selection and PDF parity. Run the existing publication proofs per pilot book. Preserve the results and the exception list so future builds can reuse verified decisions.

## Technical references checked 18 December 2026

- The local project uses Qt and PySide 6.8.3. Qt supports [private font registration](https://doc.qt.io/qt-6.8/qfontdatabase.html#addApplicationFontFromData). Its [font selection rules](https://doc.qt.io/qt-6.8/qfont.html#StyleStrategy-enum) explain why disabling font merging alone cannot guarantee the chosen writing system uses the expected face.
- Apply [Unicode text segmentation](https://www.unicode.org/reports/tr29/) and [bidirectional text handling](https://www.unicode.org/reports/tr9/) to source-script selection. Test whole shaped runs as well as individual character coverage.
- Follow [Microsoft’s Windows font redistribution guidance](https://learn.microsoft.com/en-us/typography/fonts/font-faq) and the [SIL Open Font License](https://openfontlicense.org/open-font-license-official-text/). Keep Windows font files out of the project bundle. Verify the actual license and naming conditions of every added font.
