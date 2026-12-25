# Literature decisions for Logibra version 1

**Cutoff · 24 December 2026, Pacific time.** This is the Step 38.1
review of the [agreed baseline](../PLAN.md#version-1-completion-check)
at `e3e04fd`. Keep that baseline. No new language profile cleared
admission. Revisit statistical syllogistic first after v1. Its thresholds
have a concrete interpretation that can be tested against existing
fraction comparisons. One sign in the published examples changes the
conclusion, so the transcription needs review before implementation.

This record covers the [candidates left after Phase 16](../PLAN.md#phase-16--moss-compatibility)
and earlier access gaps. It does not retire any required release check.
A source discovered later that affects correctness of a shipped operation
still warrants review.

## How to read the decisions

Apply [rule 7](../PLAN.md#rules-for-every-phase) to one construction at a
time. Identify an edition and its signs, syntax, scope, interpretation
and proof rules. Check that a procedure has a stated domain, resource
cost, termination or honest stopping rule, and a justified completeness
claim or explicit limit. Check the permitted combinations, including
the question and its denial. Require an independent way to distinguish
a successful inference from its nearest failure and a refusal. A published
result about another language can motivate an experiment. Transferring
it to Logibra needs a translation argument.

**Blocked** identifies a missing source or unresolved interpretation.
**After v1** identifies a separate design or implementation that the
baseline does not require. **Retain** keeps an existing profile with its
current limitations. Examples below are admission tests in prose.
They introduce no syntax.

## Statistical syllogistic

**Blocked for v1.** Thompson's [1986 paper](https://projecteuclid.org/journals/notre-dame-journal-of-formal-logic/volume-27/issue-1/Syllogisms-with-statistical-quantifiers/10.1305/ndjfl/1093636527.pdf#page=4)
(pp. 93–96, 99–100) treats a plain percentage as a lower bound. For
a nonempty finite subject class and a common context parameter σ,
*almost n percent* requires a share strictly above n − σ percentage
points. *Many more than n percent* requires at least n + σ. Equality
at the lower endpoint therefore matters.

Castro-Manzano's [2021 translation](https://revistas.javeriana.edu.co/files-articulos/UPH/38-76%282021%29/409571450011/index.html)
(discussion of Table 10 and conclusion) limits its treatment to a
fragment with σ below five. The [2024 tableaux paper](https://ceur-ws.org/Vol-3799/paper3PLP24.pdf#page=5)
adds explicit rules. PDF pages 5–6 give the translation, distribution
tests and branches. Pages 7–9 discuss existential import and relate
validity to closure. In particular, Corollary 1 goes from validity
in the statistical TFL calculus to a closed complete tableau. That
direction alone does not license accepting every closed tree as
evidence of semantic consequence under Logibra's readings.

### A sign that changes the answer

I checked Tables 5 and 9 on the rendered PDF pages as well as the extracted
text. Both tables say almost 27% of philosophers are unfriendly and
much more than 73% are strange. Read *much more* as Thompson's *many
more*, and *unfriendly* as the complement of *friendly*. With M for
philosophers, P for friendly and S for strange, Thompson's Syllogism 1
(p. 100) and Table 5 conclude that some strange individual is **not
friendly**. Table 9 concludes that some strange individual **is friendly**.
The row for *almost* in Table 7 also pairs a negative English predicate
with a positive sign. Do not silently choose a correction.

Take four philosophers and σ = 2. Three are strange and unfriendly.
The fourth is friendly and is not strange. The unfriendly share exceeds
25% and the strange share reaches 75%, satisfying both premises.
No strange individual is friendly. More generally the two shares sum
to strictly more than 100%, so the strange and unfriendly subsets must
overlap. If the first comparison were weak, one unfriendly person and
three different strange people could avoid overlap. That is a separate
endpoint test.

This check enumerates the 256 pairs of subsets of the four philosophers.
Each bit represents a person. It uses Python 3.10 or later and integer
comparisons only.

```sh
python3 -ESB - <<'PY'
from itertools import product

premises = negative = positive = 0
for friendly, strange in product(range(16), repeat=2):
    unfriendly = 15 ^ friendly
    if 100 * unfriendly.bit_count() <= 4 * (27 - 2):
        continue
    if 100 * strange.bit_count() < 4 * (73 + 2):
        continue
    premises += 1
    negative += bool(strange & unfriendly)
    positive += bool(strange & friendly)
print(premises, negative, positive)
PY
```

The output is `55 55 46`. Of the 55 pairs satisfying the premises, all
55 satisfy the negative conclusion and 46 satisfy the positive one.
This refutes the latter inference on the stated English reading. It
does not assess every rule in the paper.

**Reopen after v1** with a justified polarity map, the domain of σ,
endpoint rules, and an explicit import policy for an empty subject.
A small first target would translate rational thresholds on nonempty
finite classes into [exact share comparisons](exact-counting.md#asking-about-fractions).
Check the example, its denial and the equality boundary by direct
enumeration. Refuse an unspecified context. Reusing the arithmetic
would still leave the source tableau rules and their mixtures to justify.

## Other candidates

### Probability

**After v1.** Pfeifer and Sanfilippo's [probability propagation rules](https://arxiv.org/pdf/2008.10338)
(v3, introduction and Table 1) use conditional probability, including
zero-probability antecedents, and distinguish assumptions about
probabilistic existence. This is a substantive alternative to a ratio
of finite counts. Two individuals, one P, give a count share of one half.
Unequal probability weights can make P more likely than that. A future
profile would need explicit conditional assessments, a zero-mass policy
and independently checked bounds. Do not interpret a numerical level
as confidence in a proposition.

### Induction and abduction

**Blocked separately.** Castro-Manzano's [2024 conference abstract](https://iphils.uj.edu.pl/~trends-in-logic/booklet.pdf#page=67)
(p. 67) proposes using a proxy for Non-Axiomatic Logic with TFL tableaux.
That page does not supply a reproducible calculus for either operation.

- **Induction.** Observing a white swan leaves a second, black swan
  possible. A future profile must define the strength of a generalization,
  the effect of counterevidence, and how to check repeated observations.
- **Abduction.** Rain and sprinklers can each explain a wet lawn. Neither
  cause follows from wetness alone. Specify admissible hypotheses,
  consistency and how competing explanations are checked. The textbook's
  [omitted-premise method](missing-premise-priority-audit-2026-08-08.md#what-the-book-establishes)
  solves a different task. It does not establish which cause occurred.

### Defeasibility

**After v1.** Maher's [propositional defeasible logic](https://arxiv.org/pdf/cs/0405090)
(§2 and Theorem 5) has explicit defeaters and priorities and a linear
algorithm for the specified propositional theory. A priority that
defeats an approval after a hold would change how a [disputed payment](../bench/compare/dispute.md)
is answered. Current [named support](support.md) preserves both sides.
A separate profile needs priority and tie rules, a bound on grounding,
and replayable evidence for defeated conclusions. Test a tied and an
ordered conflict, then withdraw the higher-priority premise.

### Deontic operators

**After v1.** Ciabattoni and Rozplokhas give explicit input/output systems
in [Table 1](https://arxiv.org/pdf/2306.09496#page=2). Their weakening
of output lets an obligation to send a letter yield the weaker disjunction
of sending or destroying it. It supplies no standalone permission to
destroy it. Specifying a normative system, its exceptions, its treatment
of conflicting duties and a proof checker would be separate work.
[Modal TFL](modal-tfl.md) concerns possibility and necessity. No duty
operator is licensed by that profile.

### Time

**After v1.** Hampson and Kurucz study [one-variable temporal languages
with counting](https://arxiv.org/pdf/1407.1386) (v3, abstract and §1).
Their negative results depend on the language, timeline and domain
assumptions. They do not establish undecidability of every temporal TFL
fragment. Two events can each occur eventually without ever coinciding.
Choose a time structure and witness semantics before extending scope,
then test that example against a simultaneous pair. A session's edit
history by itself gives no logical semantics to *eventually*.

### Mass terms

**After v1.** Purdy's [variable-free logic](https://projecteuclid.org/journals/notre-dame-journal-of-formal-logic/volume-33/issue-3/A-variable-free-logic-for-mass-terms/10.1305/ndjfl/1093634400.pdf)
(pp. 348 and 357, Corollary 6) permits atomless interpretations and gives
a completeness result in its own language. Counting named portions of
water changes when a portion is split. A claim about the total quantity
can stay true. Specify a part structure, translation, and procedure for
mixed mass and discrete terms before transferring that result. Require
a split and recombination test.

### Unrestricted discourse anaphora

**Blocked beyond local binding.** Pratt-Hartmann's [2011 slides](https://web.stanford.edu/~icard/logic%26language/prattHartmann.pdf#page=39)
(PDF pp. 39–41) contrast restricted and general binding and show how a
third live variable can arise. The undecidability results concern specified
grammars. They settle neither discourse resolution nor every use of a
pronoun. [Scoped proterms](scoped-proterms.md#further-references) keep
their explicit lifetimes. If two readers each chose a book, a later
reference to it needs a rule identifying the antecedent and preserving
each reader's choice. Test different books and a shared book, reject an
ambiguous antecedent and justify termination for the combined grammar.
Collective plurals and implicit contextual restrictions remain outside it.

## Existing profiles and access gaps

**Retain the documented readings.** The checks below distinguish fresh
source inspections from earlier records and limited previews.

- **Quantities.** [Peterson 1979](https://projecteuclid.org/journals/notre-dame-journal-of-formal-logic/volume-20/issue-1/On-the-logic-of-few-many-and-most/10.1305/ndjfl/1093882414.pdf)
  (pp. 155–158) requires existential import to pass from *all* to *some*.
  [Thompson 1982](https://projecteuclid.org/journals/notre-dame-journal-of-formal-logic/volume-23/issue-1/Syllogisms-using-few-many-and-most/10.1305/ndjfl/1093883568.pdf#page=2)
  (pp. 75–76) treats *many* and *most* as lower bounds and *few* as
  an upper bound. I checked selected passages of these and Thompson 1986
  via indexed publisher text. [Peterson 1996](https://cdn.aaai.org/Symposia/Fall/1996/FS-96-04/FS96-04-011.pdf)
  (pp. 107–111) remains the source for the [Peterson profile](quantities.md).
  Every term needs an instance. Keep the empty-subject test and keep
  inherited quantity levels separate. Peterson 2000 remains unverified.
- **Szabolcsi.** In the [2025 account](https://revistas.up.edu.mx/topicos/article/download/2825/2770/10916#page=7)
  (§3.1.6, p. 351) the forms for *most* and *few* share a sign pattern
  and a below-half constraint. The 2008 book remains unavailable for
  checking. Before admitting either form, obtain distinct truth conditions,
  denials and a test at exactly half. The unspecified thresholds and
  [relational Table 8](numerical-relations.md#what-each-step-preserves)
  also remain blocked.
- **Murphree and relevance.** I could verify metadata for the
  [2020 numerical tableaux](https://doi.org/10.1016/j.entcs.2020.10.003)
  and the [2024 relevance abstract](https://link.springer.com/article/10.1007/s10849-024-09417-5).
  Neither full text was available for comparison. Retain the
  [1998 denial and used-premise check](numerical-terms.md#why-the-printed-tableaux-are-not-the-procedure).
  Test whether an unrelated premise could reduce 26 exceptions to 25
  before attributing a 2019 problem to the later paper. Keep the
  [2022–23 relevance rules](relevance.md#sources-and-choices) pending
  comparison of duplicate premise occurrences and unused flags.
- **Ordinary and scoped terms.** The [2018 tableaux](https://www.sa-logic.org/sajl-v4-i1/02-Castro-Manzano-Reyes-SAJL.pdf#page=6)
  (p. 34, Tables 3–5) include an explicit premise connecting the two
  comparisons in the speed example. Keep it explicit. For the textbook
  I relied on the [previous edition check](ordinary-tfl.md#what-the-sources-establish)
  and [page-specific binding record](scoped-proterms.md#source-distinctions).
  The [existence](existence.md#source-decisions) and
  [modal](modal-tfl.md#source-decisions) source decisions also stand.
- **Combinations and translations.** The [2023 synthesis](https://www.scielo.org.mx/pdf/signosf/v25n50/1665-1324-signosf-25-50-120.pdf#page=29)
  (§2.5, Figure 9, Table 7) gives [eight systems](synthetic-tfl.md#source-and-profiles).
  Adding statistical thresholds to any of them would require another
  argument. The [2026 Moss translation](https://revistas.um.es/daimon/article/download/466741/391831#page=17)
  (§3, pp. 125–126, Table 23) is already represented in the
  [eleven profiles](moss.md#what-the-translation-covers). Require an
  explicit declaration before reversing an opposite comparison.

## Additional leads

The [Diagrams 2026 programme](https://diagrams-conference.org/2026/programme/)
lists three relevant contributions. Keep all three after v1.

- The [Carroll diagrams abstract](https://link.springer.com/chapter/10.1007/978-3-032-34178-5_1)
  concerns another representation of numerical syllogisms. Check the
  full rules, correspondence of diagram regions with counts and independent
  replay before offering a new proof format.
- For [paraconsistent diagrams](https://doi.org/10.1007/978-3-032-34178-5_2)
  and [the Aristotelian cube](https://doi.org/10.1007/978-3-032-34178-5_12)
  I verified titles and publication records only. To compare the former
  with named support, check both signs and an unrelated claim during a
  conflict. For the latter, first check which oppositions survive an
  empty subject.

The [interpolation abstract](https://critica.filosoficas.unam.mx/index.php/critica/article/view/1466)
also suggests research after v1. A constructive operation would need to
produce an intermediate statement using shared vocabulary and check both
inferences on an identified fragment.

## Search record

I followed the existing guides' source lists and searched for *Term
Functor Logic*, *lógica de términos*, *abducción*, *silogística estadística*,
the candidate topics above and the titles behind earlier access gaps.
I checked publisher pages, conference proceedings and preprints.
Two additional Crossref searches covered 1 January 2024 through the cutoff.

- [Castro-Manzano's ORCID](https://api.crossref.org/works?filter=orcid:0000-0003-2227-921X,from-pub-date:2024-01-01,until-pub-date:2026-12-24&rows=100&select=title,DOI,published)
  returned eleven records. The 2025 date on *An intermediate term functor
  logic* led back to the [2019 journal issue](https://repositorio.ufc.br/bitstream/riufc/48566/1/2019_art_jmcmanzano.pdf)
  (p. 17).
- [Title search](https://api.crossref.org/works?query.title=term%20functor%20logic&filter=from-pub-date:2024-01-01,until-pub-date:2026-12-24&rows=12&select=title,DOI,published)
  supplied twelve ranked leads. Indexing and ranking can change.
  The review is selective. Unindexed work or a different vocabulary
  could change the result.

The [validation log](../LOG.md#step-381) records the checks on the
existing profiles. Passing those tests cannot settle a source ambiguity.
