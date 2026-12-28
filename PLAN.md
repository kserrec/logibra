# Term Logibra project plan

**Decision, 2026-12-19.** Build a proof-producing TFL language and a usable logic database.
Put the widest defensible **decidable** part of ordinary term logic in everyday use first.
Keep the richer published calculi on the roadmap with their own meanings and guarantees.
Success is a user being able to write a real argument, ask for all supported bindings, and
check *why* each follows, including when the inputs disagree or the search stops.

**[Release 1.1.0](#release-110) is published.** It includes the reviewed
project fingerprint checks and performance changes for Ubuntu 24.04
on x86-64. See the
[changelog](CHANGELOG.md) and [upgrade instructions](release/README.md#upgrading-from-100).

**[Phase 46](#phase-46--checking-a-complete-answer-from-another-rule-engine) is complete.**
The [decision](bench/certificates/decision.md) is to check this finite
graph by direct traversal. No further phase is scheduled. Reopen the
question only for a documented requirement that ordinary tools miss.

**[Phase 45](#phase-45--applied-business-rule-verification-at-northstar-supply) is complete.**
The [Northstar decision](bench/northstar/decision.md) is to keep
GoRules ZEN with indexed Python for these reviews and to stop this
adoption effort. The [independent review and repeat](LOG.md#step-4520)
found no qualifying gain.

**Phase 7 is complete through Step 7F.9.**
The [operation table](docs/ordinary-tfl.md#explicit-ocaml-operations)
links to the typed APIs and the [final checks](LOG.md#step-7f9).
Phases 17–21 are also complete as the intervening database milestones.

**Phases 22–25 are complete.** The [finite rule contract](docs/finite-rules.md)
and [uncertain facts example](docs/rule-alternatives.md) explain the
[named rule operations](docs/rules.md). The [support profile](docs/support.md)
includes integrity checks and keeps both sides of a dispute. See the
[final checks](LOG.md#step-253).

**Phases 8 to 10 are complete.** The [existence policies](docs/existence.md)
have separate model interpretations and checked proofs. [Counted
statements](docs/numerical-terms.md) follow Murphree's rules and keep
derivability separate from truth in a supplied model. The [quantity
systems](docs/quantities.md) of Szabolcsi and Peterson are selected
explicitly. Ordinary names and quantity levels keep their existing meaning.
Szabolcsi's subjective quantities stay blocked until the 2008 book can
be read.

**Phase 11 is complete.** [Exact monadic counting](docs/exact-counting.md)
decides Murphree's counts, Szabolcsi's counts, comparisons and fractions,
and Peterson's fractions and five quantities. The [final checks](LOG.md#step-116)
cover all four readings.

**Phase 12 is complete.** [Numerical relations](docs/numerical-relations.md#general-decisions)
support general decisions for aligned blocks, finite decisions and
checked local derivations. See the [final checks](LOG.md#step-123a).

**Phase 13 is complete.** [Modal TFL](docs/modal-tfl.md) preserves
the scope of necessity and possibility and checks indexed proofs
and countermodels for [selected arguments](docs/modal-tfl.md#supported-mixtures).
See the [final checks](LOG.md#step-133a).

**Phase 14 is complete.** [Relevance TFL](docs/relevance.md#checking-an-argument)
reports ordinary validity, the premises used by each proof and
whether the search settled relevance. See the [final checks](LOG.md#step-142).

**Phase 15 is complete.** [Synthetic TFL](docs/synthetic-tfl.md#running-and-replaying-the-example)
checks the two syllogistic forms and the relational proof across
eight profiles. See the [final checks](LOG.md#step-155) and
[independent review](docs/test-audit-synthetic.md).

**Phase 16 is complete.** The [Moss reader](docs/moss.md) translates
eleven source profiles, replays the evidence and distinguishes an
open question from a resource refusal. See the
[independent checks](docs/test-audit-moss.md#independent-comparisons).

**Phase 26 is complete.** [Modules and imports](docs/modules.md)
support multi-file rule programs with source locations through replay.
See the [reading club](docs/modules.md#questions-and-replay) and
[independent checks](docs/test-audit-modules.md).

**Phase 27 is complete.** [Project commands](docs/projects.md)
check the manifest and fingerprint the linked program and declared data.
[Clean builds and independent checks](docs/test-audit-projects.md) cover
relocation, changed inputs and configuration failures.
The [follow-up review](docs/test-audit-projects.md#phase-27-follow-up)
includes deep working directories, root types and work limits.

**Phase 28 is complete.** [Sessions](docs/sessions.md) support atomic
in-memory edits in the REPL and OCaml library. The [independent
comparison](docs/test-audit-sessions.md) covers recursive retraction,
proof locations, budget boundaries and failed edits.
The [follow-up review](docs/test-audit-sessions.md#phase-28-follow-up)
checks history independence, simultaneous rules, retained snapshots
and the cost of edits that invalidate cached results.

**Phase 29 is complete.** [Saved evidence](docs/evidence.md) binds 52
operations to exact inputs. [Command-line replay](docs/command-line.md#saving-and-replaying-evidence)
can check a record against an independent request or its embedded sources.
[Final checks](LOG.md#step-293) include tampering, coverage and byte limits.
The [follow-up review](docs/test-audit-evidence.md) adds frozen examples,
independent input and proof edits for all 52 operations, and precise
checks of replay limits and diagnostics.

**Phase 30 is complete.** [Explanations](docs/explanations.md) trace
premises, bindings, rule parents and countermodels in the REPL, file
command and JSON engine. [Checks and limits](LOG.md#step-302).
The [follow-up review](docs/test-audit-explanations.md) covers proof
selection through identities, scoped source locations and the tests
that compare displayed evidence to native results.

**Phase 31 is complete.** [Program tests](docs/program-tests.md)
keep assertions separate from facts and compare answers and checked
proofs against [versioned snapshots](docs/program-tests.md#answer-and-evidence-snapshots).
See the [checks and review](LOG.md#step-313).
The [follow-up review](docs/test-audit-programs.md) covers malformed
snapshots, exact limits and the distinction between refused queries
and negative answers.

**Phase 32 is complete.** [Rule plans](docs/rules.md#inspecting-a-rule-plan)
show which rules run together and how many assignments each can try.
Indexing atomic operands reduced median time by 30.9–36.4% on the
three [recursive workloads](docs/database-planning.md#replaying-a-rule-round).
See [the checks and review](LOG.md#step-323).
The [follow-up review](docs/test-audit-indexes.md) covers altered
proofs, verification limits, assignment counts and allocation costs.

**Phase 33 is complete.** [Operational safety](docs/operational-safety.md)
covers resource limits, cancellable OCaml calls, command deadlines
and recovery after rejected input. See [the review](LOG.md#phase-33-review).
The [follow-up review](docs/test-audit-operations.md) covers worker
lifetime after supervisor loss, transfer costs, the resource limits
and repeated cancellation.

**Phase 34 is complete.** [Typed CSV and JSON imports](docs/data-import.md)
preserve record and field origins. [Versioned embedding](docs/embedding.md)
supports repeated queries and proof replay. See the [review](LOG.md#phase-34-review).

**Phase 35 is complete.** The [formatter](docs/command-line.md#format)
checks each changed result. The optional [language server](docs/editor.md)
provides single-file diagnostics, readings, navigation, completion and formatting.
See the [checks and independent review](LOG.md#phase-35-review).
The [editor follow-up](docs/test-audit-editor.md) covers relation roles,
message limits, repeated edits, cached readings and two-buffer Neovim use.

**Phase 36 is complete.** The [offline examples](examples/README.md)
include a versioned path module and replay all 52 evidence operations.
See the [checks and independent review](LOG.md#phase-36-review).

**Phase 37 is complete after extended validation.** The [comparative trials](bench/trials/README.md)
cover eligibility, recursive routes and missing credentials across twelve
revisions. See the [checks and independent review](LOG.md#phase-37-review).
The [follow-up review](docs/test-audit-trials.md) checks reproducibility,
measurement choices and detection of incomplete or stale results.
The [extended assessment](bench/compare/README.md) covers policy changes,
explanation checks, scale, engineering effort and the remaining adoption hypotheses.
The [payment follow-up](bench/compare/dispute.md) distinguishes a valid
proof from all sufficient reasons for a decision.

**Phase 43 is complete locally.** The [cumulative review](bench/performance/phase43.md)
matched Step 39.1 on 1,108 comparison rows and 144 fresh requests.
All eight private prototypes saved allocation on selected cases.
Each changed compiler identity and none qualified for integration.
The [follow-up review](bench/performance/phase43-audit.md) matched
216 requests across ten builds in three passes and reproduced all
1,670 per-metric decisions. It tightened checks for changed binaries
and incomplete reports. Keep the release solver and limits.

**Step 44.1 is complete locally.** The [source traversal trial](bench/performance/traversal.md)
cut warm hover time by about 70% and definition time by about 60%
on two 48 KiB comment workloads. The repeated-edit memory control
exceeded the noise ceiling. Keep the index experimental.

**Step 44.2 is complete locally.** The [JSON rendering trial](bench/performance/boundary.md)
reduced allocation by about 71% for a tiny reply and 81% for
a 512-statement reply. Both timing controls exceeded the noise
ceiling. Keep the current writer.

**Step 44.3 is complete locally.** The [integration comparison](bench/performance/integration.md)
reproduced 60 complete, four partial and ten refused scale cases,
all 6,528 historical observations and the new seeded cases. Both
exports recovered through 7,750 exchanges apiece. No optimization
has qualified for strict v1.

**Step 44.3a is complete locally.** The [editor recheck](bench/performance/editor-recheck.md)
resolved the repeated-edit memory control. The private index raised
peak resident memory by about 9.2% in both orders. Server peaks
stayed within the margin and small-call timing remained inconclusive.
Keep the installed editor.

**Step 44.3b is complete locally.** The [UTF-8 trial](bench/performance/utf8.md)
saved 16.59% and 18.39% of allocation on the tiny and large JSON
replies. Peak resident memory rose about 6% for two large engine
requests and 19% for JSON output in the REPL. Keep the current writer.

**Step 44.3c is complete locally.** The [integration repeat](bench/performance/reintegration.md)
matched all 134 earlier native outcomes and 7,168 history observations.
Both releases passed 60 fresh native requests, 640 new history
observations and 7,750 stress exchanges apiece. The six dense SQLite
timeouts at 256 nodes remain operational stops. No optimization retained.

**Phase 44 and Milestone XI are complete locally.** The
[final comparison](bench/performance/confirmation.md) reproduced the
published tag, installed clients, 1,108 cumulative rows and all
8,448 history observations. Both long gates passed. Four separate
builds yielded identical measured executables. All 96 timing comparisons
per reference were inconclusive. Keep the release implementation,
fingerprint checks and public limits. No further step is scheduled.

**Step 44.4a reviewed that decision locally.** The
[follow-up](bench/performance/reliability.md) found wrong answers in
both private joins and confirmed the release on all 72 cases. Retire
the original 40.5 and 40.6 candidates. All three focused safety runs
exceeded the one-second CPU assertion. Keep the threshold and work
limit. The next engineering priority is profiling repeated term
printing in those searches. No kernel change was made or scheduled.

**Step 44.4b is complete locally.** The [short-search trials](bench/performance/short-search.md)
found a private bounded writer cut median paired CPU time by
28–37% on both hard inputs. Reject the structural cache. Neither
control reproduced the earlier overruns. Step 40.2 separately
matched all 72 new rule cases. Keep the installed code. Integration
requires allowing new compiler IDs and fresh project approvals.

**Step 44.4c is complete locally.** The user approved new compiler
identities while keeping project approval checks mandatory for
saved pins. The [integrated changes](bench/performance/adoption.md)
cut CPU by 29–30% on the two hardest fixed searches and about 30%
on the warmed eight-node path. Both long comparisons passed. Keep
historical overruns open and require fresh approval after upgrading.
No limits, saved approvals or published artifacts changed.

**Step 44.4d is complete locally.** The [wider check](bench/performance/rollout.md)
reproduced the integrated archive twice, all 254 application cases
and 536 edit histories. CPU gains held on the eight-node path and
cycle. Dense graph and catalog CPU results were inconclusive. All
648 fixed searches stayed under one second on this host, including
both controls. Keep earlier failures open. This concludes the
post-integration performance review.

**Step 43.10 is complete locally.** The [synthetic trial](bench/performance/triples.md)
skipped over 96% of attempts with 24 distractions before a proof
or a miss. Checking the late proof allocated 63.27% less. Timing
remained inconclusive and the compiler fingerprint changed.
Keep the release solver.

**Step 43.9 is complete locally.** The [relevance trial](bench/performance/flags.md)
reduced analysis allocation by 13.99% and 9.29% at four and eight
copies. Serialized replay saved under 3%, timing remained inconclusive
and the compiler fingerprint changed. Keep the release solver.

**Step 43.8 is complete locally.** The [counter transition trial](bench/performance/transitions.md)
saved 5.37% of ask allocation at bound 32. Two small cases allocated
over 7% more, the repeat flagged slower replay and the compiler
fingerprint changed. Keep the release solver.

**Step 43.7 is complete locally.** The [saturation trial](bench/performance/pairs.md)
reduced allocation on two bounded misses by 13.79% and 38.92%.
Timing remained inconclusive, one process slowdown needs investigation
and the compiler fingerprint changed. Keep the release solver.

**Step 43.6 is complete locally.** The [cancellation trial](bench/performance/cancel.md)
preserved the 500,000-visit stop with two search calls on the long
chains. Keep the release solver. Two short cases exceeded the
allocation regression threshold, timing was inconclusive and the
compiler fingerprint changed.

**Step 43.5 is complete locally.** The [finite rank trial](bench/performance/ranks.md)
cut allocation by 63.72% on visits and 59.19% on counted relations
at size three. Both timing comparisons remained inconclusive and
the compiler fingerprint changed. Keep the release solver.

**Step 43.4 is complete locally.** The [remaining procedures](bench/performance/profiles.md)
showed six distinct costs on 18 individual cases. The three most
expensive came from finite interpretation handling, optional proof
display and saturation. Keep the release implementation.

**Step 43.3 is complete locally.** The [state lookup trial](bench/performance/states.md)
cut allocation by 59.3% at the sharp six-credential bound. The
search queue stayed the same size. Calibration noise and the changed
compiler fingerprint block adoption. Keep the current solver.

**Step 43.2 is complete locally.** The [private prototype](bench/performance/lazy.md)
generated two columns instead of 16,384 on the open 13-credential
question, with identical evidence and work. Keep the existing solver.
The timing rule did not clear both targets, some controls slowed down
and the compiler fingerprint changed.

**Step 43.1 is complete locally.** The [exact counting profiles](bench/performance/regions.md)
put 99.73% of CPU in matrix generation for the open 13-credential
case. The sharp bound at six credentials spent 50.94% in search
and 47.44% checking the proof. Keep the current limits.

**Phase 42 is complete locally.** The [application histories](bench/performance/history.md)
matched fresh evaluation across 6,528 events. Exact repeats reused all
rule passes. Across changed histories, 8,432 reevaluated passes after
a changed read had a saved counterpart. The four measured edits
allocated more than fresh evaluation of their destinations.
[Selective reuse](bench/performance/suffix.md) recovered 3,072 passes,
only 200 of which still had body reads. [Reusing a compiled project](bench/performance/project.md)
cut allocation per checked answer by 7.22% to 17.30% but increased
live words by up to 28.09%. Neither experiment established a speedup.
Both changed compiler identity. Keep the current implementation.

**Phase 41 is complete on the feature branch.** The [signed catalog measurements](bench/performance/signed.md)
put 73.33% of scan CPU in preparation on conflict 64 and 1.32% on
alternating people 64. On the latter, repeated base search and source
replay took 39.02%. The [private preparation trial](bench/performance/shared.md)
saved 66.22% of scan allocation on conflict 64 and 2.43% on people 64
at identical work and proof bytes. Its compiler ID differs. The
[base search trial](bench/performance/base.md) reduced allocation
but changed equality and hash-table lookups on compiled objects.
Reject that variant. The [replay breakdown](bench/performance/replay.md)
put 96.59% of replay CPU in semantic verification on people 64 and
52.62% in proof decoding on conflict 128. [Reusing a checked base](bench/performance/checker.md)
reduced replay CPU on people 32 by 17.52% and 17.17% in two orders.
Keep the experiment private given adverse timing signals on 15 other
cases and a different compiler ID. The [direct string reader and
phase review](bench/performance/codec.md) found 29.91% lower replay
allocation on conflict 256, a small peak increase and inconclusive
timings. Keep the reader private. The [follow-up review](bench/performance/phase41-review.md)
confirmed the six decisions across 512 additional catalogs and
corrected the offline readers. All Phase 41 experiments leave the
release implementation in place. Pushed through Step 41.6a to
`origin/feature/project-fingerprints` by request. No promotion or release.

**Phase 40 is complete on the feature branch, with private results only.** The [performance baseline](bench/performance/baseline.md)
identifies repeated rendering of ground keys in recursive support. The
[independent checks](bench/performance/review.md) confirm the allocation
estimate. The [private prototype](bench/performance/ground.md) removes
51.68% of path-8 solve allocation with the same work and proof bytes.
The changed compiler fingerprint prevents strict v1 integration.
The [rule comparison](bench/performance/rule-oracle.md) now checks
830 selections and detects all five deliberate traversal errors.
The [private binding plan](bench/performance/bindings.md) saved a further
21.81% of solve allocation on path 8. The [private join](bench/performance/joins.md)
reduced visits from 4,608 to 168 and solve time by about 90% relative
to that plan. The full pipeline timing was inconclusive.
[Propagating new support](bench/performance/delta.md) reduced visits
from 168 to 28 and solve allocation by another 15.78%. Both timing
comparisons were inconclusive. The [phase review](bench/performance/capacity.md)
measured a cumulative 12.42–13.31× speedup for the checked path-8
round trip. Normal work limits still refused all larger cases. Dense
32 also reached the evidence traversal limit with extra work.
The [follow-up](bench/performance/phase40-review.md) favors the
simpler 40.5 prototype. Step 40.6 solved three further cases faster
but cleared the full-call threshold on none. Relocation alone can
move peak residency by over 5% on this host. The catalog memory
alert and compiler ID constraint remain open.

**Step 39.1 is available on the development branch.** Project questions,
export and supplied replay can [require a specific build](docs/projects.md#checking-a-saved-fingerprint).
See the [validation record](LOG.md#step-391). This option is outside the 1.0.0 release.

**Phase 38 is complete.** The [literature review](docs/v1-literature.md)
keeps the agreed version 1 scope. The [manual](docs/v1.md) and
[Ubuntu bundle](docs/distribution.md) cover installation, project execution
and replay. See the [release checks](LOG.md#step-384).

[Term Logibra 1.0.0](https://github.com/kserrec/logibra/releases/tag/v1.0.0)
is published. The [download checks](LOG.md#step-385-publication) passed
on Ubuntu 24.04 x86-64.

Phases 1–5 shipped
as development features. Step 6.1 repaired the relational witness error in A.
Steps 6.2–6.4 established a decision for B and the general case of coupled
singleton assignments. Step 6.5 prevented the ground query from dropping
quantity levels. Steps 6.6–6.9 established the language boundary, checked
atomic answers and replay. Language changes and examples marked as targets
remain pending.

The [project rename](LOG.md#2026-12-19) is complete.

| Checkpoint | What a user can do | Work in execution order |
|---|---|---|
| Current development build | Load a file, ask a ground question, inspect evidence, reload and diagnose source errors | 1–5 delivered, with the qualifications below |
| Trust the first answers | Check a signed classification, including complements and singulars, without a false witness or a hidden conflict | 6, 7A |
| [First usable database](#phase-19--first-end-to-end-database) | Ask which named objects satisfy a compound description, with evidence for each answer | 17–19 |
| Connected facts | Ask who relates to whom, distinguish roles, and combine queries without inventing missing people | 7B, 20–21 |
| [Expressive TFL](#a-running-test-of-the-design) | Reason with compound statements, quantified relations, scoped proterms and more than two participants together where justified | 7C–7F |
| Programmable database | Derive reusable, terminating rules and diagnose integrity violations | 22–25 |
| Published extensions | Select and compare explicit systems without changing ordinary TFL | 8–16 |
| Product and release | Scale to projects, explain, test, integrate, compare and install | 26–38 |

Phase numbers are stable references for existing documentation. Follow document order.
Former Phase 7 is split into 7A–7F. Each checkpoint should be useful in its own right.
The [version 1 completion check](#version-1-completion-check) covers all milestones.
The former regulatory, human-study and publication roadmaps remain retired. Preserve their
evidence. [PLAN-ARCHIVE.md](PLAN-ARCHIVE.md) and Git history record past work.

## Milestone I — Review of delivered Phases 1–5

At [8bd04a6](https://github.com/kserrec/logibra/commit/8bd04a6),
[CI passed](https://github.com/kserrec/logibra/actions/runs/50554565763) on OCaml 4.14.5,
including a normal install without test/network packages and an installed `tfl` smoke test.
The 26 [conformance examples](data/conformance/core-0.1.json), 62 literature cases,
adversarial suites, and [historical 884,000-input comparison](docs/differential-report.md)
are valuable regression evidence. Agreement measures fidelity to the frozen engine.
A semantic counterexample takes precedence over agreement.

| Delivered | Keep | Boundary exposed by review |
|---|---|---|
| 1 · [Core contract](docs/core-language.md) and [mechanics](docs/port-spec.md) | A versioned grammar, canonical forms, executable examples and explicit limits | At review, §§8–10 overstated categorical completeness and indirect soundness on the cases below. |
| 2 · [Runtime](lib/tfl/runtime.mli) and [JSON lines](docs/runtime-api.md) | Whole-program validation, abstract compiled values, evidence and reasons for incomplete search | `Yes / No / Unknown` carries at most one support. Proof line numbers and parents do not identify original source occurrences. |
| 3 · [Files and CLI](docs/command-line.md) | Bounded UTF-8 loading, installed command, human and machine outputs with distinct exit statuses | A successful file check establishes compilation. It does not establish consistency or eligibility for every operation. |
| 4 · [REPL](test/test_tfl_command.ml) | Failed reload preserves the prior program. Session tests exercise both interfaces. | Reload is a good reference for later incremental evaluation. There is no need to optimize it yet. |
| 5 · [Spans](lib/tfl/source.mli) | Shared half-open Unicode code-point positions and multi-error reports | Program entries have spans. Nested binders, relation roles and proof premises will need their own source mapping. |

Keep the 2026-08-11 inference and description work limits, 08-16 deterministic
robustness checks and 12-19 dependency refresh.

### Maintenance — 2026-12-19 project rename ✅ COMPLETE

The GitHub repository, checkout and installed package now use `logibra`.
The [migration record](LOG.md#2026-12-19) covers the engine rename, the
runtime schema change and verification. The complete Phase 5R and 5S checklist
is in `PLAN.md` at local commit `c353f52`.

The OCaml library is `Tfl`, the JSON-lines engine is `logibra-engine`,
the human command is `tfl` and the language is TFL.

### Findings at the review commit

Send each line independently to the built `logibra-engine` process. These examples reproduce
errors at the review commit. The interpretations below follow the repository's
[model evaluator](test/semantics.ml), including empty classes, complements relative to the
domain, denoting singleton names, and left-to-right object quantification.

**A. An indirect proof created an object that need not exist. Repaired in Step 6.1.**

```json
{"cmd":"query","program":"±s*+(R−A+B)","query":"+B+B"}
{"cmd":"consistency","program":"±s*+(R−A+B)\n−B−B"}
```

Observed `yes` by indirect proof and `inconsistent`. Take one individual s, empty A and B,
and an empty three-place R. For every A there must be some B related in the indicated
way. With no A, that condition holds and no B exists. The trace adds `+B+B'` by
`Anchor`. [Relational.pronominalize](lib/tfl/relational.ml) walked later existential
objects without remembering the preceding universal. [Derive.refute_set](lib/tfl/derive.ml)
inserted the resulting unconditional anchor. Even with nonempty A, different A's can need
different B's.

After Step 6.1 the two requests above return `resource_limit` and `undetermined`
respectively. The first exhausts the default search budget. Neither supplies a proof.

**B. The atomic closure missed a consequence of singleton coverage.**

```json
{"cmd":"check","premises":["−(−a*)+b*","+X+Y","+X−Y"],"conclusion":"−(−X)+X"}
{"cmd":"query","program":"−(−a*)+b*\n+X+Y\n+X−Y","query":"−(−X)+X"}
{"cmd":"consistency","program":"−(−a*)+b*\n+X+Y\n+X−Y\n+(−X)+(−X)"}
```

Observed `invalid`, complete `unknown`, and complete `consistent`. Everything outside
a belongs to b, so there are at most two individuals. An X that is Y and an X that is
non-Y must be different. They exhaust the domain, so everything is X. The answers should
be `valid`, `yes` and `inconsistent`. This requires no assumption that different names
denote different people. Independent enumeration gave four labelled two-element models
and none of any other possible size, all satisfying the conclusion.
The original [closure](lib/tfl/decide.ml) merged points forced to carry a specific
name. Each point could individually choose a or b. The procedure missed the need for
a single assignment satisfying **all** those choices together.

Step 6.2 temporarily withheld a decision on these three requests. Step 6.4
gives `valid`, complete `yes` and complete `inconsistent`. The refutation
accounts for every way to fit three incompatible witnesses into at most
two individuals. Without the covering premise a three-person model works.

Both original errors also occur in the frozen JavaScript implementation.
Its [separate model evaluator](engine/oracle.js) gives the one-element countermodel in A
and no countermodel through the proved bound of two in B. At review, the indirect
[model tests](test/test_oracle.ml) used a [generator](test/gen.ml) with one object per
relation, even when nested. Step 6.1 added a separate two-object indirect suite.
Random categorical cases do not guarantee the coverage pattern in B.

### Other behavior the design must account for

- **Contradictions.** With `±a*+P` and `±a*−P`, asking either separately returns `yes`.
  So does unrelated `+Z+Z`. This is classical explosion, where an inconsistent premise
  set entails anything. [Program.query_prop](lib/tfl/program.ml) returns on the first
  success. Simply running it twice would make unrelated facts look disputed.
- **Vocabulary.** `−A−A` and `−(−A)+A` allow only the empty domain. Querying a fresh
  denoting `n*` makes both `±n*+P` and `±n*−P` succeed separately. Fix the vocabulary
  before consistency checking. A database lookup must not silently add existence.
- **Mixed programs.** `−A+B` and `+A+A` yield `yes` for `+A+B`. Append `+C^1+D` and
  even the stored `−A+B` gets numerical `unknown`. Appending a relation to an atomic
  program can move the entire query to bounded search. A mixed level and fixed-wild
  program can compile yet fail at query time. This is a consequence of whole-argument
  dispatch in [Decide.check_argument](lib/tfl/decide.ml). Dropping inconvenient premises
  could miss a contradiction or a bridge between terms.
- **Levels.** On `−S−P`, querying `+S^2+P` originally returned `no`, method
  `PZ`, complete. [Infer.contradictory](lib/tfl/infer.ml) rebuilds at level
  zero. The fallback checked `−P−S` and the runtime reported the supporting
  method. Step 6.4 discarded a result from a different method. Step 6.5
  prevents the level-erasing attempt itself, including when numerical
  premises would keep both attempts on the same method.
- **Equivalence.** For `+a+a` and `−(−a)+a` the current `equivalence` operation
  returns complete `true` by truth table. Argument checking from the first to the
  second returns `invalid`. [Program.statement_model](lib/tfl/program.ml) reads
  lowercase atoms over a single individual. In a two-person class model with only
  one member of a, existence holds and universal coverage fails. Both results fit
  their respective meanings. Using one as a rewrite in the other would be unsound.
- **Documentation.** Step 6.6 reconciled [the architecture](ARCHITECTURE.md)
  and [the language reference](docs/core-language.md). The ground query
  stops at the first proof, including P/Z. The runtime returns a proof for
  each description and marks the list incomplete. The
  [archive](PLAN-ARCHIVE.md) preserves earlier delivery records.

## What counts as TFL coverage

A **dyad** pairs two signed parts. A sentence can contain nested dyads, including a
relation with three or more participants. Relational arity counts participants. It does
not count dyads. A **compound term** describes one thing with several properties.
A **compound statement** connects entire claims that can have different witnesses.
Neither distinction may disappear in parsing, normalization, proof or explanation.

Use Sommers & Englebretsen, [*An Invitation to Formal Reasoning*](https://www.routledge.com/An-Invitation-to-Formal-Reasoning-The-Logic-of-Terms/Englebretsen-Sommers/p/book/9780754613664)
(2000, printed pagination, [edition fingerprint](docs/missing-premise-priority-audit-2026-08-08.md))
as the starting point. The following sections were checked against the book for this
review. Keep source notation, our transcription and the intended reading side by side.
Examples in prose describe goals. They do not reserve new syntax.

| Construction and source | What exists | Required discriminator |
|---|---|---|
| Signed dyads, complements, singulars and identity · ch. 3 §§16–23, ch. 5 §§8–10 | A/E/I/O, `(−T)`, `*`, fixed `±`, identity chains | Distinguish no A is B, some A is non-B, and the complement of a whole term. Try empty A, coincident names and explicit difference. |
| Compound terms · ch. 3 §§18–19, ch. 4 §11 | Signed intersections, positive flattening, `Simp`, `Add`, substitution | One red non-tall individual vs two witnesses. Complement of an intersection vs intersection of complements. |
| Compound statements · ch. 4 §§1–7, ch. 7 §§1–9, 16–17 | Bracketed terms, some statement inferences and a special one-world equivalence test | Prove a conditional from whole claims, reject affirming its consequent, distinguish independent existentials from one shared witness. |
| Pairing and scope · ch. 4 §§8–16, ch. 8 §7 | Ordered objects, some guarded passives, permutation suffixes through nine participants | Preserve actor, object and scope in dyadic expansion, passive, associative shift and simplification. Every reader chose a book need not mean they chose the same book. |
| Proterms · ch. 4 §17, ch. 6 §§8–9, ch. 8 §8 | A prime is a fixed constant. Indirect search separately creates temporary witnesses. | Distinguish “that barber”, “some barber … that same barber”, “every barber shaves himself”, and “every barber shaves someone”. |
| Bounded denotation · ch. 4 appendix §§18–20 | No assumption that the fixed name convention implements contextual restriction | Keep a contextually restricted group distinct from a singleton, an unrestricted class and a list of database names. |

The book distinguishes four kinds of markers (pp. 103–107). Pairing identifies which
terms fill which roles. Pronominal marking refers back to a denotation. Unique denotation
singles out one individual. Restriction narrows a class in context. Test each separately.
The current `Boy'` gets no implicit `Boy` membership, as [tested](test/test_anaphora.ml).
A shared superscript in the book can tie occurrences together while subscripts indicate
different roles. The book's internal pronoun elimination can even repeat a role index
(ch. 6, p. 156). Today's `R₁₁` is a name, since the suffix is not a permutation.
Do not reinterpret old inputs. First recover the meaning, then choose a source-compatible
notation or an explicitly versioned alternative.

### Where completeness is realistic

For the database, require an algorithm that terminates and decides the specified question
for every admitted input given sufficient resources. An implementation may stop early
under a stated limit. A terminating search with a line cap alone proves no completeness.
Keep useful, independently sound proof search available outside the decision fragment.
Refuse unsupported constructions explicitly. Never label a fragment undecidable just
because a procedure or a proof of completeness is missing.

Keep three claims separate in every release. **Source fidelity** says which TFL rule
and side conditions were implemented. **Soundness** requires that the rule preserve
truth under the chosen interpretation. **Decision completeness** requires a terminating
way to settle every admitted question. A model procedure can meet the third requirement
without supplying a natural TFL derivation for every positive answer. To claim the
calculus itself is complete, also show how every valid case obtains a derivation there.

- [Pratt-Hartmann & Moss, Theorems 6.3 and 6.12](https://arxiv.org/pdf/0808.0521)
  show that validity for their R† and R∗† languages is decidable (ExpTime-complete)
  while no finite set of their syllogistic rules is both sound and complete for those
  languages. This qualifies [the historical survey §1.1](docs/expressiveness-literature.md).
  Neither theorem transfers automatically to Logibra. Use natural TFL derivations where
  available and a checked semantic decision certificate where needed. Label which judgment
  has been established.
- [Grädel, Kolaitis & Vardi](https://doi.org/10.2307/421196) establish a finite-model
  bound for two-variable first-order logic. This gives a promising **test for admission**
  of binary TFL with complements, nesting and local binding. Show a meaning-preserving
  translation of the actual grammar and denied query first. Worst-case cost matters.
  A theorem about two variable symbols says nothing by itself about a two-place relation
  used with three independently live individuals.
- [Pratt-Hartmann, Theorems 15–17](https://personalpages.manchester.ac.uk/staff/ian.pratt/papers/nat_lang/hst.pdf)
  separates restricted from general anaphora and shows a further risk with ditransitives
  in specific grammars. Neither forbids all proterms. Admit explicit, locally checkable
  dependencies first. For higher arities compare [uniform one-dimensional fragments](https://arxiv.org/abs/2404.03377)
  only under their actual quantifier and equality restrictions.
- [Castro-Manzano & Reyes-Cárdenas, Tables 3–7 and §2.1](https://www.sa-logic.org/sajl-v4-i1/02-Castro-Manzano-Reyes-SAJL.pdf)
  supply example inferences and a calculus comparison. Verify each reading, role and
  side condition independently. Correspondence between proof systems alone does not
  certify a terminating decision method for our inputs.

### A running test of the design

Keep this example in view from 6.6 onward. Ada is a reader outside the staff.
Every such reader chose a book and kept **that same book**. Can we establish that Ada
kept a book she chose, even if we cannot say which book? The intended answer is yes.
The following is a proposed semantic check for the rule, independent of surface syntax.

```text
∀x ((Reader(x) ∧ ¬Staff(x)) →
    ∃y (Book(y) ∧ Chose(x,y) ∧ Kept(x,y)))
```

One occurrence of the existential quantifier binds both object positions. Its scope
lets each reader choose a different book. The rule allows a reader to choose two books
and keep only one. Requiring her to choose a book and keep every book she chose
would exclude that case. Only two variable symbols are needed here,
even with the complement and co-reference. The same holds for the denied conclusion
with Ada represented by a singleton. This illustrates why the two-variable route is
worth testing. A rule about x giving y to z, followed by z returning y to x, keeps
three participants in play. It needs a separate justification. Do not impose the
two-variable restriction on the entire language.

## Rules for every phase

1. **Preserve the language.** TFL classifications already act as rules. Keep predicates
   and propositions in term positions. Identify core syntax, named logical extensions,
   query-only forms and host operations separately. Freeze spelling, scope, errors,
   reading, normalization, proof behavior and compatibility before accepting syntax.
   English never decides a verdict. Keep `core-0.1` readable. Document corrections to
   wrong results explicitly. Use a new version for changed meanings or incompatible APIs.
2. **Open world.** Failure to establish a claim is never a proof of its contradictory.
   No implicit closed world or negation as failure in version 1. For each side distinguish
   established, shown not to follow, and unresolved. Track consistency and answer-set
   coverage separately. Do not conflate `invalid` for an argument with `no` to a query.
3. **Separate domains.** A finite list of names to try does not limit the people or things
   a model may contain. A supplied finite *universe* explicitly limits them but leaves
   unknown predicates and relations open. Evaluating one completely specified structure
   is a third operation. A bound on a search is none of these. Record the chosen semantics
   on the result. Never silently assume different names denote different individuals.
4. **Keep evidence specific.** Record source occurrence and span, formal conclusion, rule,
   parents, assumptions, substitutions, profile and procedure. Distinguish derivations,
   semantic certificates, countermodels and diagnostics. Recheck a countermodel against
   the original premises and goal. Exhausting a sample cannot certify entailment.
5. **Keep modules small.** Keep [syntax](lib/tfl/ast.ml), source locations and validation
   separate from inference. The compiler resolves names and scope. Pure reasoning modules
   consume checked input. The runtime selects an eligible procedure, coordinates budgets
   and builds answers. The CLI, REPL and JSON adapters render the same result. No file,
   terminal or protocol logic in the calculus. Use a plain OCaml function or variant
   until a second real use justifies more machinery. No parallel parser, general plugin
   framework or speculative solver dependency.
6. **Bound new work at introduction.** Charge branching, normalization, witnesses, proof
   growth, joins and output before expansion. Share a deterministic request budget.
   Test exhaustion and recovery. Keep unsupported input, limits, cancellation, internal
   errors and logical results distinguishable. Phase 33 consolidates existing protections.
7. **Admit one construction at a time.** For each profile record edition/pages, notation,
   corrections or access gaps, accepted grammar, interpretation, proof rules, procedure,
   termination and completeness argument or limitation, complexity, and allowed mixtures.
   Include a worked proof, a nearby non-entailment with countermodel where applicable,
   and a rejected or limited case. Validate the *combined* program, query, negated query
   and any rule outputs. Preserve every feature that matters in identity keys. A new
   combination needs its own justification even if both components are decidable.
   A caller requiring an exact decision must get that guarantee or a specific refusal.
   Never silently switch such a request to incomplete proof search.
8. **Measure usefulness.** Record a small end-to-end workload and success criteria before
   each database increment. Measure correctness, completed and refused queries, proof
   size, work and time separately. Phase 37 makes the comparative claims.

### Working a step

This is a multi-pass roadmap. **`$next` executes one numbered Step**, then verifies,
records evidence, commits that step and stops. Use document order, skipping only an
explicitly blocked dependency. Record the reason and the next independent step.
A Phase groups steps. Do not start the whole phase. Earlier phase-sized instructions
refer to one pass here. Split a step in this plan before implementation if it cannot
be completed and checked in one pass. There is no third work tier.

- When a later step says “one per family” or similar, the preceding design step must
  name the first case and give each additional case its own numbered step and check.
  A design step ends with a reviewable decision, examples, exclusions and a falsifiable
  acceptance check. An unresolved question gets a concrete discriminator and a blocked
  status. Never implement an arbitrary reading to clear a step.
- An implementation step delivers the named behavior, focused positive and adversarial
  tests, relevant suite, contract updates and evidence for its check. Update the status
  and next step here. Each phase's acceptance is cumulative. For defect repairs, name
  the cause first, cover the class, and finish with independent review.
- Before reporting a phase complete, finish its tests and independent review, include
  every step and review fix in order, and push to `origin/next`. Verify the remote
  commit and passing GitHub CI for that commit. Promotion to `main` is separate.
- When existing inference behavior changes, run the full suite and both long gates
  (`test/test_oracle.exe -- -n 20000` and `test/test_differential.exe -- -mass` via
  `opam exec -- dune exec`). Preserve the frozen JavaScript reference. Explain each
  intentional divergence with a small witness and independent expected result, count it
  and test a nearby unchanged case. Never skip a whole family to obtain agreement.
  For new semantics add an independent check. Report exact enumeration, sampled cases,
  unmodeled shapes and refusals separately. Interface-only work needs no long inference
  runs unless it changes results or the specific step explicitly calls for them.
- Prefer extending the existing offline harness. Keep historical translation clients and
  research assets out of runtime dependencies and new product work. A new dependency
  requires a real use, reason, size, transitive cost and alert assessment.

### Dependencies when work is blocked

- The repairs in 6.1, 6.2 and 6.5 use today's documented semantics and can proceed
  independently. The exact replacement in 6.4 needs 6.2 and the reference from 6.3.
  Finish Phase 6 before expanding the database inference surface.
- The first database needs 7A, then 17–19. Named relational queries need 7B and 19,
  then 20–21. Compound statements can start after 7A. Quantified binary relations
  need 7B, with 7C required for mixtures involving statements. Scope design in 7E
  can start alongside 7D. If 7D.5–7 stall, 7E.2–5 can use 7D.1–4 when the chosen
  procedure covers the exact binding patterns and their denials. Defer only examples
  that rely on an unavailable operation.
- If general relations or proterms stall, the supplied-universe work in 7F can use
  the already specified meanings. Rules in 22–25 can proceed after 21 on the exact
  ground subset. Unresolved research does not block independent tooling or profiles.
  A combined profile needs its actual components. Revisit blocked items before release.
- Deliver the Phase 19 and 21 examples as runnable development checkpoints. The next
  priority is the ordinary TFL example in 7E.5. It depends on shared binding and
  two-variable reasoning. It need not wait for every kind of nested relation, discourse
  reference or higher arity. Where a later feature needs more expressive syntax,
  extend the checked representation locally and rerun the earlier examples.

## Milestone II — Make ground answers dependable

### Phase 6 — Repair the baseline and lock the first semantic contract

**6.1 · Stop the unsound relational witness in A. ✅ COMPLETE.**
For both `±s*+(R−A+B)` and `±s*+(R−A+(Q+B))`, a general universal now blocks
witness introduction in all remaining slots and their nested terms. The
[scope rule](docs/port-spec.md#pronominalization-skolemization-indirect-proof-only)
preserves earlier choices and enclosing scopes. Temporary names stay local and
can denote existing individuals.

Argument, query and consistency checks no longer return the false proofs in either
orientation. `±s*+(R+A+B)` and the original premise with `+A+A` still prove `+B+B`.
[Regression tests](test/test_relational.ml) cover collisions, two A's requiring
different B's and all 135,900 satisfying input models through size two across seven
fixtures. Each admitted an extension preserving all original denotations. See the
[verification record](LOG.md#step-61) for the mixed-quantity generator and comparisons.

**6.2 · Contain the categorical overclaim in B. ✅ COMPLETE.**
The [closure](lib/tfl/decide.ml) distinguishes a proved clash, a model using
separate individuals, and unresolved choices of singleton names. The last
case gives an abstention on the argument and incomplete results for queries
and consistency. See the [construction](docs/core-language.md#81-atomic-categorical-pz-decision)
and [verification record](LOG.md#step-62). Coverage includes both support
directions, aliases, primed and renamed constants, permutations, a third
possible individual, and controls preserving Barbara and identity chains.
The oracle counts abstentions separately and requires agreement on decisions.

**6.3 · Establish an exact reference for the atomic fragment. ✅ COMPLETE.**
The [small-model proof](docs/core-language.md#small-model-bound-for-unary-literals)
counts all names and necessary witnesses, including a false universal goal.
The [independent reference](test/atomic_reference.ml) enumerates all labelled
models through that bound, including arbitrary coincidences. It refuses
oversized and unsupported inputs without sampling. The [checks](test/test_atomic_reference.ml)
distinguish empty and nonempty policies. A is outside the fragment and B
has no countermodel. See the [verification record](LOG.md#step-63).

**6.4 · Decide the coupled cases. ✅ COMPLETE.**
The [closure](lib/tfl/decide.ml) returns a model or accounts for every
possible assignment with a local clash or a tree of closed branches.
The level-zero atomic procedure is complete within the shared work
limit. Exhaustion refuses the request. The [joint tests](test/test_joint.ml)
compare models with 6.3, permute premises and replay B. See the
[verification record](LOG.md#step-64) for the two long comparisons,
the refactor and recovery after refusal.

**6.5 · Close the quantity fallback gap. ✅ COMPLETE.**
The [ground query](lib/tfl/program.ml) withholds a negative answer when
the goal has a nonzero level. Numerical premises can still prove the
exact contradictory of a level-zero question under the existing rules.
Nested levels and original wild subjects remain outside the numerical
fragment. See the [contract](docs/core-language.md#101-ground-proposition-query)
and [verification record](LOG.md#step-65).

**6.6 · Lock the ordinary TFL source and capability table. ✅ COMPLETE.**
The [table](docs/ordinary-tfl.md) distinguishes source evidence, local
interpretations, current operation guarantees and proposed profiles.
It fixes file and caller agreement, explicit statement semantics for future
operations and the [shared-book check](docs/ordinary-tfl.md#reader-acceptance-check).
Full chapter access was unavailable during this pass. Add verified rows
for later systems at their own first step. See the [record](LOG.md#step-66).

**6.6a · Check quantity levels on the term passed to describe. ✅ COMPLETE.**
The [description operation](docs/core-language.md#102-term-description-query)
checks both inputs before lookup. It now refuses `[+C²+P]` with a
located fragment error. An ordinary request on the same program still
returns `−[+C+P]+A` and its proof. See the [record](LOG.md#step-66a).

**6.7 · Decide the database answer policy before enumerating bindings. ✅ COMPLETE.**
The [versioned decision table](docs/database-answers.md) checks K, K with
¬Q and K with Q in a single vocabulary. A premise conflict blocks both sides.
Unresolved checks withhold the answer. Argument validity stays available.
See [tests and evidence](LOG.md#step-67) and the [6.8 workload](docs/database-answers.md#acceptance-workload).

**6.8 · Expose the checked ground operation in the runtime. ✅ COMPLETE.**
[`Runtime.ask`](docs/runtime-api.md#checked-ground-questions) uses the
compiled vocabulary and a single budget. It keeps the evidence for each
complete check and evaluates returned models on the original formulas.
The legacy query remains callable. See [workload and gates](LOG.md#step-68).

**6.8a · Connect the checked operation to every command. ✅ COMPLETE.**
The [engine](docs/runtime-api.md#checked-answer-records), [file command
and REPL](docs/command-line.md#ask) share the separately versioned answer
and retain the existing transport schemas. The interface audit found
and closed a malformed UTF-8 collision before name lookup.
See [workload, recovery and review](LOG.md#step-68a).

**6.9 · Check one answer independently. ✅ COMPLETE.**
[Atomic replay](docs/database-answers.md#replaying-an-atomic-answer)
checks models and refutations against the original compilation and
question without running search. It binds the statement IDs, texts
and spans, validates name assignments and checks every required case
of a split. See the [tests and verification record](LOG.md#step-69).
Extend checking alongside each new inference form. Phase 29 stabilizes
the public format.

**Acceptance. ✅ COMPLETE.** The two reproduced failures are resolved, every advertised atomic
decision is justified, the level fallback preserves its limits, and a conflict cannot
authorize an unrelated database answer. No new answer generator precedes this gate.

### Phase 7A — Signed dyads, compound terms and singulars

**7A.1 · Map the existing notation to the book. ✅ COMPLETE.** The [source map](docs/signed-dyads.md)
and [tests](LOG.md#step-7a1) cover all four forms, term and statement negation,
double complement, nested and flattened signed terms, singulars on either side,
co-denotation, inclusive union and the two meanings of normal form. The
[printed comparison](docs/signed-dyads.md#comparison-with-the-printed-pages)
and [follow-up tests](LOG.md#step-7a1-source-comparison) distinguish
definite names from optional denotation and record the supplied sign on
p. 92. Inclusive union remains a local spelling.

**7A.2 · Check the meaning of compound terms. ✅ COMPLETE.**
The [extended bound](docs/core-language.md#extending-the-bound-to-boolean-unary-terms)
covers arbitrary finite signed intersections and complements of unary terms.
The [exact checks](test/test_boolean_reference.ml) include compound rewrites,
distinct and shared witnesses, the complement of a singleton and the three
examples below. See [verification](LOG.md#step-7a2).

Pin these cases. The first currently succeeds by `Simp`. The other two hit the
8,000,000-node work limit in `check` at the review commit. The expected outcomes
below follow from the class interpretation. Exhaustion gives no verdict.

| Premises | Goal | Required evidence in 7A.3 |
|---|---|---|
| `−X+(+Y+Z)` | `−X+Y` | Every member of the intersection belongs to Y. |
| `−X−(+Y+Z)` | `−X−Y` | Countermodel with X = Y = {1} and Z = {2}. |
| `+A+B`, `+A+C` | `+A+(+B+C)` | Countermodel with A = {1, 2}, B = {1}, C = {2}. |

**7A.3 · Decide Boolean unary descriptions. ✅ COMPLETE.** The
[signed-terms-0.1 procedure](docs/signed-terms.md) decides consistency,
ground questions and disagreement in each direction using the same
vocabulary. The [model comparisons](LOG.md#step-7a3) confirm all three
examples at ordinary limits. The existing commands retain their dispatch.

**7A.3a · Check the evidence and expose the typed operation. ✅ COMPLETE.**
[Tfl.Runtime.Signed](docs/runtime-api.md#signed-class-operations) checks
every model and refutation against the original inputs under the shared
limit. Replay binds profile and source occurrences, checking both sides
of each case without invoking search. See the [audit](docs/test-audit-signed.md)
and [verification record](LOG.md#step-7a3a).

**7A.3b · Connect the signed profile to the commands. ✅ COMPLETE.**
The [file and REPL commands](docs/command-line.md#signed-class-commands)
and [engine requests](docs/runtime-api.md#signed-answer-records)
select the class interpretation explicitly. The [installed checks](LOG.md#step-7a3b)
cover the three arguments, conflict, class equivalence, unsupported
mixtures and the legacy one-world comparison.

**7A.4 · Complete the first proof path. ✅ COMPLETE.** The
[typed checker](docs/runtime-api.md#direct-signed-derivations) verifies
compound introduction, elimination, complement and identity substitution
alongside the semantic evidence. The [rule conditions](docs/signed-terms.md#direct-rule-replay)
and [public examples](LOG.md#step-7a4) use the local class interpretation.
Disjunctive and implicational operations remain outside the profile.
Before enabling either, add a separate step that establishes source
meaning and equivalence.

**Acceptance.** `±Ada*+(+Reader−Staff)` supports Ada being a reader and not staff.
Separate facts that some reader is present and some non-staff member is present do not
force one person to be both. Two names may co-denote. Sharing a property never proves
identity by itself.

## Milestone III — Get a real database into use

### Phase 17 — The named answer catalog

**17.1 · Collect named objects. ✅ COMPLETE.** The compiled
[catalog](docs/runtime-api.md#named-objects) preserves first-mention
order, structural keys and each token span. It includes written fixed
primes and excludes generated witnesses. The [checks](LOG.md#step-171)
cover quoting, case, stars, role exclusions and later queries.

**17.2 · Specify optional declarations. ✅ COMPLETE.** The
[declaration design](docs/declarations.md) specifies fixed objects,
unary terms and relation arities, conflicts, duplicate locations and
compatibility. The [reference checks](LOG.md#step-172) include the
empty-domain distinction.

**17.3 · Compile single-file declarations. ✅ COMPLETE.** The
[compiler](lib/tfl/declarations.ml) checks the whole program and
preserves statement IDs and token spans. Inferred and declared names
share the [catalog](docs/runtime-api.md#named-objects). The
[verification record](LOG.md#step-173) includes the declaration-free
workload, installed commands, security checks and test audit.

**Acceptance.** List candidates and their sources reproducibly, including an empty
catalog for a purely existential program. A user can distinguish an unmentioned
individual from an individual known not to satisfy a query.

### Phase 18 — Query variables

**18.1 · Specify query variables. ✅ COMPLETE.** The
[query contract](docs/query-variables.md) fixes the one-variable
subject syntax, ordered substitution, evidence, partial results and
the later rules for repeated slots, anonymous participants and
projection. Ordinary facts retain their existing grammar.
See [the independent counts](LOG.md#step-181).

**18.2 · Establish ground expectations. ✅ COMPLETE.** The
[executable table](test/test_bindings.ml) has eleven cases, including
an existential without a name, two aliases, empty catalogs, conflicts
and a completed prefix with two unchecked names.
[Independent counts and replay](LOG.md#step-182) precede query parsing.

**Acceptance.** A binding names its ground claim and evidence. Complete enumeration of
names makes no claim about every individual in every model.

### Phase 19 — First end-to-end database

**19.1 · Parse unary named queries. ✅ COMPLETE.** The
[typed parser](docs/runtime-api.md#named-query-parsing) admits one
named subject and checks signed predicates against the compiled file.
[Validation](LOG.md#step-191) covers illegal positions, quotation,
unknown names, original spans and the existing ground parser.

**19.2 · Enumerate named subjects. ✅ COMPLETE.** The
[typed operation](docs/runtime-api.md#named-subject-enumeration)
returns the base consistency report and each completed ground report.
It records the unchecked suffix and reason on interruption.
[All 18.2 cases matched](LOG.md#step-192).

**19.3 · Run the first database. ✅ COMPLETE.** The
[offline example](docs/command-line.md#named-query-example) uses the
[same query](docs/query-variables.md) in the command, REPL and engine.
[Installed comparisons](LOG.md#step-193) cover conflicts, reload,
limits and the unchecked suffix.

**19.3a · Reuse comparisons in proof search. ✅ COMPLETE.** The
[replay and board comparisons](LOG.md#step-193a) preserve proof order,
work accounting, rule selection, the one-second test and the existing
work refusal. Both [long checks](LOG.md#step-193a-long-comparisons) passed.

**Acceptance workload.** Use the following ordinary facts. Ask which named individuals
are Readers and which are non-Staff Readers. Use the query syntax selected in 18.1.

```text
±Ada*+(+Reader−Staff)
±Ben*−Reader
±Cal*+Staff
+Reader+Staff
```

For Reader, Ada is supported, Ben is opposed and Cal is open. For non-Staff Reader,
Ada is supported and both Ben and Cal are opposed. The existential does not force Cal
to be a Reader or generate a fourth name. The review checked these answers on all 342
satisfying interpretations with labelled domains of sizes one through four, allowing
aliases. The four representatives suffice here (three names and one existential).
Add `±Ada*−Reader` to test conflict handling.
Remove it and require the original answers and replayable reasons. Record baseline work
and latency here before optimizing. This is the first database demonstration.

**Step 19.2 baseline.** In one compiled program, 1,000 complete Reader
queries took 0.3099 seconds at 39,320 units each. Non-Staff Reader took
0.3359 seconds for 1,000 at 42,291 units each. Both completed all three
rows, each with ground evidence. A limit of 20,000 units on Reader
completed Ada alone. These are local measurements without process startup.

### Phase 7B — Named relations before general quantified search

**7B.1 · Specify named binary facts. ✅ COMPLETE.** The
[profile](docs/named-relations.md) distinguishes role permutation,
conversion and scope. The [checks](LOG.md#step-7b1) include aliasing
and a countermodel to the converse.

**7B.2 · Check fixed tuples independently. ✅ COMPLETE.** The
[bound](docs/named-relations.md#why-the-unary-bound-still-works) and
[reference](test/ground_reference.ml) cover aliasing, unary witnesses
and both polarities. See [checks](LOG.md#step-7b2).

**7B.3 · Decide fixed binary facts. ✅ COMPLETE.** [Checked models and closures](docs/named-relations.md#evidence-for-fixed-tuples)
cover both orientations and all coordinate differences. The
[comparison](LOG.md#step-7b3) includes a clash forced by identity.

**7B.3a · Expose checked named relations. ✅ COMPLETE.** The
[typed runtime](docs/runtime-api.md#named-ground-relations) binds
claims to source tokens in both orientations. See [measurements](LOG.md#step-7b3a)
and the [test audit](docs/test-audit-ground.md).

**Acceptance.** `±Ada*+(Reads±Book*)` supports `±Book*+(Reads₂₁±Ada*)` without
implying `±Book*+(Reads±Ada*)`. Test a self-edge, aliases, a conflicting negative and
an unrelated missing edge. Every displayed participant maps to the right source.

### Phase 20 — Relational bindings

**20.1 · Enumerate either participant. ✅ COMPLETE.** The
[typed operation](docs/runtime-api.md#ground-relation-bindings)
uses the original orientation and checks the grounded question.
[Substitution checks](LOG.md#step-201) include explicit negatives.

**20.2 · Enumerate pairs and self-edges. ✅ COMPLETE.** The
[product order](docs/query-variables.md#pairs-and-repeated-variables)
keeps each row's evidence and represents the unchecked tail by index.
See [comparisons](LOG.md#step-202).

**Acceptance.** Asking who reads what agrees row for row with the signed ground
questions. A relation and its converse cannot be interchanged by the planner.

### Phase 21 — Filters and projection

**21.1 · Specify joins and projections. ✅ COMPLETE.** The [support table](docs/filters.md)
defines independent checks, anonymous slots, filters, evidence,
projection and the meaning of incomplete coverage. See [discriminator](LOG.md#step-211).

**21.2 · Check conditions and identity filters. ✅ COMPLETE.** The
[typed join](docs/runtime-api.md#checking-multiple-conditions)
uses the same product as relation queries and a fresh place for each
hidden name. [Tests](LOG.md#step-212) cover aliases and open identity.

**21.3 · Keep evidence when selecting columns. ✅ COMPLETE.** The
[runnable example](docs/filters.md#run-the-example) projects to Ada
with both book witnesses. [Checks](LOG.md#step-213) distinguish the
empty named result from existential denial, preserve late conflicts
and expose unfinished assignments.

Use `−(−a*)+b*` and `+Reader+Reader`. Every individual is named by a or b. At
least one reader exists, but neither name is guaranteed to be a reader. Two models
with different sole readers prove this. Require zero certain named readers and a
positive existential answer. This remains possible even with no anonymous individuals.

**Acceptance.** Ask which non-staff readers read a named book. Explain the join back to
both source lines. Project away the book without losing its witness or claiming that no
other book exists. A limit cannot turn a partial page into a complete answer set.

## Milestone IV — Extend ordinary TFL without losing decidability

### Phase 7C — Compound statements

**7C.1 · Separate statement truth from class membership. ✅ COMPLETE.** The
[grammar](docs/statements.md) gives bracketed labels and full claims
one world over a possibly empty domain. The [checks](LOG.md#step-7c1)
distinguish legacy lifting, opaque rewrites and shared witnesses.

**7C.2 · Transcribe and read bracketed statements. ✅ COMPLETE.** [Statement.parse](lib/tfl/statement.ml) preserves outer signs, comments and
quoted labels through a separate [operation](docs/statements.md#transcription).
[Checks](LOG.md#step-7c2) include grouped readings and located refusals.

**7C.3 · Decide pure statements. ✅ COMPLETE.** [Truth tables](docs/statements.md#decision-and-replay) check both polarities
and base consistency. [Tests](LOG.md#step-7c3) exercise tampering and work caps.

**7C.4 · Combine closed unary claims. ✅ COMPLETE.** [Shared classes](docs/statements.md#shared-classes) decide truth and denial
under one interpretation. The [reference](LOG.md#step-7c4) counts witnesses
per signed branch and distinguishes separate witnesses from a shared one.

**7C.5 · Interpret statements used as classes. ✅ COMPLETE.** [One lift per path](docs/statements.md#one-class-lift-per-path) preserves
empty-domain truth, bracket grouping and shared valuations. [Checks](LOG.md#step-7c5)
cover the class interpretation and the reverse witness countermodel.

**Acceptance.** “Some A is B and some A is C” permits different A's. “Some A is both B
and C” requires a common witness. The engine can prove the latter implies the former,
produce a countermodel to the reverse, and explain why it cannot merge the witnesses.

### Phase 7D — Quantified binary relations

**7D.1 · Specify quantified binary terms. ✅ COMPLETE.** [Semantics](docs/quantified-relations.md) distinguish role, scope, complement
and vacuity on either side. [Two-reader checks](LOG.md#step-7d1) separate
common and individual choices.

**7D.2 · Prove the quantified admission boundary. ✅ COMPLETE.** The [two-variable proof](docs/quantified-relations.md#two-variable-admission-proof)
covers names, aliases, empty models, polarity, shared edge matrices and
self-reference. [Excluded dependence](LOG.md#step-7d2) needs a third live point.

**7D.3 · Select a native signed tableau. ✅ COMPLETE.** [Comparison and finite bound](docs/quantified-relations.md#choosing-a-procedure)
cover aliases, loop edges, inverse roles and shared matrices. [Checks](LOG.md#step-7d3)
distinguish mathematical closure from resource refusal.

**7D.4 · Decide one quantified object. ✅ COMPLETE.** [Binary.ask](docs/quantified-relations.md#argument-api) checks models and
exhaustive tableau refutations. [Independent census](LOG.md#step-7d4) covers
both quantities, signs, inverse roles, fixed and anonymous objects.

**7D.5 · Preserve scope through nested binary terms. ✅ COMPLETE.** [Nested terms](docs/quantified-relations.md#nested-terms) keep ordered roles
and check opposed demands. [Checks](LOG.md#step-7d5) compare direct and
indirect proofs, nested models and deep limits.

**7D.6 · Decide statements over shared binary interpretations. ✅ COMPLETE.** [Binary.Statements](docs/quantified-relations.md#closed-statements)
checks all claims per assignment. [Checks](LOG.md#step-7d6) force both
orientations to agree even in separate branches.

**7D.7 · Check whole arguments for each named binding. ✅ COMPLETE.** [Binary_query.find](docs/quantified-relations.md#variable-queries) retains
all premises, checks empty catalogs and returns evidence per binding.
[Audit](LOG.md#step-7d7) covers ordered edges and exhaustive replay.

**Acceptance.** Named and anonymous objects, complements and nested roles compose
within a stated decidable grammar. For every claimed exact case show either checkable
entailment or a countermodel. For wider accepted proof search report its weaker guarantee.

### Phase 7E — Proterms as part of the language

**7E.1 · Separate fixed primes, proof witnesses, bound references and query variables. ✅ COMPLETE.** [Source distinctions and grammar](docs/scoped-proterms.md) require
explicit roles, a marked binding site and capture-free expansion.
[Review](LOG.md#step-7e1) distinguishes proper names and temporary anchors.

**7E.2 · Bind one object across an edge conjunction. ✅ COMPLETE.** [Scoped.Shared](docs/scoped-proterms.md#one-shared-object) eliminates the
local key and checks all verbs at the same pair, including under denial.
[Checks](LOG.md#step-7e2) separate the weaker two-book reading.

**7E.3 · Eliminate a local reflexive into a diagonal. ✅ COMPLETE.** [Self](docs/scoped-proterms.md#the-local-diagonal) tests a loop at the
current participant. [Checks](LOG.md#step-7e3) include p. 156, the false
converse and empty barbers.

**7E.4 · Bind a distributed subject. ✅ COMPLETE.** [Each](docs/scoped-proterms.md#distributed-subject) tests the consequent
at every matching point. [Checks](LOG.md#step-7e4) cover capture and the
equivalent unary paraphrase.

**7E.5 · Prove the combined reader argument and project the object. ✅ COMPLETE.** [Each with Same](docs/scoped-proterms.md#reader-argument) supports Ada's
shared choice without identifying a book. [Models](LOG.md#step-7e5) falsify
both a common book and the stronger all-chosen-books reading.

**7E.6 · Classify nested and nonlocal reference. ✅ COMPLETE.** [Further references](docs/scoped-proterms.md#further-references)
distinguish checked same-pair expansions from located refusals.
[Checks](LOG.md#step-7e6) include a reach across a third participant.

**Acceptance.** Demonstrate a *single* argument combining a complemented compound,
a named individual, a quantified relation and co-reference. For example, Ada is a
non-staff reader. Every non-staff reader chose a book and kept that same book. Thus
Ada kept a book she chose. Do not identify it as a particular named book. Weaken the
rule to two unrelated existential objects. In the countermodel Ada is the only reader,
chooses only the first book and keeps only the second. Check the conditional, the
grounded answer and the projected query with the same interpretation.

### Phase 7F — Higher arity and explicit finite universes

**7F.1 · Recover nested giving dyads and role order. ✅ COMPLETE.** [Polyadic transcription](docs/polyadic.md#dyadic-transcription) distinguishes
role order from scope. [Round trips](LOG.md#step-7f1) cover arities two to
nine and preserve indexed names and repeated participants.

**7F.2 · Validate the passive transformation. ✅ COMPLETE.** [Passive check](docs/polyadic.md#passive-check) verifies role transport,
mixed quantities, negation and case A. [Census](LOG.md#step-7f2) uses
one interpretation on both sides of every exchange.

**7F.3 · Regroup genuinely paired dyads. ✅ COMPLETE.** [Association](docs/polyadic.md#association) keeps the paired participant
through both directions. [Tests](LOG.md#step-7f3) reject an unrelated
pairing or a change of quantity.

**7F.4 · Project existential roles by simplification. ✅ COMPLETE.** [Simplification](docs/polyadic.md#simplification) keeps the arity and
records hidden coordinates. [Checks](LOG.md#step-7f4) reject an inverse
and an independently named predicate.

**7F.5 · Generalize ground tuples and variable queries. ✅ COMPLETE.** [Poly_ground](docs/polyadic.md#fixed-tuples) asks and verifies ground
or variable questions at arities two through nine. [Tests](LOG.md#step-7f5)
include repeated participants, role order, aliases and malformed evidence.

**7F.6 · Define labelled finite universes. ✅ COMPLETE.** The [contract](docs/finite-universe.md) fixes the carrier, alias policy,
sparse extensions, exhaustive count and empty case. [Checks](LOG.md#step-7f6)
separate one interpretation, all size-n interpretations and open domains.

**7F.7 · Evaluate a fully specified finite structure. ✅ COMPLETE.** [Finite_structure.evaluate](docs/finite-universe.md#evaluating-a-given-model)
checks all coordinates and interprets scoped and polyadic terms.
[Tables](LOG.md#step-7f7) cover repeated participants and absent facts.

**7F.8 · Decide entailment across every labelled structure of a fixed size. ✅ COMPLETE.** [Finite.ask](docs/finite-universe.md#checking-a-finite-decision) returns
replayable ranked models or exhaustive intervals. [Checks](LOG.md#step-7f8)
exercise domain growth, aliasing, scoped witnesses and projection.

**7F.8a · Project finite named assignments. ✅ COMPLETE.** [Finite.find](docs/finite-universe.md#named-projections) returns every
ground decision and groups supported assignments with their witnesses.
[Checks](LOG.md#step-7f8a) distinguish a conflict from an empty result.

**7F.8b · Guard generated syntax. ✅ COMPLETE.** The final
[security and test review](LOG.md#step-7f8b) checked the new typed operations,
including byte and nesting growth after printing or applying a rule.

**7F.9 · Establish the general-entailment boundary. ✅ COMPLETE.** [Quantified blocks and repeated roles](docs/polyadic.md#general-entailment-boundary)
keep their actual quantifier order under denial. The [final checks](LOG.md#step-7f9)
distinguish a checked open-domain result from a result at a supplied size.
The unary bound cannot justify deleting an anonymous successor. No further
extension is licensed here.

**Acceptance.** A user can ask who gave what to whom, inspect a proof and distinguish
a general entailment from one dependent on a supplied universe. Every admitted arity
has round trips and direction-sensitive tests. Parsing alone earns no inference claim.

## Milestone V — Reusable rules and integrity

### Phase 22 — Determine what actually needs a rule

**22.1 · Determine what existing TFL can express. ✅ COMPLETE.**
[Classification, joins and paths](docs/rule-boundary.md) keep the original
universal executable and use two ordinary inclusions per source for reachability.
Reserve a separate finite operation for reusable proofs through named edges.
A path through an unnamed middle shows what that restriction costs. The
[checks](LOG.md#step-221) preserve the distinction between paths and direct edges.

**22.2 · Specify finite feedback over named facts. ✅ COMPLETE.**
The [rule contract](docs/finite-rules.md) fixes range restriction, signed heads
and bodies, logical identity, grounding and replay. Only established conditions
fire. Consistency checks separate rounds. Monotonicity and the finite head set
bound growth. [Hand-grounded tests](LOG.md#step-222) check a cycle through TFL
and a new conflict under identity. The rule language and evaluator remain
in Phases 23 and 24.

**22.3 · Decide how rules use uncertain facts. ✅ COMPLETE.**
[Two possible readers](docs/rule-alternatives.md) leave the alert open under
individual support. The two classical conditionals entail the same alert.
[Checks](LOG.md#step-223) compare both readings with independent models.
Require every grounded condition to be established for a rule to fire.
Keep reasoning across alternatives in the TFL statement operation.

**Acceptance.** A core-only file retains its results. Every accepted rule has a finite
grounding and every rejected one has a reason. Plain graph reachability over named
edges confers no general transitivity axiom on quantified relations.

### Phase 23 — Non-recursive rules

**23.1 · Parse and validate safe rules. ✅ COMPLETE.** [Fields and restrictions](docs/rules.md)
and [checks](LOG.md#step-231) cover scope, admission, signed heads and cycle locations.

**23.2 · Evaluate and replay acyclic rules. ✅ COMPLETE.** The
[typed operation](docs/rules.md#asking-and-checking) checks every batch
before use. [Tests and audit](LOG.md#step-232) cover substitution, alternative
witnesses, independent expansion, conflict and incomplete work.

**Acceptance.** An independently expanded ground program yields the same conclusions
and a rule application can be replayed from the evidence.

### Phase 24 — Positive recursion

**24.1 · Establish positive recursion. ✅ COMPLETE.** The
[reference evaluator](docs/rules.md#reference-evaluator) and
[comparisons](LOG.md#step-241) check finite closure, multiple proofs,
cyclic feedback and conflicts.

**24.2 · Schedule changed predicates. ✅ COMPLETE.** The [component schedule](docs/rules.md#incremental-evaluation)
retains synchronous rounds and falls back to full dependency tracking
for TFL feedback. [Comparison and cancellation tests](LOG.md#step-242)
check the answers and witnesses against the reference.

**Acceptance.** Named reachability produces exactly the independently computed paths'
endpoints and finite explanations, including on cyclic graphs.

### Phase 25 — Conflict-tolerant querying and integrity constraints

**25.1 · Define separate support semantics. ✅ COMPLETE.** The [admission and proof rules](docs/support.md)
separate the two signs under identity and positive recursion. [Classical controls](LOG.md#step-251)
preserve the Step 6.7 conflict result. Implement each licensed family below.

**25.2a · Index direct signed support ✅ COMPLETE.** See the [support contract](docs/support.md) and [checks](LOG.md#step-252a).

**25.2b · Transport support along positive identity ✅ COMPLETE.** See the [support contract](docs/support.md) and [checks](LOG.md#step-252b).

**25.2c · Close signed recursive support ✅ COMPLETE.** See the [support contract](docs/support.md) and [checks](LOG.md#step-252c).

**25.2d · Combine both sides in selections ✅ COMPLETE.** See the [support contract](docs/support.md) and [checks](LOG.md#step-252d).

**25.2e · Expose both sides in the command, REPL and engine ✅ COMPLETE.** See the [support contract](docs/support.md) and [checks](LOG.md#step-252e).

**25.3 · Check named integrity constraints. ✅ COMPLETE.** Return
[established violations](docs/support.md#integrity-constraints) with
their sources, completed count and first unchecked assignment. The
[session comparison](LOG.md#step-253) covers successful and failed
reloads. Repeat it after incremental edits in Step 28.3.

**Acceptance.** A disputed claim retains both proofs where permitted. Classical mode
reports the conflict. Neither mode supplies arbitrary answers. Explain the distinction
in the interfaces and in the language reference.

## Milestone VI — Published systems and their combinations

Work from the rule 7 admission record for **each** system. Do not block the first
database on access to every later source. Keep unavailable sources or unproved
combinations visible as blocked work. Never fill gaps by analogy or count a paper as
a working implementation. Begin each family with a small example and its nearest
failure. Freeze the selected profile in source, runtime and evidence before evaluation.

### Phase 8 — Free terms and other existence policies

**8.1 · Pin the existence policies. ✅ COMPLETE.** The [source record](docs/existence.md) distinguishes the published tests from the local identity convention. [Checks](LOG.md#step-81).

**8.2 · Interpret free names on a supplied domain. ✅ COMPLETE.** [Direct evaluation](docs/existence.md#checking-one-supplied-model) fixes the profile and distinguishes outer owners from membership in X. [Checks](LOG.md#step-82).

**8.3 · Check free-term proofs. ✅ COMPLETE.** [Ground reductions and replay](docs/existence.md#asking-and-checking) preserve existence guards, strict identity, signs and tuple roles. [Checks](LOG.md#step-83).

**8.4 · Validate restricted models. ✅ COMPLETE.** [Required classes](docs/existence.md#restricted-models) apply to the entire model and may include complements. [Checks](LOG.md#step-84).

**8.5 · Check restricted-model proofs. ✅ COMPLETE.** [Witness obligations](docs/existence.md#restricted-models) keep each requirement in the proof and the countermodel. [Checks](LOG.md#step-85).

**8.6 · Interpret explicit import and denial. ✅ COMPLETE.** [Import fields](docs/existence.md#explicit-import) keep the dyad separate from each class commitment and whole-formula polarity. [Checks](LOG.md#step-86).

**8.7 · Check explicit import and whole denials. ✅ COMPLETE.** The [branch proof](docs/existence.md#proof-and-coverage) covers every denial alternative. All three profiles have independent checks and an ordinary control. [Checks](LOG.md#step-87).

**Acceptance.** Profile selection accounts for every changed result. Reject identity or
existence inferences whose denotation conditions have not been met.

### Phase 9 — Murphree Numerical Term Logic

**9.1 · Pin Murphree's rules. ✅ COMPLETE.** The [numerical contract](docs/numerical-terms.md) follows the 1998 paper. It rejects the closure condition printed in the 2019 tableaux, which accepts an invalid argument. [Checks](LOG.md#step-91).

**9.2 · Evaluate counted statements. ✅ COMPLETE.** [Exact values](docs/numerical-terms.md#checking-one-supplied-model) stay separate from quantity levels, and denial moves them by one. [Checks](LOG.md#step-92).

**9.3 · Apply the dictum de omni. ✅ COMPLETE.** [Checked lines](docs/numerical-terms.md#asking-by-the-rules) carry each value to its premises. Finishing without an answer is reported separately from non-entailment. [Checks](LOG.md#step-93).

**9.4 · Apply the dictum de aliquo. ✅ COMPLETE.** [A maximum membership](docs/numerical-terms.md#rules) limits the rest of a class. A part larger than its maximum is a conflict. [Checks](LOG.md#step-94).

**9.5 · Add exact counts. ✅ COMPLETE.** [Both halves](docs/numerical-terms.md#exact-counts) are needed in a proof, and either half can be denied. [Checks](LOG.md#step-95).

**9.6 · Count intersections. ✅ COMPLETE.** [One witness](docs/numerical-terms.md#counted-intersections) carries all parts, and simplification is the only added rule. [Checks](LOG.md#step-96).

**Acceptance.** A user can distinguish derivability by Murphree's rules from a claim
about all models with specified cardinalities. Unsupported arithmetic is explicit.

### Phase 10 — Szabolcsi and Peterson quantities

**10.1 · Pin the separate systems. ✅ COMPLETE.** The [comparison](docs/quantities.md) sets Murphree, Szabolcsi, Peterson and the inherited levels side by side, with paired disagreements and the blocked forms. [Checks](LOG.md#step-101).

**10.2 · Implement Szabolcsi's counts. ✅ COMPLETE.** [Exclusive and starred values](docs/quantities.md#szabolcsis-counts) are paired with the same written form under Murphree. [Checks](LOG.md#step-102).

**10.3 · Compare two counts. ✅ COMPLETE.** [Difference lines](docs/quantities.md#szabolcsis-counts) need no known count. Table 5 is derived. [Checks](LOG.md#step-103).

**10.4 · Implement fractions. ✅ COMPLETE.** [One set of rules](docs/quantities.md#fractions) serves both systems, and only existential import differs. [Checks](LOG.md#step-104).

**10.5 · Add Peterson's five quantities. ✅ COMPLETE.** [Many](docs/quantities.md#five-quantities) needs an explicit share. All 105 forms and no others are derived. [Checks](LOG.md#step-105).

**Acceptance.** Every admitted quantity has a named interpretation and an independently
checked proof or a stated procedural limit. Each disagreement selects a visible system.

### Phase 11 — Exact monadic counting

**11.1 · Define the models and counts. ✅ COMPLETE.** The [contract](docs/exact-counting.md)
gives a finite witness bound for unrestricted Murphree counts and a
decision argument for all four readings over finite domains.
[Checks](LOG.md#step-111) include a sharp bound the rules leave open.

**11.2 · Select a decision procedure. ✅ COMPLETE.** A [finite automaton](docs/exact-counting.md#deciding-the-region-counts)
reads integer region sizes in binary. The [prototype checks](LOG.md#step-112)
distinguish strict majorities from weak halves, test refutations and
measure the cost of checking them.

For each of 11.3–11.6, require an independently checkable refutation or
model for each completed check. Compare exhaustive small models and the
published rule systems separately. Measure cost and test refusal and recovery.

**11.3 · Decide Murphree's bounds and exact counts. ✅ COMPLETE.**
[Numerical.Exact](docs/exact-counting.md#asking-and-replaying) proves
the five-exception bound, leaves four open, checks both denial branches
and rejects fractional populations. [Checks](LOG.md#step-113).

**11.4 · Decide Szabolcsi's counts and comparisons. ✅ COMPLETE.**
[Szabolcsi.Exact](docs/exact-counting.md#comparing-two-counts)
distinguishes plain and starred values, strict inclusion and ties.
It refuses unrestricted comparisons. [Checks](LOG.md#step-114).

**11.5 · Decide Szabolcsi's fractions. ✅ COMPLETE.**
[Proportions.Exact](docs/exact-counting.md#asking-about-fractions)
checks overlap inside the subject class for strict and weak halves.
All S being P leaves a strict majority open until some S exists.
A written denominator of zero is refused. [Checks](LOG.md#step-115).

**11.6 · Decide Peterson's fractions and five quantities. ✅ COMPLETE.**
[Proportions.Exact](docs/exact-counting.md#petersons-quantities)
checks the same overlap with import, including terms introduced by the
question. “Many” holds at the supplied share, fails just below it and
is refused without it. [Checks](LOG.md#step-116).

**Acceptance.** All in-fragment questions are decidable under the stated semantics.
Resources and rule-set incompleteness remain separate from semantic non-entailment.

### Phase 12 — Numerical relations

**12.1 · Specify and parse counted positions. ✅ COMPLETE.**
[Counted](docs/numerical-relations.md#counted-positions) keeps a quantity
and a tuple role per binder in scope order. [Checks](LOG.md#step-121).

**12.2 · Extend 7F with exact counts. ✅ COMPLETE.**
[Counted_finite](docs/numerical-relations.md#a-supplied-structure-or-a-supplied-size)
checks a supplied structure or every interpretation of one size.
[Enumeration](LOG.md#step-122) covers teachers, books and students,
varying scope, sharing and empty restrictions.

**12.3 · Check source-supported transformations. ✅ COMPLETE.**
[Counted_rules](docs/numerical-relations.md#limited-derivations) checks
the teachers proof, exact weakening and the limits of role exchange.
[Independent checks](LOG.md#step-123).

**12.3a · Decide aligned counted blocks. ✅ COMPLETE.**
[Counted_general](docs/numerical-relations.md#general-decisions)
decides aligned blocks over arbitrary domains. The
[two-variable assessment](docs/numerical-relations.md#where-two-variable-counting-fits)
distinguishes binary translation from the implemented procedure.
[Checks](LOG.md#step-123a) compare all three judgments on one example.

**Acceptance.** Distinguish a general decision, a decision for a stated finite universe
and a limited derivation on the same example. Never move a count across a role or scope
without justification.

### Phase 13 — Modal TFL

**13.1 · Define the two modal readings. ✅ COMPLETE.**
The [modal contract](docs/modal-tfl.md) distinguishes Englebretsen
(1988) from the 2020 tableaux. It fixes the frame, domain, identity
and import assumptions for the indexed rules. [Checks](LOG.md#step-131)
cover scope changes, both fifth conditions and the two Barbaras.
These are alethic readings only.

**13.2 · Read modal claims. ✅ COMPLETE.**
[Modal](docs/modal-tfl.md#reading-a-claim) reads and prints both
placements and keeps them distinct through denial.
[Tests](test/test_modal.ml) cover all twenty forms and source spans.

**13.3 · Check indexed proofs and countermodels. ✅ COMPLETE.**
The [tableau](docs/modal-tfl.md#running-and-replaying-a-proof)
checks the four axioms, wholly modal cases and revised diamond
condition. [Checks](docs/modal-tfl.md#proof-checks) cover both
indices, branch scope and independent finite evaluation.

**13.3a · Check plain and mixed arguments. ✅ COMPLETE.**
The [supported mixtures](docs/modal-tfl.md#supported-mixtures)
cover the remaining table entries, four assertoric controls
and Diagram 13. [Checks](LOG.md#step-133a) distinguish Diagrams
14–16 and test the refusal boundary in both premise orders.

**Acceptance.** Scope survives printing and replay. Proofs identify the licensed
calculus and its limits. No obligation, permission, tense or probability is implied.

### Phase 14 — Relevance TFL

**14.1 · Define relevance and the scope of proof search. ✅ COMPLETE.**
The [contract](docs/relevance.md) records the 2022 rules, 2023
clarifications and the 2024 access gap. [Checks](LOG.md#step-141)
separate proof-specific flags from claims about all focused proofs.

**14.2 · Check premise use and replay closures. ✅ COMPLETE.**
The [analyzer](docs/relevance.md#checking-an-argument) checks each
proof on the original occurrences. [Tests](LOG.md#step-142) cover
reordering, duplicates, alternatives, the four relevance traps and
incomplete searches. Numerical and modal combinations await Phase 15.

**Acceptance.** Ordinary validity, relevance and unresolved relevance have separate
evidence. Display minimization cannot change them.

### Phase 15 — Synthetic TFL

**15.1 · Reconstruct the eight published systems. ✅ COMPLETE.**
The [contract](docs/synthetic-tfl.md) lists the profiles, grammar,
proof forms, reductions and exclusions. See [checks](LOG.md#step-151).

**15.2 · Check numerical relevance. ✅ COMPLETE.**
[Proofs](docs/synthetic-tfl.md#what-a-proof-checks) match the two
forms of Table 6. [Checks](LOG.md#step-152) cover the lower profiles,
exact arithmetic, denial, alternative occurrences and replay.

**15.3 · Check modal relevance. ✅ COMPLETE.**
[World assignments](docs/synthetic-tfl.md#checking-the-indices)
preserve placement and track each diamond. [Checks](LOG.md#step-153)
include the exceptional Table 3 proof.

**15.4 · Check numerical modality. ✅ COMPLETE.**
The [uniformity check](docs/synthetic-tfl.md#when-an-allowance-can-move)
keeps one exception allowance for a group. [Tests](LOG.md#step-154)
exercise both reductions and counterexamples.

**15.5 · Check the full combination and relational proof. ✅ COMPLETE.**
The [worked example](docs/synthetic-tfl.md#running-and-replaying-the-example)
replays Table 5 with all three features. [Tests](LOG.md#step-155)
cover all eight profiles, their reductions and unsupported mixtures.

**Acceptance.** Every published intermediate profile and the top `TFLανμρ`
(`tfl-alpha-nu-mu-rho`) have separate conformance cases. Replay a source-licensed
relational example combining quantities, modality and relevance. State what is decided.

### Phase 16 — Moss compatibility

**16.1 · Map the source languages. ✅ COMPLETE.** The [translation
contract](docs/moss.md) distinguishes eleven profiles, polarity,
domain assumptions, transitivity and converse. See [sources and
checks](LOG.md#step-161).

**16.2a · A — universal inclusions. ✅ COMPLETE.** [Checks](LOG.md#step-162a).

**16.2b · S — existential overlap. ✅ COMPLETE.** [Checks](LOG.md#step-162b).

**16.2c · S† — complementary nouns. ✅ COMPLETE.** [Checks](LOG.md#step-162c).

**16.2d · R — ordered relational verbs. ✅ COMPLETE.** [Checks](LOG.md#step-162d).

**16.2e · R† — complemented relational arguments. ✅ COMPLETE.** [Checks](LOG.md#step-162e).

**16.2f · RC — relative clauses. ✅ COMPLETE.** [Checks](LOG.md#step-162f).

**16.2g · RC† — complemented relative clauses. ✅ COMPLETE.** [Checks](LOG.md#step-162g).

**16.2h · RC(tr) — transitive comparisons. ✅ COMPLETE.** [Checks](LOG.md#step-162h).

**16.2i · RC(tr)† — transitivity with complements. ✅ COMPLETE.** [Checks](LOG.md#step-162i).

**16.2j · RC(tr,opp) — converse comparisons. ✅ COMPLETE.** [Checks](LOG.md#step-162j).

**16.2k · RC(tr,opp)† — converses with complements. ✅ COMPLETE.** [Checks](LOG.md#step-162k).

**16.3 · Compare, demonstrate and review. ✅ COMPLETE.** The
[worked example](docs/moss.md#try-an-argument) contrasts proofs and
countermodels under different assumptions. See the
[test audit](docs/test-audit-moss.md) and [checks](LOG.md#step-163).

**Acceptance.** Every covered fragment can be imported or written, queried and
explained within its own guarantees. Do not attribute stronger TFL results to Moss.

Statistical or probabilistic syllogistic, induction, abduction, defeasibility, deontic
or temporal logic, mass terms and unrestricted discourse anaphora remain candidates.
For each record the missing source, interpretation, implementable procedure, independent
check or fit to TFL. Apply the same test at release. Explicit scoped proterms in 7E
are already part of the main plan. See the [release decisions](docs/v1-literature.md).

## Milestone VII — Programs larger than one file

### Phase 26 — Modules and imports

**26.1 · Specify modules and imports. ✅ COMPLETE.** The [contract](docs/modules.md)
defines identity, visibility, local bindings, root-relative containment,
source-relative imports, compatible profiles and a worked acceptance check.

**26.2 · Resolve and check imports. ✅ COMPLETE.** [Load a snapshot](docs/modules.md#loading-a-snapshot)
with source-relative imports, checked exports, compatible profiles and
diagnostics for missing files, ambiguous or duplicate identities and cycles.
See the [checks](LOG.md#step-262).

**26.3 · Retain sources through replay. ✅ COMPLETE.** The [rule evidence](docs/modules.md#questions-and-replay)
connects derived premises and substitutions to their original files.
The [checks](LOG.md#step-263) include fresh snapshots with conflicting
ambient files and rejected changes to evidence.

**Acceptance.** The same project gives the same answers from another working directory.
An unrelated ambient file cannot change resolution.

### Phase 27 — Reproducible projects

**27.1 · Define the project manifest. ✅ COMPLETE.** The
[contract](docs/projects.md) fixes one directory root and entry module,
the rule profile, language version, declared data and explicit selection.
See the [reading club manifest](examples/reading_club/logibra.json),
[reproducibility checks](docs/projects.md#reproducibility-checks)
and [design verification](LOG.md#step-271).

**27.2 · Check and build projects. ✅ COMPLETE.** [Project commands](docs/command-line.md#project-check-and-build)
share the [compiler and input fingerprint](docs/projects.md#fingerprint-encoding).
The [library](lib/tfl/modules.mli) returns an immutable snapshot and
the linked program. See the [focused results](LOG.md#step-272).

**27.3 · Compare clean builds and diagnose missing configuration. ✅ COMPLETE.**
Two independently built compilers reproduced the [reading club](docs/projects.md)
byte for byte. [Configuration errors](docs/projects.md#missing-configuration)
identify missing fields and paths. See [results](LOG.md#step-273)
and [independent review](docs/test-audit-projects.md).

**Acceptance.** Equivalent clean inputs reproduce the compiled program and fingerprint.
A changed semantic input cannot reuse the previous build silently.

### Phase 28 — Incremental sessions

**28.1 · Atomic rebuilds. ✅ COMPLETE.** [Sessions](docs/sessions.md)
add, replace and retract physical lines while preserving the last good
snapshot on failure. See the [checks](LOG.md#step-281).

**28.2 · Share the session. ✅ COMPLETE.** The [REPL](docs/command-line.md#repl)
and [embedding example](docs/sessions.md#try-an-edit) use the same API.
See the [checks](LOG.md#step-282).

**28.3 · Reuse checked results. ✅ COMPLETE.** [Invalidation rules](docs/sessions.md#what-carries-over)
keep the index, rule applications and classical consistency evidence only
when their inputs agree. [Checks](LOG.md#step-283) repeat the
[Step 25.3 comparison](LOG.md#step-253), including partial scans, failed
updates, source locations, proof references and retraction of the last
external support for a recursive cycle.

**Acceptance.** Randomized edit sequences match fresh compilation after every successful
change. Failed updates never mix old answers with new locations.

## Milestone VIII — Public evidence and debugging

### Phase 29 — Stable proofs and provenance

**29.1 · Version evidence. ✅ COMPLETE.** [Checked records](docs/evidence.md)
bind an operation and exact source inputs to native evidence before export.
The [checks](LOG.md#step-291) include corrupt branches and offline modules.

**29.2 · Replay saved evidence. ✅ COMPLETE.** [Offline replay](docs/evidence.md#replay)
checks the entire typed result against embedded or independently supplied inputs.
See the [tampering and round-trip checks](LOG.md#step-292).

**29.3 · Bound export. ✅ COMPLETE.** [Full records and summaries](docs/evidence.md#saving-and-displaying-a-record)
have distinct types. Export refuses an insufficient allowance without emitting
a prefix. See the [commands and independent review](LOG.md#step-293)
and [compatibility checks](docs/test-audit-evidence.md).

**Acceptance. ✅ COMPLETE.** Every supported claim can be checked back to its premises. Countermodels
witness the specified failure of entailment. Unresolved work has no fabricated proof.

### Phase 30 — Explanations

**30.1 ✅ COMPLETE.** [`why`](docs/explanations.md) traces premises,
bindings and rule parents in the REPL and JSON. It selects the smallest
recorded derivation for each sign. [Checks](LOG.md#step-301).

**30.2 ✅ COMPLETE.** [`why-not`](docs/explanations.md#why-is-cals-answer-open)
separates contrary evidence, conflict, countermodels, open-world
absence, unsupported input and exhausted work. It labels possible
missing links as suggestions. [Checks and limits](LOG.md#step-302).

**Acceptance. ✅ COMPLETE.** A user can trace the Phase 19 and 7E examples and their near misses
from the same formal evidence in both interfaces.

### Phase 31 — Testable programs

**31.1 ✅ COMPLETE.** The [assertion contract](docs/program-tests.md)
isolates tests from facts and specifies signed answers, support for
either or both signs, absence, refusals, consistency, coverage and
exact answer sets. [Checks](LOG.md#step-311).

**31.2 ✅ COMPLETE.** [`tfl test`](docs/program-tests.md) runs
isolated assertions with located failures and machine results.
[Checks](LOG.md#step-312).

**31.3 ✅ COMPLETE.** [Versioned answer and evidence snapshots](docs/program-tests.md#answer-and-evidence-snapshots)
record passing suites and replay proofs against the live program and
questions. [Checks and review](LOG.md#step-313).

**Acceptance. ✅ COMPLETE.** A test cannot support itself. A wrong claim, lost binding, changed
completeness or invalid proof fails a fixture for the intended reason.

## Milestone IX — Scale, integrations and tools

### Phase 32 — Indexes and planning

**32.1 ✅ COMPLETE.** [Measured the earlier workloads](docs/database-planning.md)
for compilation, ground questions, enumeration, joins and recursion.
See [the baseline](LOG.md#step-321).

**32.2 ✅ COMPLETE.** A [round-local symbol index](docs/database-planning.md#replaying-a-rule-round)
reduces repeated lookups during model replay. [Comparisons](LOG.md#step-322).

**32.3 ✅ COMPLETE.** [Exposed the deterministic plan](docs/rules.md#inspecting-a-rule-plan)
and [compared indexed and reference evaluation](docs/database-planning.md#comparisons-at-the-same-budget)
on generated programs.

**Acceptance. ✅ COMPLETE.** All three recursive workloads improved.
Completed results and saved proofs matched byte for byte. Indexed and
direct evaluation both completed 192 cases and refused 288 under
identical allowances. See [the checks](LOG.md#step-323).

### Phase 33 — Operational safety

**33.1 ✅ COMPLETE.** [Consolidated limits](docs/operational-safety.md) cover
bytes, nesting, facts, search, grounding, recursion, proof size and output.
[Focused checks](LOG.md#step-331) distinguish exhausted resources.

**33.2 ✅ COMPLETE.** [Supervised calls](docs/operational-safety.md#time-limits-and-cancellation)
accept cancellation and enforce deadlines across embedding and process
interfaces. See the [checks](LOG.md#step-332).

**33.3 ✅ COMPLETE.** [Recovery checks](docs/operational-safety.md#recovery-checks)
cover source, project, query, session and both process boundaries with
2,080 successful follow-up requests. See the [results](LOG.md#step-333).

**Acceptance. ✅ COMPLETE.** The [execution conditions](docs/operational-safety.md#execution-conditions)
define the limits and when supervision applies. Cancelled calls withhold
results and leave the published session usable. Timeouts and cancellation
are distinct from logical failure. See the [review](LOG.md#phase-33-review).

### Phase 34 — Data and embedding

**34.1 ✅ COMPLETE.** The [mapping contract](docs/data-import.md) defines
explicit declarations, missing values, duplicate keys, signed facts and
transactional failure. See the [acceptance workload](docs/data-import.md#acceptance-example).

**34.2 ✅ COMPLETE.** [CSV import](docs/data-import.md#ocaml-csv-client)
resolves declared names, validates the complete batch and links each
compiled premise to its cells. See the [checks](LOG.md#step-342).

**34.3 ✅ COMPLETE.** [JSON arrays](docs/data-import.md#ocaml-json-client)
share the mapping and expansion. [Tests](LOG.md#step-343) compare both formats.

**34.4 ✅ COMPLETE.** [Embedding version 1](docs/embedding.md) covers
version selection, compilation, sessions, named support, checked evidence,
replay and structured diagnostics. [Installed clients](LOG.md#step-344)
exercise the OCaml and JSON contracts.

**Acceptance. ✅ COMPLETE.** The [external client](examples/import_roster.py)
loads both formats and traces a derived membership through its checked
proof to record 1, field `reads`. Empty cells create no signed claim.
Field names alone create no facts. See the [checks](LOG.md#phase-34-review).

### Phase 35 — Formatter and editor

**35.1 ✅ COMPLETE.** [Formatting](docs/command-line.md#format) checks
binding, scope and comments through recompilation. [Two passes](LOG.md#step-351)
produce identical source.

**35.2 ✅ COMPLETE.** The [stdio server](docs/editor.md) publishes
single-file compiler diagnostics and maps code points to UTF-16.
It also offers the checked formatter.

**35.3 ✅ COMPLETE.** [Hover and go-to-definition](docs/editor.md#readings-and-definitions)
use compiler readings and original token positions, including role permutations.

**35.4 ✅ COMPLETE.** [Completion](docs/editor.md#completion) draws names
from the rest of the document. A [Neovim configuration](docs/editor.md#neovim)
and headless smoke exercise the installed server.

**Acceptance. ✅ COMPLETE.** [Installed checks](LOG.md#step-354)
matched single-file `tfl check` and preserved identical output on
the second pass. The command and engine run without an editor or
language server. See the [review](LOG.md#phase-35-review).

## Milestone X — Application evidence and release

### Phase 36 — Examples and standard library

**36.1 ✅ COMPLETE.** The [offline tour](examples/README.md)
runs the classification, relations, scoped references, compound statements,
[extension profiles](examples/tour_profiles.ml), recursive programs and
disputed answers. The [roster](examples/import_roster.py) replays imports
from CSV and JSON. See the [checks](LOG.md#step-361).

**36.2 ✅ COMPLETE.** [PathsV1](examples/README.md#reuse-the-path-rules)
exports only direct links and reachability by one or more links.
The family and organization programs import the same module.
[Before and after](LOG.md#step-362).

**36.3 ✅ COMPLETE.** The [offline checks](examples/README.md#run-the-offline-checks)
exercise source, query, answers, proof replay and limits. The normal
OCaml tests run the tour. CI also checks the host commands and Python
import client in a fresh Dune sandbox. See the [results](LOG.md#step-363).

**Acceptance. ✅ COMPLETE.** The [guide](examples/README.md) links the
commands and sources for all 22 sections and the existing clients.
[Checks and review](LOG.md#phase-36-review) include replay outside the
checkout and explicit boundaries on the results.

### Phase 37 — Comparative trials

**37.1 ✅ COMPLETE.** The [protocol](bench/trials/protocol.md)
fixes the three tasks, twelve snapshots, alternatives, identity and
open-world assumptions, [expected answers](bench/trials/expected.json)
and measurement rules before the trials. See [selection](LOG.md#step-371).

**37.2 ✅ COMPLETE.** [Eligibility](bench/trials/README.md#eligibility)
compares signed classification with Racket Datalog across one insertion,
a withdrawal and a conflict. [Checks](LOG.md#step-372).

**37.3 ✅ COMPLETE.** [Escalation routes](bench/trials/README.md#escalation-routes)
compare explicit signs and positive recursion on a diamond, cycle
and two withdrawals. [Checks](LOG.md#step-373).

**37.4 ✅ COMPLETE.** [Missing credentials](bench/trials/README.md#missing-credentials)
compare Murphree exact counting with two integer optimization calls.
The [report](bench/trials/README.md) covers every snapshot and the
limits of the measurements. [Checks](LOG.md#step-374).

**Original acceptance (37.1–37.4). ✅ COMPLETE.** The [report](bench/trials/README.md) compares
expressiveness, source size, query clarity, explanations, correctness,
maintenance and runtime. Logibra provides replayable evidence. The route
and optimization alternatives used fewer bytes. The trials show no
advantage for TFL in expressing reachability or editing the links.
See the [checks and review](LOG.md#phase-37-review).

#### Extended comparison before release

Work in the order below. Keep the historical protocol, programs, tables,
targets and recordings intact. Freeze the [extension protocol](bench/compare/protocol.md)
before collecting results. Keep optional software and experimental adapters
outside the package. A negative finding completes a trial. Record failures,
limits and the scope of each conclusion. No optimization work in this phase.

**37.5 · Audit and bind evidence. ✅ COMPLETE.** [Results](LOG.md#step-375). Reproduce the original comparisons
from an export. Recheck semantics, independence, startup, hidden work and
selection. Test altered valid structures and substitute a valid record for
a different source or query. Distinguish embedded and external replay.

**37.6 · Competitive baselines. ✅ COMPLETE.** [Results](LOG.md#step-376). Compare indexed and recursive SQLite,
Python and Z3 on appropriate original tasks. Check models, cores, provenance
and plan output. Account for host logic, reusable code and weaker answers.

**37.8 · Policy changes. ✅ COMPLETE.** [Results](LOG.md#step-378). Define a finite, collect-all subset of GoRules
decision tables. Compare fixed examples, property generators, enumeration,
Z3 and Logibra against declared intents. Include bidirectional differences,
unknowns, unsupported inputs and conflicting decisions. Check translated
rows and reproduce witnesses in both source versions. Score misses and
false alarms separately from inconclusive results.

**37.9 · Explanations. ✅ COMPLETE.** [Results](LOG.md#step-379). Follow a change, conflict and absence from the
source through a witness and saved artifacts. Time generation and checking
separately. Identify what each checker trusts and what it can establish.

**37.7 · Scaling. ✅ COMPLETE.** [Results](LOG.md#step-377). Increase named data, rules, hierarchy, recursion and
counts geometrically under process and solver budgets. Retain all trials
including refusals. Separate cold, warm, edit, export and replay costs.

**37.10 · Effort. ✅ COMPLETE.** [Results](LOG.md#step-3710). Account for code, dependency and edit costs. Attempt
independent implementations from a shared specification with withheld
fixtures. Explain what a developer can reproduce with existing tools.

**37.11 · Decision. ✅ COMPLETE.** [Assessment](bench/compare/README.md).
Rank engineering work using observed gaps and record
what would overturn each conclusion. Separate adoption hypotheses from
evidence of demand. Require independent review, local validation and CI
on `next` before resuming the release roadmap.

**Extended acceptance (37.5–37.11). ✅ COMPLETE.** The four complete
methods found all violations in both finite policy sets. The simpler
alternatives suffice for these tables. Checked provenance merits testing
with reviewers of disputed multi-step decisions. No adoption or demand
claim. [Validation and independent review](LOG.md#step-3711).

**37.12 · Disputed approval history. ✅ COMPLETE.** Follow the [frozen protocol](bench/compare/dispute_protocol.md).
Compare native parent links, all applicable rules, ZEN traces and a simple
Python receipt. Check both signs, all minimal reasons and withdrawals,
version changes and replay with separately held evidence. Keep the older
experiments intact. Include a reviewer exercise, limitations and offline CI.
[Results](bench/compare/dispute.md) and [review](LOG.md#step-3712). All
three implementations supplied enough evidence to reconstruct all minimal
reasons. Following one selected proof did not suffice.

### Phase 38 — Documentation, packaging and version 1

**38.1 · Literature cutoff and admission. ✅ COMPLETE.** The
[review through 24 December 2026](docs/v1-literature.md) records primary
sources, access gaps, admission tests and reasons for deferral. No new
profile qualified. The agreed baseline stands. [Checks](LOG.md#step-381).

**38.2a · Complete the project command surface. ✅ COMPLETE.**
[Project questions](docs/command-line.md#project-ask), export and request-bound
replay use the existing module operations. [Checks](LOG.md#step-382a).

**38.2b · Version 1 manual. ✅ COMPLETE.** The [reference](docs/v1.md)
links the commands and embedding contracts, capability limits, compatibility
and migration policy. See the [tutorial](docs/tutorial.md), [error guide](docs/errors.md)
and [checks](LOG.md#step-382b). Check the tutorial with installed commands.

**38.3 · Ubuntu 24.04 on x86-64. ✅ COMPLETE.** Keep the locked opam source install.
Build precompiled `tfl`, `logibra-engine` and `logibra-lsp` artifacts with
provenance and dependency notices. Add any further platform in its own step.
On a machine without OCaml, opam or Dune,
check install, bare-name discovery outside the repository, the tutorial, execution and
testing of a multi-file variable-and-recursion program, proof replay for every stable
profile, reproduction of the comparisons and clean uninstall.
[Distribution](docs/distribution.md) and [checks](LOG.md#step-383).

**38.4 · Release validation. ✅ COMPLETE.** Unit, conformance, property, oracle,
differential, fuzz, integration, example and application suites passed.
Checked Logibra naming, package metadata, license, changelog and artifacts.
See the [review](LOG.md#step-384-review), [repeated builds](LOG.md#step-384-reproducibility)
and [completion checks](LOG.md#step-384).

**38.5 · Version 1.0.0 published. ✅ COMPLETE.** After [approval](LOG.md#step-385),
promoted the tested revision `45080b7`, tagged it `v1.0.0` and published
the archive and checksum. The [download verification](LOG.md#step-385-publication)
passed the [release procedure](docs/distribution.md#release-decision).

**Acceptance.** The published tag matches the tested sources. A clean installation
from the released artifacts passes the tutorial and proof replay from 38.3.

**38.6 · Post-release review. ✅ COMPLETE.** The
[review](docs/test-audit-release.md) compared the release and development
commands, checked archive reproduction and exercised work limits at
each stage. The [checks](LOG.md#step-386) now cover the actual install
and uninstall instructions. The review leaves version 1.0.0 intact.

## Version 1 completion check

All required steps through 38.4 must be complete. If a target proves unattainable,
record the evidence and make a scope decision before release. A documented refusal
cannot stand in for an agreed feature.

- A versioned language reference, source manifest, conformance suite and capability
  table cover syntax, inference, exact decisions, bounded procedures and exclusions.
- Signed dyads, complemented and singular terms, compound statements, quantified
  relations and scoped proterms work together on the published admitted grammar.
  The examples distinguish pairing from binding and a name from an existential witness.
- Murphree, admitted Szabolcsi/Peterson quantities, free terms, modality, relevance,
  every licensed synthetic combination and the covered Moss translations work with
  identifiable provenance. Monadic numerical decision has a proved boundary.
- Ground, variable, filtered, relational and recursive answers expose four-state support
  under the conflict-tolerant policy, with separate completeness and coverage. Every
  claimed proof replays. Errors and partial work never masquerade as falsity. No
  inconsistency silently licenses unrelated database answers.
- Files, projects, modules, APIs, CLI, REPL, tests, formatter and editor work together.
  Normal installs require no development tools. Application claims are reproducible.

## After version 1.0.0

### Phase 39 — Verifying project inputs

**39.1 · Optional build fingerprint check. ✅ COMPLETE.** The [release review](docs/test-audit-release.md)
confirmed that changing declared data can leave a proof byte-identical.
Let callers supply an independently retained project fingerprint to
`project-ask`, project evidence export and supplied project replay.
Check the same build used by that operation. Distinguish a malformed
identifier, failed build, unexpected build, mismatched logical request
and invalid evidence. Support the same effective work limit at export.
Keep the evidence schema and all existing invocations compatible.

**Acceptance.** With the original fingerprint, a data-only change
stops all three commands before producing a verdict or proof. Ordinary
replay still succeeds. Normalized equivalent manifests and relocated
projects still match. Verify changed source, wrong goal, damaged
evidence, missing data, option errors, work and byte ceilings. Exercise
the installed commands and check that a version 1.0.0 reader can replay
the same proof. A fingerprint check makes no claim about which historical
build emitted a record. [Commands](docs/command-line.md#project-ask)
and [checks](LOG.md#step-391).

## Milestone XI — Post-v1 performance at unchanged results

Start from `feature/project-fingerprints` at
`c40967762ce6521812d541b01451adf4bebf254a` (Step 39.1).
Compare to that exact tree and to the immediate parent of each experiment.
The published tag remains a separate compatibility client. Work locally
only. The assignment excludes pushing, releasing, changing a public
signature, language or installation, and adding services. Record local
phase reviews without claiming promotion or remote CI.

**Rules inherited by each step.** Follow [Working a step](#working-a-step)
and the [compatibility matrix and measurement rules](bench/performance/README.md).
Dependencies run in document order unless a step names a narrower
prerequisite. Before each experiment freeze the controls, thresholds,
expected outcomes, budgets and seeds. Test those predictions, including
tiny adverse cases. Check the entire matrix for the affected surfaces.
Log time, CPU, allocation, retention, work, outcome and proof bytes
by workload with the raw data or a reproduction command. Reject any
observable discrepancy or material regression. Preserve the negative
result. Profile the integrated build again after each retained change.
At every phase boundary compare against the fixed reference on the
cumulative workloads and a new holdout, repeat the relevant long gates
and get independent review. Preserve Phases 32 and 37 verbatim.

A declared compiler input changes project IDs by design. Keep experiments
with changed IDs private under the strict contract. Never freeze a stale
stamp, skip the check or filter an ID from a comparison. If blocked,
report the concrete difference and minimum decision for integration,
then continue independent work in isolated builds. Separate **strict v1**
from **internal capacity** throughout. Only the latter may price work
differently. No raised public limits. Confirm a suspected reference bug
with a separate minimized case before deciding what to compare.

### Phase 40 — Recursive support

**40.1 · Establish the baseline. ✅ COMPLETE.** [Results](bench/performance/baseline.md)
and [validation](LOG.md#step-401). From 39.1 build the two pinned native
copies in `bench/performance`. Test the hypothesis that repeated rule
grounding dominates path discovery and recurs in verification. Measure
path growth, a cycle, a dense graph, signed scans, a partial result and
a refusal. Count visits, rounds and discarded renderings in a third build.
Require paired same-revision controls, independent expected states,
cross-replay, unchanged process bytes and clean regression gates.
Reject the attribution if instrumentation changes logical results or
cannot distinguish rendering from saturation. Set the next target by
observed share. This step changes no application code.

**40.1a · Review the measurement tools. ✅ COMPLETE.** [Results](bench/performance/review.md)
and [validation](LOG.md#step-401a). Follow the
[review protocol](bench/performance/review-protocol.md) before 40.2.
Try to falsify saved outcomes and the live comparisons, independently
sample allocation stacks, compare batch noise and distinguish changed
compiler identity from a changed proof. Require detection of deliberate
drift in isolated builds. Preserve original data and strict eligibility.

**40.2 · Remove redundant formatting where proven safe. ✅ COMPLETE (private).**
[Results and compatibility decision](bench/performance/ground.md) and
[validation](LOG.md#step-402).
The path-8 profile attributed 6,034,320 bytes per solve to 13,005
renderings. In a private build prototype a cheap sufficient byte bound inside
`Support.instantiate` against the direct `Rule_syntax.render` path.
Preserve every charge, diagnostic, location and exposed function,
including malformed arguments. Keep the original path for uncertainty.
Try quoted and Unicode names, long role reversals, identity, both signs,
exact and adjacent byte and work limits. Measure renders, allocations,
solve and verified round trip. Reject any changed byte or unbounded scan.
Recalibrate path 8 alongside the candidate with the [grouped pairs](bench/performance/review-protocol.md#path-8-follow-up-after-the-batch-comparison).
Treat timing variation above 10% as inconclusive. Keep any compiler ID
change visible and ineligible under strict v1.
If the bound has little headroom, record the profile and leave 40.3 next.

**40.3 · Freeze a broader rule oracle. ✅ COMPLETE.** [Results](bench/performance/rule-oracle.md)
and [validation](LOG.md#step-403). From 40.1 extend the private
driver and `test/test_support_rules.ml` controls for the risk that a new
join changes only a parent. Enumerate small directed graphs and sign
masks. Generate seeded diamonds, aliases, repeated variables, skew and
irrelevant rules. Cross-check with independent closure, mutate competing
parents and compare proof order, missing reads, exact vs ±1 charges
and recovery. Require each negative control to fail. Record counts and
smallest mismatches before altering enumeration.

**40.4 · Prepare repeated bindings. ✅ COMPLETE (private).**
[Results](bench/performance/bindings.md) and [validation](LOG.md#step-404).
With 40.3, compare bounded
per-rule slot arrays and pre-resolved immutable fields with
`Binding_space.product`, `Rule_engine.each` and `Support.fire`.
Preserve catalog order, overflow, role and alias identity, observer
events and failure precedence. Probe huge products at tiny limits and
fixed terms. Measure grounding calls, preparation, retained bytes and
break-even assignments. Drop the plan if setup dominates or scales
with the unvisited product.

**40.5 · Join on supported terms. ✅ COMPLETE (private).**
[Results](bench/performance/joins.md) and [validation](LOG.md#step-405).
With 40.3–4 controls, compare a
snapshot index keyed by sign, relation and bound positions with exhaustive
`Support.fire`. Enumerate in original assignment order or prove order
restored before commit. Retain full reads for observers. Prove checked
aggregate charges for skipped ranges or use the original scan at the
boundary. Compare sparse and dense fan-out, both signs, aliases and
absent terms. Count candidate visits, probes, bytes and checked time.
Reject a missed reason, adverse memory growth or mere relocation of scans.

**40.6 · Propagate new support. ✅ COMPLETE (private).**
[Results](bench/performance/delta.md) and [validation](LOG.md#step-406).
Compare dependency worklists and
semi-naive rounds in `Support.saturate` with synchronous 40.5 and the
reference. Read one snapshot per round, keep the newest eligible proof,
all alternative applications, duplicate suppression, ordering and the
exact stop on no new key. Test cycles, late proofs, identity changes
and withdrawals in `test/test_session_integrity.ml`. Measure scans,
fresh joins, charged vs physical operations and output growth. Reject
any lost negative dependency or different poll or failure order.

**40.7 · Test recursive capacity privately. ✅ COMPLETE (private).**
[Capacity and phase review](bench/performance/capacity.md) and
[validation](LOG.md#step-407). Using the best measured
40.2–6 prototype in a disposable build, distinguish assignment charges
from required answer size. Try path, cycle and dense 16, chain 128,
then double successful sizes under fresh predeclared caps. Compare a
separate graph closure and parent checker, complete matrix and proof
sizes with strict refusals. Stop before unsafe expansion or unverifiable
output. Account for every changed allowance. Review Phase 40.

**40.7a · Review Phase 40. ✅ COMPLETE (private).**
[Findings](bench/performance/phase40-review.md) and
[validation](LOG.md#step-407a). Compare both private joins against
the exhaustive loop at the index cutoff and on signed edits.
Test whether 40.6 earns its complexity across three further graphs.
Separate catalog heap and residency, then relocate identical probes.
Audit benchmark completion, recording integrity and timing decisions.
Keep all earlier measurements and both private implementations.

### Phase 41 — Signed catalogs and evidence

**41.1 · Locate repeated obligations. ✅ COMPLETE (local).**
[Results](bench/performance/signed.md) and [checks](LOG.md#step-411).
From 40.1 trace
`Runtime.Signed.find`, `Signed_terms` and `Signed_replay` on the
alternating and globally inconsistent scale grids. Count preparations,
reservations, base checks, positive and negative searches, replay and
copies separately. Check conflicting, absent and aliased candidates
and every transition at ±1 against fresh ground calls and the original
scan. Reject attribution that counts work units as time. Include
the [40.7 peak memory follow-up](bench/performance/capacity.md#peak-memory-follow-up)
when separating live heap, allocation and peak residency on people 64.
Balance [launch locations](bench/performance/phase40-review.md#relocating-the-same-executable)
and record collection counts before attributing any residual difference.

**41.2 · Share immutable preparation. ✅ COMPLETE (local, private).**
[Results](bench/performance/shared.md) and [checks](LOG.md#step-412).
Use 41.1 to prototype sharing
validated occurrences, normalized premises, vocabulary or indexes within
one scan. Target repeated signed compilation on the conflict grid.
Compare fresh candidate preparation for renamed, alternating
and absent labels. Test `test/test_bindings.ml` and signed replay with
partial and exhausted budgets. Require the same base cost, first mention,
witness and unchecked suffix. Measure copies, CPU and live heap per row.
Reject even a faster scan that silently admits another row.

**41.3 · Share only assumption-independent work. ✅ COMPLETE (local, rejected).**
[Results](bench/performance/base.md) and [checks](LOG.md#step-413).
Keep 41.2 as the private comparison. Compare reversible
solver state or persistent fragments in `runtime.ml` and `signed_terms.ml`
against 41.2. Roll back after every obligation, including failure.
Interleave opposed queries, aliases, global conflict and changed
vocabularies. Compare exact models, proof choices, allocations and total
checked latency. Reject cross-assumption reuse. Test all 64 names and
the first partial global conflict separately under private accounting
with an independent small-model check and explicit limits.

**41.4 · Separate verification from decoding. ✅ COMPLETE (local, attribution).**
[Results](bench/performance/replay.md) and [checks](LOG.md#step-414).
With 40.1 compare
`evidence.ml`, `evidence_check.ml`, `evidence_json.ml` and generated
codec stages on the original, 52 frozen, large generated and partial
records. Count requests re-solved, structural comparisons, copies and
bytes. Require bidirectional replay and re-export, expected-request
checks, edited valid structures and exact byte, traversal and work
transitions. Reject a test that accepts substituted evidence.

**41.5 · Reduce checker repetition. ✅ COMPLETE (local, private).**
[Results](bench/performance/checker.md) and [checks](LOG.md#step-415).
At the measured 41.4 hotspot
prototype sharing scoped to a single independent verification. Compare
uncached replay, including wrong parents, swapped bindings, repeated
subproofs and contradictory assumptions in `test/test_evidence.ml`.
Require the same charge order and full checks irrespective of producer
state or claimed work. Measure checked nodes, retention and round-trip
cost. Reject keys lacking exact context or evidence equality.

**41.6 · Reduce codec intermediates. ✅ COMPLETE (local, private).**
[Results and phase review](bench/performance/codec.md) and [checks](LOG.md#step-416).
Compare a bounded streaming or
direct buffer path at the largest allocation site in 41.4 against the
existing direct hashing and writer. Test malformed lengths, UTF-8,
depth, truncation, noncanonical input and rejection precedence. Require
identical output, source IDs and ceilings. Measure temporary and peak
bytes for small and near-limit records. Drop complexity without a clear
gain. Review Phase 41.

**41.6a · Review the six signed catalog and evidence studies. ✅ COMPLETE (local).**
Follow the [review protocol](bench/performance/phase41-review-protocol.md).
Recheck the controls and measurements across studies, compare the
implementations on new compound queries and characterize the recorded
short-compound CPU overrun. Preserve the protocols, recordings, work
prices and release behavior. Resolve findings in the review tools.
[Findings](bench/performance/phase41-review.md) and [checks](LOG.md#step-416a).

**Deferred CPU investigation.** All 96 Phase 41 short-compound searches
returned the expected work refusal. Six of 48 concurrent probes and
none of 48 isolated probes exceeded the one-second check. In the
[Phase 42 repeat](bench/performance/project.md#phase-42-review), three
of 48 concurrent and one of 48 isolated calls exceeded a second.
All 96 returned the expected refusal. The cause remains open.
Profile the third and fourth searches on isolated and busy hosts
before considering a kernel change. Keep both limits.

### Phase 42 — Repeated and changed requests

**42.1 · Replay application histories. ✅ COMPLETE (local).**
[Protocol](bench/performance/history-protocol.md),
[results](bench/performance/history.md) and [checks](LOG.md#step-421).
From 40.3 run both revisions
of the 512 approval cases, withdrawals, seeded edit and reversal traces
and interleaved clients through `session.ml`, `session_rules.ml` and
`embedding.ml`. Compare fresh, compiled, cached and failed edits against
the Phase 37 independent predicates and fresh builds. Check both signs,
all reasons, locations, version, cancellation and recovery. Record
invalidations, hit rates, throughput and retained heap over many edits.
Reject state comparisons that overlook changed explanations.

**42.2 · Narrow invalidation. ✅ COMPLETE (local).**
[Protocol](bench/performance/suffix-protocol.md),
[results](bench/performance/suffix.md) and [checks](LOG.md#step-422).
With 42.1 compare dependency-directed
reuse of unchanged passes against current suffix invalidation in
`session_rules.ml`. Include first support after a miss, changed newest
parent, alias merge and split, source movement, conflict and cancellation.
Use forced key collisions and `test/test_session_history.ml`. Require
bounded revision-local storage, independent clients, atomic rollback,
same paid work and fresh proof. Reject gains limited to exact repeats.

**42.3 · Avoid repeated project preparation. ✅ COMPLETE (local).**
[Protocol](bench/performance/project-protocol.md),
[results and phase review](bench/performance/project.md) and
[checks](LOG.md#step-423). Measure
`project_build.ml`, `module_link.ml` and `data_import.ml` on relocated
projects, shared imports, one edited file, changed data and CSV/JSON
pairs. Prototype sharing immutable work within a request if material.
Compare fresh rebuild and the installed roster client. Check missing
files, paths, spans, fingerprint, byte limits and reordered declarations.
Count bytes read, repeated parses and peak space. Reject a stale snapshot,
hidden filesystem cache or delayed error. Review Phase 42.

### Phase 43 — Numerical and other procedures

**43.1 · Locate region growth. ✅ COMPLETE (local).**
[Protocol](bench/performance/regions-protocol.md),
[results](bench/performance/regions.md) and [checks](LOG.md#step-431).
From 40.1 profile
`counting_decision.ml` and `region_automaton.ml` with the two-bound
and credential grids, repeated constraints and exact infeasibility.
Separate matrix generation, reduction, branching, reconstruction and
checking. Compare with exhaustive small populations and Phase 37's
three-count control. Record visited regions, states, integer size and
certificate bytes. Reject any inference from a projected optimum to
a general decision.

**43.2 · Reduce equivalent regions. ✅ COMPLETE (local).**
[Protocol](bench/performance/lazy-protocol.md),
[findings](bench/performance/lazy.md) and [checks](LOG.md#step-432).
Prototype sparse or lazy columns
and proved pruning at the largest 43.1 cost. Start with the matrix
before the single-region test at widths 12 and 13. Check the partial
expansion stops at 14 and 15 and the initial reservation at 16.
Compare direct enumeration
and `test/test_exact_counts.ml`, including empty regions, duplicate
constraints, arithmetic limits and finite vs unrestricted models.
Preserve ordering, certificates, work, completeness and diagnostics.
Measure generated columns, peak storage and checked latency. Separately
test 16 credentials with new private allowances only if bounded.
Reject shortcuts without a checked applicability condition.

**43.3 · Eliminate repeated search states. ✅ COMPLETE (local).**
[Protocol](bench/performance/states-protocol.md),
[findings](bench/performance/states.md) and [checks](LOG.md#step-433).
Compare exact state
memoization or decomposition against the solver retained in 43.2.
Focus on `region_automaton.ml`
where states recur. The baseline already queues each state at most
once per search. Distinguish duplicate successor attempts from
repeated expansion and separate proof checking. Check collisions, branch order, reconstruction and
exhaustion against small independent models and exact comparison tests.
Count distinct states, lookups and retained bytes. Reject a larger
frontier without end-to-end benefit.

**43.4 · Check the remaining profiles. ✅ COMPLETE (local).**
[Protocol](bench/performance/profiles-protocol.md),
[review](bench/performance/profiles.md) and [checks](LOG.md#step-434).
From 40.1 instrument the
offline tour, conformance cases and mixed generated requests through
`derive.ml`, finite and general procedures, quantified relations,
modal, relevance, synthetic and legacy operations. Compare the frozen
oracle where applicable, semantic witnesses elsewhere, including
incomplete and unsupported mixtures. Measure cost shares and repeated
operations. Reject pooled timings as evidence for any one family.
Insert a named implementation step per material independent hotspot
before moving on. Record why cold paths need no rewrite. Review Phase 43.

For 43.5–10 use the [43.4 cases](bench/performance/profiles_cases.py)
and the original controls. Predeclare a separate private comparison
for each cost against 39.1 and the immediate parent. Require benefit
beyond calibrated noise, unchanged answers and limits, and no material
regressions. Preserve the compiler identity rule.

**43.5 · Avoid rebuilding intermediate finite structures. ✅ COMPLETE (local).**
[Protocol](bench/performance/ranks-protocol.md),
[results](bench/performance/ranks.md) and [checks](LOG.md#step-435).
From 43.4, trace `Finite.unrank` through indexed evaluation and the
automatic check on visits and counted carriers. Compare an internal
rank evaluator that constructs a full witness only on success. Keep
checking independent. Preserve rank order, short-circuit evaluation,
all work and interpretation limits, and validation of supplied
structures. Differentially enumerate sizes one and two, then compare
size three and the refusal at four. Test damaged ranks, membership,
tuples and closures. Measure live storage, allocation and checked
time including exported evidence.

**43.6 · Bound the cost of displaying a cancellation. ✅ COMPLETE (local).**
[Protocol](bench/performance/cancel-protocol.md),
[results](bench/performance/cancel.md) and [checks](LOG.md#step-436).
From 43.4, compare `Decide.find_cancellation` with a search that can
skip a provably impossible subtree while accounting exactly for the
depth-first visits it replaces. Preserve the 500,000-node stop, order
of readings, first solution and absence of a display after exhaustion.
Check chains, disconnected terms, repeats, wild subjects, several
particulars, multiple solutions and adjacent cap boundaries against
the original search. Compare verdict, literal order, proof bytes, work,
cost of a full check and replay. Reject a new display where the
original stopped.

**43.7 · Reduce unproductive saturation work. ✅ COMPLETE (local).**
[Protocol](bench/performance/pairs-protocol.md),
[results](bench/performance/pairs.md) and [checks](LOG.md#step-437).
From 43.4, separate donation, addition and deduplication in
`Derive.saturate`. Test an exact guard for impossible donor and host
pairs against the existing prepared terms. Keep both directions,
rule order, all additions, first hit, parent indices, failures and
charges. Test restricted rules, signed occurrences, aliases, passive
inferences, contradictory and unknown cases, tiny proofs and exact
line, size and work cutoffs. Compare full ordered traces, proof replay,
allocation and checked latency on the conformance and distractor grid.

**43.8 · Reduce general count expansion costs. ✅ COMPLETE (local).**
[Protocol](bench/performance/transitions-protocol.md),
[results](bench/performance/transitions.md) and [checks](LOG.md#step-438).
From 43.4, separate transition construction, map comparisons and tree
storage in `Counted_general.expand`. Compare bounded reuse of identical
counter transitions within one expansion. Preserve comparisons and
charges, last witness per mask, family order and full counter-set
equality for termination. Keep fresh expansion on replay. Test
equal masks with different residual counts, exact and upper bounds,
negated relations, wrong roles, damaged layers and cutoff neighbors.
Compare with direct small trees, split out search and checking, and
measure memory and latency across the bound grid.

**43.9 · Reduce allocation during relevance proof checking. ✅ COMPLETE (local).**
[Protocol](bench/performance/flags-protocol.md),
[results](bench/performance/flags.md) and [checks](LOG.md#step-439).
From 43.4, isolate path validation and occurrence classification in
`Relevance.replay`. Test compact per-proof tracking of used occurrences
against ordered flag sets. Keep replay independent, including missing
indices, defect order, repeated premises and every work charge. Test
swapped arms, unseen flags, omitted dependencies and complete versus
partial enumeration with adjacent proof and work limits. Compare
every proof, usage and replay result with direct path enumeration on
small cases. Measure allocation, check time and retention on the
duplicate grid with sufficiently coarse timing spans.

**43.10 · Avoid redundant synthetic premise checks. ✅ COMPLETE (local).**
[Protocol](bench/performance/triples-protocol.md),
[results](bench/performance/triples.md) and [checks](LOG.md#step-4310).
From 43.4, measure failed major and minor pairs before substitution.
Compare skipping all substitutions when the pair alone forces failure
in `Synthetic.instantiate`. Account exactly for every skipped charge
or fall back to the original loop. Preserve candidate order, first
proof, flags, modal alignments, quantity rules and incomplete results.
Test role permutations, repeated premises, successes and misses across
profiles and adjacent budgets, including replay of changed evidence.
Measure checked cost and retention on tiny and distracted cases.

**43.11 · Repeat the cumulative Phase 43 review. ✅ COMPLETE (local).**
[Protocol](bench/performance/phase43-protocol.md),
[review](bench/performance/phase43.md) and [checks](LOG.md#step-4311).
Before Phase 44, cover Steps 43.1–10 with a fresh holdout, the
fixed reference, cumulative checks, relevant long gates and
independent review under the Milestone XI rules. Reconcile the
private trials with the integrated build and record any remaining
blockers. Keep this review local.

**43.11a · Cross-check the Phase 43 prototypes and readers. ✅ COMPLETE (local).**
Follow the [review protocol](bench/performance/phase43-audit-protocol.md).
Run the same requests on the two releases and all eight private
changes separately, including new predictions. Recompute paired
decisions from the original samples and challenge the checks for
incomplete or mismatched records. Preserve historical evidence,
thresholds, public behavior and work limits. Keep the review local.
[Findings](bench/performance/phase43-audit.md) and [checks](LOG.md#step-4311a).

### Phase 44 — Whole application costs and final comparison

**44.1 · Reduce source traversal. ✅ COMPLETE (local).**
[Protocol](bench/performance/traversal-protocol.md),
[results](bench/performance/traversal.md) and [checks](LOG.md#step-441).
From 40.1 and 42.3 trace
`source.ml`, `notation.ml`, `program.ml` and `bin/editor.ml` with
short, long, Unicode, malformed and repeatedly edited documents.
Compare a bounded single-pass position index with existing scans if
profitable. Test formatter idempotence, protocol positions and error
ordering. Count rescanned bytes and allocation. Reject small-file or
memory regressions and changed spans.

**44.2 · Reduce boundary overhead. ✅ COMPLETE (local).**
[Protocol](bench/performance/boundary-protocol.md),
[results](bench/performance/boundary.md) and [checks](LOG.md#step-442).
Profile `bin/runtime_json.ml`,
`tfl_cli.ml`, `tfl_command.ml` and the REPL under tiny calls, large
answers and blocked peers. Separate launch, rendering and transport
from solving. Compare fewer intermediate buffers to current serialization.
Check human and JSON bytes, framing, cancellation, limits and subsequent
requests. Measure throughput, RSS and startup separately. Reject altered
publication or portability. Test build tuning privately only if material.

**44.3 · Integrate and stress. ✅ COMPLETE (local).**
[Protocol](bench/performance/integration-protocol.md),
[results](bench/performance/integration.md) and [checks](LOG.md#step-443).
Run all retained changes and each
isolated contribution against 40.1 on the full Phase 32 paired controls,
original Phase 37 grid and live alternatives, approval histories and
new mixed and holdout sets. Keep recorded checks separate. Stress
long-lived clients at increasing request rates and repeat Phase 33
stops, worker cleanup and recovery. Re-profile CPU, allocation, throughput,
retention and proof equivalence under identical allowances. Reject
unexplained drift. Insert another focused step for each credible
remaining win, then repeat this comparison.

**44.3a · Resolve the editor index controls. ✅ COMPLETE (local).**
[Protocol](bench/performance/editor-recheck-protocol.md),
[results](bench/performance/editor-recheck.md) and [checks](LOG.md#step-443a).
Re-test the unchanged private 44.1 index against the parent and
fixed reference.
Predeclare fresh documents and longer batches for tiny calls and
repeated edits. Compare the original cases in both orders, measure
whole-process peak memory and sample live heap across long edit,
invalidation, close and reopen sequences. Check the actual server's
framing, spans and ordering as well as the independent position model.
Keep the original noise, gain and regression gates. Require a clear
small-file and memory result before considering integration. Preserve
inconclusive controls and stop this line if they remain unresolved.

**44.3b · Isolate UTF-8 normalization. ✅ COMPLETE (local).**
[Protocol](bench/performance/utf8-protocol.md),
[results](bench/performance/utf8.md) and [checks](LOG.md#step-443b).
Test only skipping the copy
of an already valid string in the existing JSON writer. Keep Yojson
scalar rendering, malformed byte escaping, bounds and publication
unchanged. Compare with the parent and 40.1 on the 44.2 workloads,
both orders, fresh strings, blocked peers and the adverse batch
lengths. Check exact bytes, interruption, recovery, timing, allocation,
peak and retained memory in the real engine. Keep the direct writer
rejected. Reject this smaller change on any uncontained regression or
unresolved gate. Do not tune garbage collection for the fixtures.

**44.3c · Repeat integration and stress. ✅ COMPLETE (local).**
[Protocol](bench/performance/reintegration-protocol.md),
[results](bench/performance/reintegration.md) and [checks](LOG.md#step-443c).
Freeze new seeds and
repeat 44.3 against both references after 44.3a–b. Neither trial
qualified for integration. Compare the unchanged real clients,
all historical controls, fresh cases, complete stop counts and the
memory-limited alternatives. Resolve discrepancies before 44.4.

**44.4 · Final confirmation. ✅ COMPLETE (local).**
[Protocol](bench/performance/confirmation-protocol.md),
[results](bench/performance/confirmation.md) and [checks](LOG.md#step-444).
After 44.3c use untouched seeds, clean
locked builds, both long gates, Phase 38 installation and public clients.
Compare the final profile against both baselines. Publish a local
engineering report in `bench/performance` with per-case distributions,
counts, ratios, absolute costs, work, adverse cases, proof and gate
status, uncertainty and rejected experiments. Separate capacity results,
limits and the smallest contract decisions. Clean away private probes.
Require disposition of every material bottleneck, independent review,
no unexplained differences or regressions and no weakened safety.
Document remaining limits and the next credible experiment or reason
to stop. No release or push.

**44.4a · Review the final measurements and decisions. ✅ COMPLETE (local).**
[Findings](bench/performance/reliability.md) and [checks](LOG.md#step-444a).
Follow the [review protocol](bench/performance/reliability-protocol.md).
Measure the sensitivity of the timing rule, repeat the one-second
CPU checks under controlled load and challenge the recording readers.
Independently review the Milestone XI conclusions, including repeated
variables in private joins. Preserve all historical observations,
test limits and production behavior. No new performance phase or push.

**44.4b · Diagnose repeated work in the one-second check. ✅ COMPLETE (local).**
[Protocol](bench/performance/short-search-protocol.md),
[findings](bench/performance/short-search.md) and [checks](LOG.md#step-444b).
Count construction of keys in the four fixed searches. If there is
substantial redundant work, isolate one bounded remedy and compare
it with unmodified builds under the same load. After rejecting the first
cache, [diagnose the cost](bench/performance/short-replay-protocol.md)
and [test one independent alternative](bench/performance/short-writer-protocol.md).
Keep the existing test, search order, charges, limits and compiler
approval rules. Keep changed
compiler IDs private. Separately recheck 40.2 against the missed
join shapes before recommending any next step. No push or release.

## Local integration after Milestone XI

**44.4c · Integrate the two reviewed optimizations. ✅ COMPLETE (local).**
[Results](bench/performance/adoption.md) and [checks](LOG.md#step-444c).
The user approved accurate new compiler fingerprints with fresh
approvals for these changes. The historical strict-ID evaluations
stand. Keep the same stamp algorithm and reject mismatched approvals.
Follow the [integration protocol](bench/performance/adoption-protocol.md).
First share the canonicalization and rule implementations with a
bounded per-search writer. Validate that build alone. Then integrate
only the Step 40.2 grounding bound, independently checking its
behavior against direct rendering and the first build. Compare
the final build with both predecessors. Preserve public signatures,
work charges, first failures, proofs, order and limits. Run focused
tests, the full suite, both long gates and independent review.
No other candidates, push, publication or automatic replacement of
saved approvals.

**44.4d · Check the integrated build beyond the target inputs. ✅ COMPLETE (local).**
[Results](bench/performance/rollout.md) and [checks](LOG.md#step-444d).
Follow the [protocol](bench/performance/rollout-protocol.md).
Build the actual 44.4c distribution twice, test installation, replay
the earlier application grid and compare with the immediate
pre-integration release inputs. Recheck the one-second ceiling under
contention and measure all eight historical graph and catalog cases.
Separate refusals, incomplete results and performance findings. Keep
the 44.4c compiler identity decision, long checks and saved approvals.
No changes to production code, public limits, releases or branches
on the remote. Record adverse and inconclusive results and get an
independent review.

## Milestone XII — Applications of checked reasoning

### Phase 45 — Applied business-rule verification at Northstar Supply

**Complete through Step 45.20.** [Decision and limits](bench/northstar/decision.md).
The [post-phase review](bench/northstar/phase-review.md) confirms the
decision. The single-order timing sample omitted orders with multiple
minimal reasons for original support and orders with the sixth report
present. Both groups were covered by the complete review batches.
See the [review checks](LOG.md#phase-45-review).

Use the reviewed compiler at
`631163e83052d3238acaf9b11c6273553bd9491b`. Given a saved dispute
and the original request, can a fresh process verify every reason
on both sides and what would change the action? Does adding Logibra
to an existing GoRules ZEN workflow improve that review enough to
justify translating and maintaining a second copy of the policy?
Separately, can each method discover an unintended change without
being given a failing order? Human review remains a later study.

The [Phase 37 assessment](bench/compare/README.md) favors a small
Python checker for the tested decision tables. In the [payment
trial](bench/compare/dispute.md), four payments changed state and
twelve kept their state but changed their reasons. All three approaches
recovered the reasons with the same Python postprocessing. A single
proof path missed alternatives. Give each tool credit for what it
supplies and measure the surrounding work separately.
Test whether these findings persist across departments, longer chains,
shared dependencies and successive edits. The default recommendation
is to keep the simplest sufficient implementation.

#### One business and a concrete test

Northstar is a fictional wholesale distributor. Give each department
a versioned policy document, stable rule IDs, source locations and
a stated purpose for each amendment. Follow an order from quotation
through dispatch and, when necessary, replenishment.

| Owner | Decisions and dependencies |
|---|---|
| Sales | Contract eligibility, discount bands and promotional exceptions |
| Finance | Credit clearance, overdue accounts, payment approval and holds |
| Shipping | Free or expedited service, destination and stock requirements |
| Procurement | Supplier eligibility, replenishment and purchasing authority |
| Compliance | Insurance reports, restrictions and explicit objections |
| Management | Delegated authority, waiver scope, expiry and escalation |

Start with expedited dispatch. A qualifying sale, available stock,
positive insurance and credit clearance together support dispatch.
A hold or an adverse insurance report independently opposes dispatch.
Current accounts and approved waivers each establish credit clearance.
The amendment requires a director's signature on the waiver route only.
A separate promotion is meant to leave dispatch unchanged. A faulty
edit makes it a third way to satisfy the credit requirement for
dispatch without changing credit clearance itself.

Use nine independent presence flags for sale, stock, positive insurance,
current account, waiver, director, hold, adverse insurance and promotion.
Every flag is supplied. False means the report is absent. A missing
field is invalid. Dispatch only on support alone. The three versions
share the first three requirements and both grounds for opposition.

These are predictions for all 512 orders per version.

| Version | Additional route required | Support alone | Opposition alone | Both | Neither |
|---|---|---:|---:|---:|---:|
| Original | Current or waiver | 12 | 348 | 36 | 116 |
| Director required | Current or (waiver and director) | 10 | 354 | 30 | 118 |
| Credit bypass | Current or waiver or promotion | 14 | 342 | 42 | 114 |

Of 64 orders meeting the three common requirements, the routes
support 48, 40 and 56 respectively. Three of four hold and adverse
report combinations oppose dispatch. The director rule removes
support in eight cases. The bypass adds it in eight. Only two orders
per edit change permission to dispatch. Another 24 per edit keep
their state but change their minimal reasons. Among the 64, look
for a waiver with either Current or Director in the first comparison,
and a promotion with either Current or Waiver in the second. Include
disputed orders. Check orders individually as well as in aggregate.
These public cases never count as held-out results.

Assume a qualifying sale, stock and positive insurance in each row.
Only the listed extra observations are present. Each comparison
starts from the original version.

| Extra observations | Edit | Expected result |
|---|---|---|
| Current, waiver | Director required | Support remains. Withdrawing Current now removes it. |
| Waiver | Director required | Support alone becomes neither. |
| Waiver, director, hold | Director required | Both signs remain. The positive route now needs Director. |
| Promotion | Credit bypass | Neither becomes support alone despite no route to clearance. |
| Current, adverse insurance | Director required | Both signs remain. Removing the adverse report alone permits dispatch. |
| Hold, promotion | Credit bypass | Opposition alone becomes both. Dispatch is still withheld. |

Also remove the positive insurance report from an otherwise eligible
order. In the absence of opposition, expect neither. An explicit
adverse report instead supplies opposition. Keep the operational
choice to dispatch only on support alone separate from these facts.

#### Rules for this phase

- Work under `bench/northstar/`. Keep previous trials, protocols,
  recordings, the released package, compiler, evidence format and
  public limits intact. Use synthetic data, local processes and
  optional benchmark tools only. No production adapter, hosted
  service, customer contact or change to language semantics.
- Use [named support](docs/support.md) for disputed conclusions.
  Retain each applicable rule and binding, even when a requirement
  also has evidence against it. An absent observation cannot
  supply its opposite. Record support alone, opposition alone, both
  and neither only after complete evaluation. Report invalid input,
  unsupported constructs, solver uncertainty, partial coverage, work
  refusal, timeout and process failure separately. Never count any
  of these as a negative answer or a successful equivalence check.
- Keep three questions separate. What did each source version do?
  Did the change meet its written intent? Does the evidence establish
  the claim for the independently supplied request? A replay of the
  translated rules answers only what that translation entails.
- Compare reasons by stable IDs of the original observations. Keep
  duplicate occurrences distinct. Record rule IDs, bindings and
  locations separately so a rename alone cannot change the reasons.
  In the reason comparison, vary reports tested only for presence.
  A report can itself be adverse. Hold other inputs, policy, date
  and catalog fixed. Test amount and date changes separately.
  Give each policy edit a contract specifying which
  signs, actions or reasons may change, in which direction and where.
- Follow [Working a step](#working-a-step) in order. Commit the study
  design before observations. Record later amendments before reruns
  and retain the original results. Update this plan and `LOG.md`
  with commands, tests, failures and decisions at each step. A
  negative result completes a comparison. Never optimize the kernel
  or loosen a limit to rescue a particular workload.

#### Steps

**45.1 · Freeze the questions and scoring. ✅ COMPLETE (local).**
[Protocol](bench/northstar/protocol.md), [task matrix](bench/northstar/tasks.csv)
and [checks](LOG.md#step-451). Register the comparison before building
the competitors. Define admissible inputs, sources, dates, editable
observations, exclusions and expected outputs. Register sample sizes
by family, seed selection, budgets for time, work and memory, repeats,
stopping rules and the minimum useful gain over the simplest matched
baseline. State a prediction and a result that would overturn it.
Include a simple table where Python should suffice and a disputed
chain where the value of richer evidence is uncertain.

Score one complete review per held-out order, question and version
pair on a domain with independently established answers. Require exact
states, actions, all minimal reasons on both sides, all minimal
permitted edits reversing the action and successful checks of the
saved claims against the supplied request. Score every assigned
review, including refusals and timeouts in the denominator. Compare
the fraction correct and complete within budget first, then total
cost for the same completed work. Score the answer alone, one
derivation and change discovery separately. For discovery count
each version pair and contract once regardless of witness count.
Include a worked scoring example with a missing route and a timeout.

**45.2 · Establish independent answers on the small case. ✅ COMPLETE (local).**
[Reference answers](bench/northstar/dispatch.md) and [checks](LOG.md#step-452).
Turn the dispatch example into an exhaustive fixture. Write expected predicates
from the brief without importing any implementation's interpreter,
translator or search code. Check the counts and examples above. Reuse
the full truth table to compare all subsets and destinations reachable
by adding or withdrawing reports, including mixed edits. On this
toy domain all nine reports may vary. Cross-check missing, redundant,
conflicting and unrelated observations by hand. Detect a dropped
condition and a missing alternative even when the action agrees.

**45.3 · Write the initial departmental policies. ✅ COMPLETE (local).**
[January snapshot and hand trace](bench/northstar/policies/2025-01/README.md),
[dependency map](bench/northstar/policies/2025-01/dependencies.csv) and
[checks](LOG.md#step-453). Start with one snapshot covering the six
owners. Include end-to-end decisions,
exceptions, two independent routes to one conclusion and a prerequisite
shared across departments. Keep authored policy separate from
generated scale fixtures. Map each requirement to source rows.
Trace one order across owners by hand and check the
dependency map for missing inputs, cycles and unreachable rules.

**45.4 · Execute the original policies. ✅ COMPLETE (local).**
[Source execution](bench/northstar/zen.md), [recorded counts](bench/northstar/zen_run/summary.json)
and [checks](LOG.md#step-454). Use GoRules ZEN and a
documented subset of its decision graphs as the source of execution
for the departmental tables. Start with the [collect-table
subset](bench/compare/policy_protocol.md). Document and test each
extension, including data passed between tables. Use integer cents,
explicit flags and dated snapshots. Reject unmodeled priority,
defaults, expressions and conversions. Compare intermediate hits and
final signs with 45.2 and hand-derived boundary cases. Check one cent
and one day either side of cutoffs. Retain source row IDs, trace
output and exact requests. Keep recursion outside this comparison
where the original engine has no corresponding semantics.

**45.5 · Build the revision history. ✅ COMPLETE (local).**
[Ledger](bench/northstar/history-ledger.md), [twelve monthly snapshots](bench/northstar/history.md)
and [checks](LOG.md#step-455). Extend the working example to
twelve monthly snapshots targeting 100–300 interconnected rules per
snapshot. Store a base and dated changes. Write a ledger of the scope
and invariants of each change before introducing faults. Check the
reconstructed snapshots against the ledger and source engine on
boundary orders. Hold the order and evaluation date fixed when
comparing revisions. Test date rollover separately. Count distinct
rules, fields, bindings, reachable rules and longest chains. Preserve
oversized cases. The [rule field check](lib/tfl/rule_syntax.ml) counts
heads and body conditions together against the [1,024-field
limit](lib/tfl/limits.ml). Try each whole policy first. Report any
partitioning and its cost separately.

**45.6 · Prepare the change challenge. ✅ COMPLETE (local).**
[Contracts](bench/northstar/challenge-ledger.md), [development results](bench/northstar/challenge.md),
[additional controls](bench/northstar/challenge-controls.md) and
[checks](LOG.md#step-456). Generate correct and faulty
development edits from the intent ledger. Include equivalent rewrites,
expansion, restriction, scoped exceptions, threshold shifts, missing
prerequisites, changed signs, extra approvals and cross-department
effects. Include unchanged decisions with altered reasons and cases where
gains and losses cancel in aggregate. Establish labels independently
of mutation names. A syntactic fault can be behaviorally inert.
Check finite labels against independent predicates and both source
versions. Flag disagreements for investigation. On larger domains
a confirmed witness establishes a violation. An unsuccessful sample
leaves preservation unresolved.

For the primary review, choose bounded sets of variable reports inside
the full policies. Require cross-department dependencies and shared
routes beyond the public dispatch example. Enumerate each set against
independent predicates as in 45.2. Verify the same orders in ZEN.
Keep larger, sampled cases separate.

Reserve distinct rule structures, combinations of edits and a separate
maintenance request. Freeze the generator, selection, labeling and
duplicate checks on development data. Derive final seeds from the
first commit freezing all implementations under a rule fixed in 45.1.
Keep labels, mutation names and failing orders out of discovery inputs.
Where practical, assign adapters and hidden cases to isolated agents
working from the same brief. Record exposure to generator code and
cases. Reproducible generation alone cannot guarantee blindness.

**45.7 · Establish the Python baseline. ✅ COMPLETE (local).**
[Registration](bench/northstar/python-protocol.md), [results and limits](bench/northstar/python.md)
and [checks](LOG.md#step-457). Compare fixed regression
tests and boundary-aware property tests against direct Python evaluation
with indexed dependencies and exact finite enumeration or a justified
partition where feasible. Include the native ZEN trace and a small
Python record of the decision and source rows that a second program
can check. Search for newly permitted and newly rejected orders,
changes in either sign and changes outside the intended scope.
Reproduce each reported witness by running the same input through
both original versions. A clean sample leaves the unsearched domain
unresolved.

**45.8 · Evaluate Logibra on the same requests. ✅ COMPLETE (local).**
[Registration](bench/northstar/logibra-protocol.md), [results and limits](bench/northstar/logibra.md)
and [checks](LOG.md#step-458). All eight violations had confirmed
witnesses. All 16 discovery batches timed out during replay. The
192 development reviews agreed with Python under offline grading.
Use the existing
public support operations and checked evidence. Preserve rule IDs,
bindings, signs and source occurrences through translation. Compare
intermediate conclusions with source traces and independent predicates.
Test missing, duplicated, reordered and conflicting facts, exhausted
budgets and recovery. Identify every host calculation, including date
selection, amount partitioning and witness search. Report translation
losses and unsupported cases. Use the same candidate orders and
search procedure as Python when comparing evaluators. Charge the host
work to each approach.

**45.9 · Compare symbolic change search. ✅ COMPLETE (local).**
[Registration](bench/northstar/symbolic-protocol.md), [results and limits](bench/northstar/symbolic.md)
and [checks](LOG.md#step-459). All 252 solver answers agreed with
exhaustive checks. Z3 found all eight violations and completed all
16 development pairs. Indexed Python also did so in less elapsed time.
Use Z3 on the explicitly
shared fragment to search for a violating input without an example.
Represent the two signs independently. Check both inclusion directions,
scoped edits and preservation of all four states. Compare against
exhaustive answers on small domains. Recheck models in the source
engine and identify the assumptions behind each unsatisfiable result.
Keep unknown and timeout separate. Never infer equivalence of the
original documents solely from their encodings.

**45.10 · Challenge deeper dependencies. ✅ COMPLETE (local).**
[Registration](bench/northstar/graph-protocol.md), [report](bench/northstar/graphs.md)
and [checks](LOG.md#step-4510). Indexed Python matched all 35 graphs.
Logibra matched 27 and reached the work limit on eight. All five
unstarted rings gave neither sign for every pair in both methods.
Vary depth, branching,
shared paths, duplicated evidence and the number of irrelevant rules
independently. Include delegated authority with and without a starting
fact in a cycle. Compare Logibra and indexed Python to an independent
finite closure on small graphs. Require both signed results. Removing
the only starting fact must leave no support from the cycle alone.
Keep these tests separate from claims about the ZEN graphs.

**45.11 · Check graph alternatives. ✅ COMPLETE (local).**
[Registration](bench/northstar/alternatives-protocol.md), [results](bench/northstar/alternatives.md)
and [checks](LOG.md#step-4511). SQLite and SWI-Prolog matched both
signs and every immediate application on all 35 graphs. The shared
host produced the same compact certificates as indexed Python.
Run recursive SQLite queries and
either Soufflé or SWI-Prolog where available on the same finite
relations. Document the choice and inspect native explanation features.
Check agreement on both signs before comparing cost. Distinguish
reachability from a complete account of alternative causes. Record
any tool or feature that cannot participate and why.

**45.12 · Recover alternative reasons. ✅ COMPLETE (local).**
[Registration](bench/northstar/reasons-protocol.md), [results](bench/northstar/reasons.md)
and [checks](LOG.md#step-4512). The cited parents of all final Logibra
proofs missed 40 of 1,744 public dispatch reasons. Shared reconstruction
from all applicable instances recovered every expected reason from
each completed record. Retain the eight prior graph refusals.
For each sign compare one
proof, all applicable rule instances and all inclusion-minimal sets of
observations sufficient for that sign. No proper subset of such a set
suffices. The [support record](docs/support.md#rules-in-support-mode)
cites one parent per condition in each application. Test following
those links alone, then reconstruct alternatives from all grounded
applications. Use the same reconstruction for every comparable
record. Check against the subset answers in 45.2. Include a duplicate
report, a rule rename, a shared dependency and a cycle. A circular
argument cannot supply a missing starting fact. Show source locations
for a dispute, an absence, an unintended change and a change to reasons
alone. Identify unmet conditions on each blocked route.

**45.13 · Verify what would change the decision. ✅ COMPLETE (local).**
[Registration](bench/northstar/edits-protocol.md), [results](bench/northstar/edits.md)
and [checks](LOG.md#step-4513). Fresh ZEN execution confirmed every
minimal edit list on all 2,176 versioned inputs for all three workflows.
In 1,044 public inputs, reversal required both adding and withdrawing
reports. In 192 development inputs the fixed objection prevented any
reversal. Following cited proofs alone could leave support intact.

Find minimal withdrawals eliminating a sign and additions supplying
a missing one.
Separately find minimal permitted edits reversing the action. Getting
from opposition alone to dispatch can require both adding support and
removing opposition. Only change editable source observations. A
withdrawal never asserts the opposite. Recompute all derived facts
and both signs from scratch in the source system. Check admissibility,
the claimed effect and every admissible proper subset of the edit.
Compare complete lists with 45.2. Distinguish no permitted solution
under exhaustive search from an incomplete search or a single witness.

**45.14 · Check saved claims against an external request. ✅ COMPLETE (local).**
[Registration](bench/northstar/external-protocol.md), [results](bench/northstar/external.md)
and [checks](LOG.md#step-4514). Each of the three workflows accepted
2,176 intact reviews and all nine paired controls and rejected the
nine challenged claims. Embedded replay accepted five valid proofs
for other requests. Supplying the independent expected translation
rejected all five. The remaining two challenge pairs are in 45.15.

Build a separate checker of source applications and completeness for the
bounded comparison. Keep it independent of the producer's translation
and explanation code. Give a fresh process the serialized artifact
and the separately retained source, version,
observations, date, question and intent. Distinguish [embedded and
expected request replay](docs/evidence.md#replay) from checking the
business inputs and translation. A [project
fingerprint](docs/projects.md#checking-a-saved-fingerprint) does not
establish which business policy was authorized. Replay old
records against the old request after an update. Test a valid record
for another order or revision, a changed unused rule, a different
question, wrong binding or sign, a broken parent and an omitted
uncited route with consistent numbering. Include valid controls.
Require rejection at the layer responsible for each claim. Removing
an alternative can leave one valid proof while defeating completeness.

**45.15 · Isolate the contribution of Logibra. ✅ COMPLETE (local).**
[Registration](bench/northstar/hybrid-protocol.md), [results](bench/northstar/hybrid.md)
and [checks](LOG.md#step-4515). All three ZEN workflows matched on
2,176 versioned inputs. Substitution took 33.706 s against 15.369 s
for ZEN with Python. Addition cost another 20.502 s and caught no
additional errors on eleven challenges. Both translation checks caught
the missing Director condition even when the order was unaffected.
Keep this rehearsal separate from the reserved comparisons.

Compare two reviews of the same ZEN decisions, one using Python and one using Logibra
in place of the work it can perform. Hold trace access, requested
outputs, common analysis and scoring fixed. Separately add Logibra
to the complete Python workflow and count additional errors caught
and extra cost. Retain direct Python and Logibra results. Charge
extraction, translation and second evaluations where incurred.

Test a translation that drops a requirement.
Native replay should accept a valid proof for the altered translation.
The source check must catch the discrepancy. Include an order where
the answer agrees anyway and one where the missing condition matters.
List exactly what each checker validates, shared code and data,
when the engine runs again and what the reviewer must still trust.
A separate process alone establishes no implementation independence.

**45.16 · Run the withheld comparison. ✅ COMPLETE (local).**
[Registration](bench/northstar/reserved-protocol.md), [results](bench/northstar/reserved.md),
[counterexamples](bench/northstar/reserved-examples.md) and [checks](LOG.md#step-4516).
All five reviewers achieved 384/384 on each set. Both signs stayed
the same while reasons changed on 170 of 768 orders. Python and Z3
settled every discovery pair. Logibra found all 32 violations but timed
out during checking on all 64 pairs. Only 24 first counterexamples had
both native proofs replayed in time. All original scores stand.

Rehearse on public examples.
Commit the frozen adapters, search, checkers, scoring, timers and
dependencies before deriving the final cases. Run discovery before
revealing individual orders. Save initial answers before examining
labels. Report results per family and method for the full population
and the common supported subset. Show coverage of each. Count true
detections, false alarms, missed violations, false
claims of preservation, inconclusive cases, invalid witnesses and
incomplete explanations. Report detection rates with denominators
and score changes to reasons alone separately from changes to outcomes.
Keep unresolved labels visible outside accuracy calculations. Verify
every claimed counterexample in both original versions. Give each
material disagreement a reproducible small example. Retain original
scores. Any correction after exposure needs fresh cases for confirmation.

**45.17 · Measure end-to-end cost. ✅ COMPLETE (local).**
[Registration](bench/northstar/timing-protocol.md), [results](bench/northstar/timing.md)
and [verification](LOG.md#step-4517). All 5,184 timed reviews and
2,592 warm-ups checked. Logibra won zero of 54 cold rounds. Warm
slowdowns exceeded both sets' calibrated margins in every family,
withholding the timing verdict. Both Logibra workflows reached the
work limit at 200 and 400 rules in the chain series and completed
400 rules with a short chain. No change to the compiler or budgets.

Use the frozen code and identical
requests. Measure total time from request to checked result. Also
separate answer, explanation, export, replay and independent checking
costs. Include cold startup, preparation, repeated queries, single-rule
edits, memory, work, artifact sizes, refusals and timeouts. Grow cases
geometrically within the registered budgets. Use paired repetitions
in both orders and [same-build noise controls](bench/performance/README.md)
for each tool. Compare minimal and functionally matched implementations
separately. Retain distributions and failed pairs. Only compare times
for equal completed obligations. Work units are specific to each engine.

**45.18 · Measure maintenance. ✅ COMPLETE (local).**
[Brief](bench/northstar/maintenance-protocol.md), [report](bench/northstar/maintenance.md)
and [checks](LOG.md#step-4518). The ledger reserved a slot without
a concrete request. Registered a new cross-owner July waiver pilot
before implementing it. All five workflows checked 640/640 comparisons
and replayed 64/64 old receipts. Two new rules and a shared loader
sufficed. No per-method rule copies or new dependencies. Only five
permissions changed while 84 orders had different minimal edits.

Reveal the same reserved requirement
change to each implementation starting at the freeze in 45.16. Recheck
old decisions, new boundary cases and replay of pre-change records.
Count changed files, edits, duplicated policy logic, dependencies
and reusable versus task-specific code. Do not convert
these counts into estimates of developer productivity.

**45.19 · Make results reproducible. ✅ COMPLETE (local).**
[Offline procedure](bench/northstar/study-protocol.md),
[report](bench/northstar/study.md), [JSON](bench/northstar/study.json)
and [checks](LOG.md#step-4519). Rebuilt 19 grades for all 15 task
rows. Both outputs matched byte for byte in a fresh build. The reader
keeps partial detections, timeouts and work refusals visible. No new
measurements or changes to the registered decisions.

Save local commands, pinned
inputs, environment, raw observations, a machine-readable summary and
a report that a second reviewer can regenerate offline. Check the
expected case list against the records. Test the reader against
missing cases, mismatched versions, swapped implementations and
failed runs. Rebuild the summary from the retained data and require
the same classifications, counts and decisions.

**45.20 · Decide whether to continue. ✅ COMPLETE on `next` at `092ef02`.**
[Registration](bench/northstar/replication-protocol.md),
[reproduction](bench/northstar/replication.md),
[repeat results](bench/northstar/replication.json),
[decision](bench/northstar/decision.md) and [checks](LOG.md#step-4520).
Each workflow checked all 768 order comparisons in both
collections. Logibra gained no reviews and won no paired timing rounds.
Exhaustive Python settled all 64 bounded changes. Logibra found the
same 32 violations but timed out on 61 searches in the repeat. Keep
ZEN with indexed Python for review and exhaustive Python on these
grids. Reopen only with new evidence or a distinct unmet requirement.

Reproduce the study from a
clean checkout using the frozen revisions, seeds and optional tools.
Obtain independent review. For every recommendation
cite the experiment, confidence, limitations and what would change
the decision. Follow the normal phase completion checks on `next`.
Any promotion to `main` or release is separate.

#### Decision at completion

Prefer the simplest method that meets the declared obligations for
each workload. Recommend Logibra or the hybrid for an external trial
only if a repeatable advantage survives a functionally matched baseline
on held-out cases, the relevant answers and witnesses check out, and
the cost fits the registered budget. Require the difference registered
in 45.1 and show which step actually produced it. A gain that disappears
when both workflows use the same reconstruction, or depends on a
correctable baseline error, gives no reason to switch. Include the cost
of verifying that the translation preserves the source policy.
An unexplained wrong decision or accepted false evidence disqualifies
that approach for the affected task. Report insufficient evidence
when coverage or noise prevents a decision.

If ordinary tools suffice, say so and stop. If a specific gap remains,
identify the smallest engineering experiment that could change the
result. If richer explanations merit a user study, prepare a separate
reviewer exercise measuring correct diagnoses, missed conflicts, time
and successful verification by a second person. Synthetic cases cannot
establish reviewer preference, production reliability or willingness
to pay.

### Phase 46 — Checking a complete answer from another rule engine

**Question.** When an evaluator sends a result to a second project,
can the recipient check that it includes every supported answer and
no invented answers for the intended facts and rules? Establish a
specific need and a shortcoming of an existing method before spending
time on a Logibra integration. A negative assessment completes the
investigation.

Keep this separate from Northstar. Work under `bench/certificates/`
with local, public or synthetic inputs. Preserve existing recordings,
language semantics, limits and interfaces. No new service, customer
contact, mandatory dependencies or performance work. Distinguish an
independently supplied request from an independently implemented
checker. A second process running the same verifier supplies only
the former when given the right request.

**46.1 · Identify an obligation and a credible alternative.**
Compare public requirements for checked results, the closest available
tools and the current [evidence boundary](docs/evidence.md#replay).
Separate deployed requirements, research examples and proposed designs.
Choose at most one narrowly matched case. Give a worked example, a
nearby failure, explicit exclusions, a way to falsify the advantage
and a decision about further work. Stop if there is no grounded case.

For a concrete feasibility check, use the existing private Northstar
drivers without modifying them. Start with A reached and edges A→B,
A→C, B→C, C→B, X→Y and Y→X. Propagate positive reachability only.
Expect C supported and neither sign for X. Remove A→C. Expect the same
answers, valid embedded replay and rejection when the original request
is supplied. Changing only the question must also fail the request
check. A one-unit verification budget must refuse an intact proof.
Use the existing eight-million-unit ceiling otherwise and a ten-second
process limit. Preserve unexpected results. This tests request binding,
without measuring performance or awarding adoption credit.

**Complete.** The [case and controls](bench/certificates/README.md)
show that replay can reject a changed request even with the same answer.
Direct support still reruns the same reasoning code. The case justifies
one test of ordinary methods. No unmet customer need or advantage for
Logibra has been established. See the [record](LOG.md#step-461).

**46.2 · Test whether an ordinary checker already suffices.**
Only if 46.1 identifies a case, register the smallest comparison before
running it. Start with a recipient holding the original directed edges,
start vertex and rule. Compare direct traversal with checking a supplied
derivation for every reported vertex plus closure over all edges from
reported vertices. Use an independent finite reference, include
unreachable cycles, multiple paths, stale inputs and interrupted checks.
Require identical obligations and separately retained requests. Count
work to build and check the record, including any translation. No proof
of absence outside the given finite input.

**Complete.** Both methods matched the independent reference on all
12,288 candidate sets. Direct traversal required smaller records and
no supplied parent links. See the [protocol](bench/certificates/protocol.md),
[results and limits](bench/certificates/comparison.md) and [record](LOG.md#step-462).

**46.3 · Decide whether any gap remains.**
If either ordinary method meets the documented need, recommend it and
close the phase. Otherwise name the exact missed requirement and
reproduce it against the strongest applicable alternative, including
existing Datalog certificate checking where applicable. Propose a
separate engineering experiment only if the gap survives and Logibra
could meet it without relaxing the obligation. Record uncertainty and
obtain independent review before the usual phase completion checks.

**Complete.** Use direct traversal against the retained request for
this case. Both ordinary approaches met the registered requirements.
The [decision](bench/certificates/decision.md) records the evidence,
scope and conditions for reconsideration. See the [review](LOG.md#step-463).

## Release 1.1.0

**Complete, 2026-12-28.** [Term Logibra 1.1.0](https://github.com/kserrec/logibra/releases/tag/v1.1.0)
ships commit `22d735c`. The [download verification](LOG.md#release-110-publication)
passed for both the archive and the checksum. The 1.0.0 files remain available.

Use the [distribution procedure](docs/distribution.md#release-decision)
for the reviewed code on `90f96fb`. Keep the 1.0.0 tag and downloads
intact. Change only packaging, its validation and the release documents.
Preserve the language, evidence schemas, work limits and dependency lock.
Explain the compiler identity change and require a fresh review of
saved project fingerprints.

Check the locked build, installed library, project controls, two
independent archive builds, offline installation and replay with the
published 1.0.0 binaries. Require passing CI on `next` before promoting
the exact candidate. Verify `main` and the annotated tag, publish the
archive and checksum, then repeat verification from the download.
Record the [release checks](LOG.md#release-110) separately from the
historical 1.0.0 results.
