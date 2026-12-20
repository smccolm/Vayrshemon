# Vayrshemon book fonts

The book-fonts-1 bundle carries two static TrueType faces. Its [manifest](manifest.json) records the complete SHA-256 identities of both results and every source face. Reader and Workbench load them privately. They do not require a Windows font installation.

**Vayrshemon Companion** uses [Tinos Regular](https://github.com/google/fonts/tree/main/ofl/tinos) and Noto Naskh Arabic Regular. The Arabic source here came from Android Studio’s layoutlib font resources. The Latin source controls shared punctuation, European numbers and spacing. The generator adds original outlines for parentheses, square brackets, quotation marks, dashes, operators, slash, middle dot and ellipsis. It assembles six more fractions from the superior and inferior forms.

**Vayrshemon Source Signs** combines the project’s Japanese, Simplified Chinese and Traditional Chinese Noto Serif subsets in [document-fonts](../document-fonts). It adds the U+3008 and U+3009 editorial angle brackets and a space. Preserve designated language-specific source faces when the same character has several regional designs. These are subsets. Check new material for coverage.

The font software is distributed under the [SIL Open Font License 1.1](OFL.txt). Keep its notices with the binaries. Neither face includes Microsoft font files. The four native and transliteration faces in [runtime-fonts](../runtime-fonts) remain separate.

## Maintenance

Run `python -m tools.verify_runtime_fonts` from the project root to validate the installed set. Run `python -m tools.book_font_specimen` to make the [proof sheet](../../docs/research/book-font-specimen.png) in `.local/book-fonts/`.

Use [the font generator](../../tools/build_book_fonts.py) and fontTools 4.51.0 for a reproducible rebuild. The commands are `python -m tools.build_book_fonts` and `python -m tools.build_book_template`. The second command reads the archived reference spread once. New books use the supplied portable template. Make experimental changes in staging. Retain issued hashes and font files for older native editions. Recheck the [transition evidence](../../docs/BOOK_FONT_INDEPENDENCE.md) before promoting a different design.
