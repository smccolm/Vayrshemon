# Vayrshemon

Vayrshemon is a constructed language with its own script, a library of translations, and two Windows applications for reading and typesetting them. Open a duplex PDF in any PDF reader, or use Vayrshemon Reader to explore the native `.vay` books.

## Published books

In a four-column edition, the left page gives each passage in Vayrshemon script and Transliteration 7. The facing page gives a construction gloss and the source text, aligned passage by passage. The Letter print editions set the native text for reading on paper. Unta numerals use base 12.

| Title | Coverage | Progressive edition | Print edition |
| --- | --- | --- | --- |
| *The Riemann Hypothesis for Dirichlet Characters and Abelian Number Fields* | 299 chapters in 45,669 aligned passages | [Four-column](Saves/The%20Riemann%20Hypothesis%20for%20Dirichlet%20Characters%20and%20Abelian%20Number%20Fields%20-%20Four-Column%20Progressive%20Edition/The%20Riemann%20Hypothesis%20for%20Dirichlet%20Characters%20and%20Abelian%20Number%20Fields%20-%20Four-Column%20Progressive%20Edition.vay) | [Duplex PDF](Saves/The%20Riemann%20Hypothesis%20for%20Dirichlet%20Characters%20and%20Abelian%20Number%20Fields%20-%20Letter%20Print%20Edition/The%20Riemann%20Hypothesis%20for%20Dirichlet%20Characters%20and%20Abelian%20Number%20Fields%20-%20Duplex%20Print.pdf) |
| *The Wealth of Nations* | All five books, including 19 tables and 36 footnotes | [Four-column](Saves/The%20Wealth%20of%20Nations%20-%20Four-Column%20Progressive%20Edition/The%20Wealth%20of%20Nations%20-%20Four-Column%20Progressive%20Edition.vay) | [Duplex PDF](Saves/The%20Wealth%20of%20Nations%20-%20Letter%20Print%20Edition/The%20Wealth%20of%20Nations%20-%20Duplex%20Print.pdf) |
| *The Collected Works of William Shakespeare* | 42 works across 28,728 four-column pages | [Four-column](Saves/The%20Collected%20Works%20of%20William%20Shakespeare%20-%20Four-Column%20Progressive%20Edition%20v0.14) | [Duplex PDF](Saves/The%20Collected%20Works%20of%20William%20Shakespeare%20-%20Letter%20Print%20Edition/The%20Collected%20Works%20of%20William%20Shakespeare%20-%20Duplex%20Print.pdf) |
| *King James Bible* | All 66 books and 31,102 verses | [Four-column](Saves/KJV%20Bible%20v0.10-kjv.285/KJV%20Bible.vay) | [Printing 2 PDF](Saves/KJV%20Bible%20-%20Run-in%20Letter%20Edition%20v0.10-kjv.285%20-%20Printing%202/KJV%20Bible%20-%20Run-in%20Letter%20-%20Printing%202%20-%20Duplex%20Print.pdf) |
| *Vayrshemon Dictionary* | 59,182 headwords and 65,244 senses, each with a native example | [Four-column](Saves/Vayrshemon%20Dictionary/Four-Column%20Progressive%20Edition) | [Bound PDF](Saves/Vayrshemon%20Dictionary/Letter%20Print%20Edition/Vayrshemon%20Dictionary%20-%20Duplex%20Print.pdf) |
| *Poetic Anthology* | 449 works | [Four-column](Saves/Poetic%20Anthology%20-%20Four-Column%20Progressive%20Edition) | [Letter print](Saves/Poetic%20Anthology%20-%20Letter%20Print%20Edition) |

The library also holds *Leviathan*, *Paradise Lost*, *Two Treatises of Government*, *The Prince*, *A New Voyage Round the World*, and *The Sceptical Chymist*. [Browse all editions](Saves/).

The *Riemann* print edition includes the illustrated title page and a linked contents entry for every chapter. Its 1,929-page duplex PDF begins with a binding blank and prints on 965 US Letter sheets. [Printing notes](Saves/The%20Riemann%20Hypothesis%20for%20Dirichlet%20Characters%20and%20Abelian%20Number%20Fields%20-%20Letter%20Print%20Edition/Printing%20notes.txt) · [Title artwork](Inputs/Print%20artwork/Riemann%20Title%20Page%20-%20Approved.png)

## Language references

- **Dictionary.** The current dictionary includes 2,526 senses added from *Riemann*. After downloading the repository, open the HTML index to find an entry and its volume. [Dictionary index](Saves/Vayrshemon%20Dictionary/Open%20the%20Dictionary.html) · [Dictionary publication](Saves/Vayrshemon%20Dictionary)
- **Thesaurus, grammar, and idioms.** Consult related words by meaning, look up grammatical constructions, or browse established expressions. [Thesaurus index](Saves/Vayrshemon%20Thesaurus/Open%20the%20Thesaurus.html) · [Grammar](Saves/Comprehensive%20Vayrshemon%20Grammar%20-%20Four-Column%20Progressive%20Edition) · [Idiom inventory](Saves/Vayrshemon%20Idiom%20Inventory%20-%20Four-Column%20Progressive%20Edition)
- **Mathematical prose.** The shared register distinguishes *fōlem*, the number zero, from *fōlkin*, an argument at which a function vanishes. Entries record the native spelling, reading, sense, and passage references where available. [Mathematical register](data/language/mathematical-prose/README.md)
- **Language versions.** The public language package is pinned at 0.13. Individual publications record the vocabulary and revisions they use, including the historical Bible and the 0.14 Shakespeare collection. [Language guide](docs/CURRENT_LANGUAGE.md) · [Package pin](data/language/current.json) · [Bible publication history](docs/KJV_ARCHIVE.md)

## Download and open a book

For a single PDF, follow its link above and choose **Download raw file** on GitHub. For the full library, install Git LFS and run the following commands. LFS supplies the full contents of the larger manuscripts and PDFs.

```powershell
git lfs install
git clone https://github.com/smccolm/Vayrshemon.git
cd Vayrshemon
git lfs pull
```

For an existing checkout, run `git pull` and `git lfs pull` in the repository directory.

On Windows, run [setup.bat](setup.bat) once to install the shared runtime and bundled fonts for the applications. Then choose how you want to use a native book.

| Application | Launch | Working with a book |
| --- | --- | --- |
| Reader | [Reader/launch.bat](Reader/launch.bat) | Open a `.vay` file, switch to facing pages, press **Ctrl+F** to search, or **Ctrl+G** to jump to a page. Reader remembers your place and bookmarks. |
| Language Workbench | [launch.bat](launch.bat) | Open a `.vay` file to edit text, adjust a spread, or export a PDF. Click a text column and choose **Keyboard** for the native, transliteration, or English layout. |

In Workbench, **Language → Update transliteration** refreshes the Roman column for the current page or spread. **View → Page numbering** controls Unta folios. The bottom bar exports the visible page or spread as PNG, and **File → Export** offers SVG and whole-book PDF. [Reader guide](Reader/README.md) · [Reader performance](Reader/PERFORMANCE.md) · [Native document guide](docs/M14.md)

## Development

Setup uses Python 3.12 and the [pinned dependencies](requirements/). Windows may request elevation to install the Explorer thumbnail component. Application fonts are registered privately. Setup and launch logs are in `.local/logs/`. Run the public checks from the repository root after setup.

```powershell
.venv\Scripts\python -m tools.m0 check
.venv\Scripts\python -m unittest discover -s tests -v
```

- **Typesetting and publishing.** [Four-column layout](docs/FORMATTING.md) · [Print editions](docs/NATIVE_PRINT_EDITION.md) · [Print proofing](docs/PRINT_PROOF.md)
- **Integration and reproducibility.** [Architecture](docs/ARCHITECTURE.md) · [Interchange and source recovery](docs/INTERCHANGE.md) · [API and MCP guide](docs/M6.md) · [Tool schemas](data/file-mcp-tools.json) · [Bundled fonts](data/runtime-fonts/README.md)
- **Project history.** [Delivery plan](docs/PLAN.md) · [Source archive survey](docs/INPUTS.md) · [Milestone guides](docs/) · [Changelog](CHANGELOG.md)
