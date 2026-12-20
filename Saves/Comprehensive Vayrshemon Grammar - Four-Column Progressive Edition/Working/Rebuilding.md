# Rebuilding the Comprehensive Vayrshemon Grammar

Use the project Python environment from the repository root. The print builder uses ReportLab. If it lives in a separate Python installation, set `VAYRSHEMON_PDF_LIBS` to that installation’s `site-packages` directory.

## Reprint the issued text

Run `python -m tools.comprehensive_grammar_print`. This recreates the Letter book and duplex PDF. It checks the four-column manuscript and the unpaginated rows in `grammar-rows.json.gz` against the SHA-256 values in `publication.json`. It checks all four saved columns against those rows and `page-index.json` before assigning Letter folios. Keep these files with the same edition.

## Refresh the grammar from the current sources

Run both commands in order.

```powershell
python -m tools.comprehensive_grammar
python -m tools.comprehensive_grammar_print
```

The first command compiles the grammar, checks quotations against their sources and saves a new four-column book with its corresponding rows. The second command reads that edition. A later change to a quoted book will appear when the first command is run again.

Run `python -m unittest tests.test_comprehensive_grammar_print` to check reprinting and the safeguards for the manuscript, guide and index.

## Chapter 9 review of 16 December 2026

In row `ch09.008`, the revised construction gloss of *The Prince* capitalizes “Only” after a sentence boundary. The previous progressive volume still had “only”. Recompiling quotations during print layout paired the revised gloss with the earlier book. The revised editions agree with the source on pages 29–30 of *The Prince*. The comparison with the previous grammar is in `chapter-revision-verification.json` under `sourceRefresh`. Both earlier editions are preserved under `Saves/Archive/Previous editions/Before Grammar source refresh/`.

## Approved title page

The Letter edition uses *The open gate*, approved on 16 December 2026. Keep `Inputs/Print artwork/Comprehensive Vayrshemon Grammar Title Page - Approved.png` with the print builder. The manifest records the original engraved line under `titleSetting` and the full plate under `titleArtwork`. The plate is on native page 1 and physical page 2 of the duplex PDF. The verification record in the Letter edition’s `Working/title-art-verification.json` identifies the archived text-title edition and the published files.
