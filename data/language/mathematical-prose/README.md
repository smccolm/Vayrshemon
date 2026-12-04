# Vayrshemon mathematical prose

This register grew out of the four-column translation of *The Riemann Hypothesis for Dirichlet Characters and Abelian Number Fields*. Each entry in `lexicon.json` has a stable semantic key, its native spelling, Transliteration 7 reading, gloss, meaning and editorial status. Entries used in the manuscript cite aligned passages. A component used only inside a compound may have no independent example.

| Vayrshemon reading | Meaning in this register |
| --- | --- |
| *sēril* | A character, with its domain and representation supplied by the context. |
| *Dirishlēsēril* | A Dirichlet character on the units modulo an integer, extended by zero on the other residue classes. |
| *jargimsēril* | The character obtained by taking the trace of a representation. |
| *fōlkin* | An argument at which a function takes the value zero. The number zero itself is *fōlem*. |
| *nemrīl* | The line on which the real part is one half. |
| *rōmem* | An integral taken against a measure. |
| *oltarmē* | Integral over a base, or belonging to the specified integral lattice. |
| *reldārgim* | A complex in which successive differentials compose to zero. |
| *reldārnel* | A double complex with two compatible differential directions. |
| *dalnērstren* | A complex assembled from cells or simplices. |
| *dōrmem* | A modulus specifying an arithmetic level, congruence or ray class condition. |
| *vellarīnem* | The factor by which scalar multiplication scales additive Haar measure. At a complex place it equals the square of the ordinary absolute value. |
| *rānimvellar* | A change-of-measure factor, including the modular character of a parabolic group. |
| *senvōl* | Entail a conclusion. In chapter 45 a line term equal to zero forces both components to vanish. |
| *varnekē* | Hold true under the stated hypotheses. |
| *gurnevāl* | Act on an object by a group or algebra action. |
| *dōrstrav* | The quotient that corrects a sum of chosen residue representatives when it crosses the modulus. |
| *tarjelran* | A carry transferred to the next position in a digit calculation, including Witt coordinates. |
| *lēndōrstrav* | The signed carry in the smoothing calculation, formed using both the argument and its negative. |
| *nemdōrstrav* | The carry after subtracting the centering constant in that calculation. |

## Using the register in another translation

The independent Vayrshemon Dictionary indexes the 2,529 register keys. Its reusable intake is `Saves/Vayrshemon Dictionary/Working/riemann-senses.json.gz`. Each record contains the native definition, a native example, both grammatical analyses and the English readings. A nonempty `examplePassage` identifies an exact prose quotation in the reviewed Riemann ledger. The other 58 examples were composed for the dictionary. Look up `disc` under `disk`, `log` under `logarithm`, and `least upper bound` under `supremum`. Each pair shares one native spelling and sense. Both examples are retained.

The `dictionary-*.txt` files here supply the identifying descriptions of names, edited defining phrases, composed examples and selected passages. To refresh the intake, run `python -m tools.riemann_dictionary intake` from the project environment. The independent dictionary’s preparation, guide and verification commands read that intake alongside its earlier vocabulary.

`argument-readings.tsv` records every occurrence of “argument” or “arguments” in the supplied text, with the passage identifier, character offsets, source hash and selected sense. The readings distinguish a function input, a proof and a complex phase. A later translator can look up the cited sentence as an example when deciding among the three entries.

Three other concordances use the same format. In `prime-to-readings.tsv`, “prime to” can express coprimality, introduce an exponent, or span two constructions as in “force that prime to divide.” In `primitive-readings.tsv`, the noun or adjective depends on its object. A primitive character has minimal conductor, a primitive root generates a cyclic group, and a primitive of a differential has that differential as its derivative. In `zero-readings.tsv`, *fōlkin* denotes a point of vanishing, including a solution of simultaneous equations. Use *fōlem* for the value of the function at that point, the zero vector and the index in “degree zero.”

`integral-occurrence-review.tsv` covers all 3,367 source occurrences of “integral” and “integrals”. `modulus-occurrence-review.tsv` covers all 819 occurrences of “modulus”. Both tables identify the source position, selected native sense and contextual reading used during comparison. The source gives the distinction directly in two places. In rh.4022.03 the complex scalar scales area by its squared magnitude. In rh.4054.05 “modulus” means its ordinary complex absolute value. The 1,056 occurrences of “complex” and “complexes” are indexed in `complexes-and-supplementary-conditions-readings.tsv`.

For clauses with “let”, consult `stipulated-predicates-readings.tsv`. A stipulated object can govern a dependent infinitive while a second command addresses the reader. `clause-complements-and-precedence-readings.tsv` shows where “that” introduces a whole proposition or identifies a particular object. For example, one proves **that formula**, while one requires **that the forms induce an isomorphism**. The objects of the two verbs have different constructions.

The arithmetic carry concordance records all 48 uses in 45 passages. For an instruction to put or embed an object, consult `placing-and-number-field-places-readings.tsv`; it identifies the verbal readings alongside the established number-field term for a place. The temporal concordance, `temporal-and-half-integral-readings.tsv`, distinguishes “once” as a condition from a single occurrence. It also records when “times” denotes multiplication, repeated application of an operator, or the number of appearances of an object. For a half-integral coordinate use *daloltār*. The term *daltārden* describes a presentation of a quadratic order involving a half-denominator.

Call `tools.mathematical_register.load_into(language)` on the project's editorial language object. The importer adds the native forms and reading glosses and returns the constructions recorded in `grammar.json`. The same register can be loaded more than once. If a semantic key already has a different native spelling, the importer reports the key for editorial reconciliation.

`integer-offset-readings.tsv` distinguishes “one less than the prime” in an exponent from “the exponential of one less than four” in a bound. The first denotes the prime minus one. The second compares the exponential of one with four. `reduction-readings.tsv` records decisions for the inherited verb of diminution, including reductions modulo an ideal, simplifications to an equivalent calculation and actual decreases in size.

Use the source passage and definition to choose a sense. The status `authored` marks an explicitly selected or constructed reading. The status `reviewed` marks a sense whose definition was selected against the mathematical source. The first edition had 1,347 provisional entries. The source-based decisions define 1,328 and retire 19, including a misreading of the plural “axes” and a confusion between “uses” and “us.” The edition's `Working/Editorial review/sense-decisions.json` gives the evidence and replacement for each original entry. When a later book supplies a distinct use, give it its own key and cited definition.

## Edition sources

The `calculation-and-remainder-readings.tsv` concordance distinguishes a calculation from arithmetic as a discipline. In division with remainder, the remainder satisfies the specified size or degree condition. A residual term after subtraction can instead be an element of an ideal, an error in an analytic formula, or a remaining summand of a decomposition. A term can contribute to a product as well as to a sum. “The two halves” counts the parts separately when a proof compares their signs, coordinates or multiplication rules.

“The coefficients just obtained work” has one finite predicate, *work*. “Obtained” modifies the coefficients. By contrast, “we obtained the coefficients” reports a past action. Consult `past-form-witnesses.tsv`, `past-form-contexts.tsv` and `predicate-and-attachment.tsv` for comparisons with the supplied mathematical prose. For “vector-valued” and “matrix-valued,” the target is the kind of value a function takes. A valued field carries a valuation, and a field-valued point of a scheme is a morphism from the spectrum of the specified field.

When “there” refers back to a point, place, degree or subgroup, place the locative with the subject, action or complement it qualifies. For “there exists” use an existential predicate. In “The derivative there is nonzero,” the locative belongs to the derivative. Both uses can occur together, as in “there is at most one independent invariant functional there.” The source positions and decisions are in `there-readings.tsv`.

`integral-readings.tsv` records the source position and reading for 644 occurrences of “integral.” An orbital integral integrates over an orbit. An integral matrix has entries in the specified integer ring. An element integral over a ring satisfies a monic equation over it. An integral extension imposes this condition on every element, and an integral morphism imposes it on affine coordinate algebras. An integral scheme is nonempty, reduced and irreducible. In the descent argument a single sentence uses both the morphism and scheme senses. In a discussion of torsion sections, “integral extension” describes extending a section over the integer base.

The source also uses “partial” in several technical expressions. Use the term for summation by parts when the author applies that identity, the term for a partial trace when a tensor factor is traced out, and the term for ideal-class zeta when the series ranges over ideals in one class.

The source concordance in `subtraction-readings.tsv` identifies binary subtraction and references to a smaller degree or dimension. `up-to-readings.tsv` distinguishes a range endpoint from a choice of representative, an error, a multiplicative factor or an exceptional subset. It also records the verbal uses in adding to a total, passing to a larger field and rounding upward. In `multiplication-inflections.tsv` the source witnesses establish whether multiplication is a statement, command, infinitive or modal construction.

`terms.tsv` holds technical definitions, `derivations.tsv` records compounds, `names.tsv` records adapted proper names and `senses.tsv` supplies further contextual definitions. `headings.txt` contains the authored readings of all 299 chapter titles in order. `readings.tsv` records individually authored passages using their Word paragraph and sentence numbers.

`power-complements.tsv` records when “to” introduces the exponent of a base such as a field size. For an expression such as ζ(2) raised to a degree, identify the entire function value as the base. `one-readings.tsv` distinguishes a numbered quantity, an indefinite person and a previously named kind of mathematical object. For “the larger one” repeat the appropriate noun or use *rindalvīr* when the context supplies that noun. `predicate-role-readings.tsv` records finite predicates, nominal uses and the scope of commands or modal verbs across coordinated actions.

`power-expression-readings.tsv` extends the examples to scalars, π, quotients and compound bases. Both “four over pi to the number of complex places” and its reciprocal put the entire ratio in the base. `finite-predicate-readings.tsv` records the inflection of statements, instructions and dependent actions in passages where the main verb had lost its marking. The correlative comparison “the smaller the product of lengths, the greater the available decay” retains the paired nominal construction.

In `grouped-operands.tsv`, 115 passages show how to name an entire sum, difference, product or quotient as the operand of another operation. For example, the bound in `rh.1252.07` takes the factorial of the rank minus one and multiplies it by the rank power of the quotient of the constant and π. The witnesses in `prior-selection-and-integer-offsets-readings.tsv` distinguish a previously chosen object from an act of choosing and record when a degree or index is exactly one above another.

In `centers-and-trace-duals-readings.tsv`, *kīlmemgur* names the commuting subgroup or subalgebra, *gurnelthren* the closed centre of a modification, *dēldōrden* the image of the closed point on a base, and *venmemgurnel* the rational frequency about which a displacement varies. *Venvemdōr* is the trace-dual fractional ideal and takes the ordinary plural when several local inverse differents occur. In `rh.2463.02`, *fōlrēldel* introduces the elements that annihilate the cohomology measuring failure of exactness.

The `Sense review/` files give the reviewed definitions. `editorial-terms.tsv` records native forms and definitions for additional distinctions. `mathematical-readings.tsv` gives the mathematical readings for inherited literary senses. `reviewed-redirects.tsv` documents the retired keys. The individual source comparisons are filed by chapter in the edition's `Working/Editorial review/Chapters/`. The archived first edition supplies the earlier readings.

The edition's `Working` directory holds the source syntax, aligned ledger, dictionary additions, exact Unta readings, chapter folios and page index. From the repository root, rebuild the ledger and language supplement with `python -m tools.riemann_working`, typeset the native edition with `python -m tools.riemann_layout` and check the publication with `python -m tools.riemann_proof`. The ledger builder uses the saved syntax and the project's local spelling lists. `Working/parser-provenance.json` identifies the lists, parser, model download and checksums. Run `python -m tools.riemann_source` to regenerate the syntax from Word using that model.


The contraction concordance follows every noun, verb and participle in the source. It distinguishes pairing indices, chain and space homotopies, inverse images of ideals, contraction in norm, composition of adjacent bar entries and a morphism sending a curve to a point. The projection integral in rh.1490.08 instead averages its projection to a scalar. Source locations and native terms are in `contraction-in-context-readings.tsv`.

The mathematical register gives a distinct verb for a cycle that bounds in a complex, and a measurable spacing term for distances between zeros, weights, or entries. The readings in `spacing-and-cycle-boundaries-readings.tsv` show their complements and inflections.

The torsion-level construction distinguishes points killed by N from a point of exact order N. In Mellin integration and idele dilation the English *module* measures change of additive Haar measure. Its value can be positive real even where the surrounding text also discusses modules over rings. Both uses are indexed in `torsion-levels-and-idelic-moduli-readings.tsv`.

A standard polynomial remainder is the combination of standard monomials left by the specified elimination. In expressions such as 1/(p−1), a named difference in the denominator distinguishes the reciprocal from any subtraction outside it.

The postnominal-modifier records identify the noun and the passive participle by separate source offsets. They distinguish descriptions such as a lattice generated by vectors from the next action in a proof, and from a finite predicate such as the automorphisms lift.

The ordered-word readings distinguish products of operators, ordered cuspidal factors, sequences indexing theta lifts, and formal lists of letters. Chapter 70 defines the cuspidal use explicitly. A seed function supplies the input to derivatives or periodization. The occurrence ledger records each source offset and its reading in context.

In “orders of vanishing,” the native noun for multiplicity takes the plural directly. Chapter 111 supplies the vanishing object as a complement, chapter 249 locates the vanishing along an intersection, and the final chapter adds the multiplicities of the factors. See rh.2816.07, rh.5085.05 and rh.5865.04.
