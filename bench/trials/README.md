# Term Logibra comparative trials

[Protocol](protocol.md) · [Predeclared answers](expected.json) · [Programs](programs.py) · [Independent checks](checks.py)

Run from the root of a [source checkout](../../README.md#build-and-test-from-source).
Use Python 3.9 or newer. Live database comparisons also need Racket with
its Datalog collection. The numerical trial uses the `lp_solve` executable
(5.5.2.5 here). The trial programs use local processes only.
The comparison tools stay outside Logibra's package dependencies.
The [follow-up review](../../docs/test-audit-trials.md) covers independent
checks, repeat measurements and the effects of input formatting.

```sh
opam exec -- dune build bench/trials/trial.exe bin/tfl_command.exe
python3 -ESB bench/trials/run.py
```

To inspect the inputs and answers for one task or collect new timings
on standard output, use `classes`, `routes` or `counts`. Measurement prints its summary
to standard error and the complete recording to standard output.
It leaves the checked-in results alone.

```sh
python3 -ESB bench/trials/run.py --show classes
python3 -ESB bench/trials/run.py --measure classes
```

To check Logibra against the saved observations without the comparison
tools, use the following command. This mode **does not run the alternatives**.
It rebuilds every input, checks the recorded answers against the independent
targets, runs Logibra again, compares evidence sizes and work, and checks
the reported medians and ranges. It also runs the [driver regression
tests](test_trials.py). A live run fails when a required tool is missing.

```sh
opam exec -- dune build @bench/trials/recorded --sandbox=copy --force
```

## How to read the tables

The four numbered rows give medians for the snapshots fixed by the
[protocol](protocol.md) at commit `dd943fd`. The sample range covers
all 36 individual measurements per side in that column. Pairs put Logibra first.
Input bytes include the entire UTF-8 request. The [OCaml driver](trial.ml)
uses compact JSON to pass fields to public operations. This transport is
local to the experiment. Source size includes those field names and
escaping. It excludes both drivers and shared test code.

Work counts the units reported by the Logibra operation. Compilation
of the base file has its own limits. Evidence bytes count a complete
export with the request. The driver checks the record against that request,
then the built `tfl` command replays it and rejects a truncated copy.
The other tools have no corresponding Logibra work unit or evidence size.

The host ran Ubuntu 24.04.5 on an Intel Core i5-8350U with OCaml 4.14.5,
Dune 3.25.0, Python 3.12.3 and Racket 8.10 CS. The Datalog collection
checksum was `d6557f7f2d6a918348195c6121e2ef52cccd341c`. Each fresh
median includes process startup, input, solving, output and process exit.
The Python clock stops before the host normalizes the answers or checks
them. Logibra has already classified its rows by then. Datalog still
needs the host to combine the signs and restore missing pairs. The
optimizer needs it to compare the two bounds with the threshold.
The warm medians include parsing and fresh evaluation within each process.
The OCaml driver uses elapsed wall time and the Racket driver uses its
monotonic clock. Both keep every answer in the batch for comparison
after timing. Samples include any garbage collection. Ordinary solver
checks run as usual. Extra proof export and replay run separately.
The raw recordings include all nine samples per cell in milliseconds.
These small local measurements are descriptive. There is no speed gate.

## Eligibility

[Raw inputs and observations](classes.json)

| Revision | Input bytes | Work | Evidence bytes | Fresh ms | Warm ms |
|---|---:|---:|---:|---:|---:|
| classes 0 | 197 / 214 | 92090 | 11437 | 4.787 / 741.653 | 0.792 / 0.748 |
| classes 1 | 216 / 243 | 99596 | 12371 | 5.676 / 839.981 | 0.973 / 0.952 |
| classes 2 | 199 / 216 | 93358 | 11425 | 5.169 / 759.707 | 0.827 / 0.883 |
| classes 3 | 214 / 231 | 58148 | 12056 | 4.820 / 738.159 | 0.316 / 0.793 |
| Sample range | — | — | — | 3.872–9.337 / 668.120–870.722 | 0.279–1.427 / 0.650–1.556 |

Both programs returned **16 correct classifications** with no refusals.
Cal moved from open to yes when visitors gained access. Withdrawing the
staff inclusion left Ada open. Ben's conflicting memberships then made
the entire theory inconsistent. The Datalog result still contains three
positive tuples and one negative tuple at that point. The caller must
recognize the overlap before reporting even Dia's answer.

Both start with four facts and four classification statements. Each
revision changes one statement in each program. Logibra asks once with
`±?who+Eligible` (15 bytes). The [Racket driver](datalog.rkt) asks
`"eligible"(X)?` and `"ineligible"(X)?` (31 bytes together, including
the separating newline). The Python host checks explicit signs.
Both encode the needed rules directly. The consistency check and open
answers come with the Logibra operation. Cal's first record includes
a model on each side. Ada's includes a refutation of the denial. The
Datalog calls here return tuples only.

A spelling choice reverses the size ordering. In the installed Racket
collection, feeding an unquoted predicate from `datalog/parse` straight
to `datalog/eval` retained its source location in the runtime key. Even
`fellow(ada). fellow(X)?` gave no rows on that route. String predicates
avoid this. Outside timing the driver also ran the unquoted clauses
through `#lang datalog` and matched all tuples. The initial unquoted
clauses and questions take **186 bytes** before the language header,
compared with 214 quoted and 197 for this Logibra request. There is no
demonstrated general size or maintenance advantage.

The fresh timing gap includes Racket startup and loading its libraries.
The warm medians favor different programs on different revisions.
The clearest gain here is the checked explanation.

## Escalation routes

[Raw inputs and observations](routes.json)

| Revision | Input bytes | Work | Evidence bytes | Fresh ms | Warm ms |
|---|---:|---:|---:|---:|---:|
| routes 0 | 359 / 208 | 355335 | 11673 | 4.877 / 720.109 | 0.848 / 1.339 |
| routes 1 | 383 / 228 | 357015 | 15496 | 5.275 / 813.715 | 0.962 / 2.081 |
| routes 2 | 359 / 208 | 355922 | 12083 | 5.877 / 928.066 | 1.070 / 1.354 |
| routes 3 | 333 / 186 | 248657 | 9921 | 5.590 / 863.531 | 0.575 / 0.873 |
| Sample range | — | — | — | 4.365–9.382 / 669.413–1093.276 | 0.513–1.418 / 0.793–3.302 |

Both sides matched **64 pair states**, with no refusals. Five, nine,
six and three pairs respectively had positive support. The explicit
denial of lead→ops remained present. Adding that direct edge changed
the answer from opposed-only to both and enabled the two self-routes.
Withdrawing ops→lead broke the cycle. Only the second withdrawal
removed the last path from desk to lead.

Both programs start with four edges, one denial and two rules. Each
edit changes one edge. Logibra asks for the full two-column selection
in one call, including the query and column names in 65 bytes of JSON.
Datalog asks for two relations in 28 bytes and the host restores the
four-state table over the known catalog. Datalog expresses the recursion
directly and has the smaller input on every revision, even with quotes.
There is **no demonstrated TFL advantage for expressing reachability**
or maintaining these links. Logibra gives the caller both signs and
the missing pairs together.

The first Logibra record cites two distinct applications for desk→lead,
one through ops and one through legal. Each has two parents. The
[checks](checks.py) follow the proof bindings across the edits and
require the legal route alone and then no support. Datalog returned
the endpoint once in each of the first three snapshots. A path trace
would require more work from that caller.

Logibra had lower warm medians on all four snapshots against this
particular Racket interpreter. Four teams give no evidence about scaling.

## Missing credentials

[Raw inputs and observations](counts.json)

| Revision | Input bytes | Work | Evidence bytes | Fresh ms | Warm ms |
|---|---:|---:|---:|---:|---:|
| counts 0 | 149 / 106 | 3231 | 1375 | 3.574 / 4.353 | — |
| counts 1 | 195 / 122 | 27382 | 2016 | 3.801 / 4.270 | — |
| counts 2 | 197 / 120 | 19277 | 1998 | 4.047 / 4.544 | — |
| counts 3 | 230 / 144 | 15474 | 2116 | 3.658 / 4.522 | — |
| Sample range | — | — | — | 3.413–8.018 / 3.927–6.608 | — |

Both programs matched **four decisions**, with no refusals. Each
revision has 216 candidate triples. The [checker](checks.py) determines
which satisfy the conditions, checks the optimizer's exact integer
objectives and assignments, and maps the Logibra models back to the
same three coordinates. Two explicit infeasibility reports are required
for the conflict. An error or missing assignment cannot count as one.

Let x count applicants missing only a badge, y those missing only a
diploma and z those missing both. The two exception totals are x + z
and y + z. Adding them counts z twice. For the first two revisions,
the number missing something is therefore at most 2 + 3 − z.

| Revision | Feasible triples | Range | At most four? | Why |
|---|---:|---|---|---|
| 0 | 20 | 0–5 | Open | No exceptions are required. Two missing only badges and three missing only diplomas also work. |
| 1 | 8 | 1–4 | Yes | One must lack both. The upper bound is attained by (1, 2, 1). |
| 2 | 6 | 5–7 | No | Exactly five lack badges. At most two more lack only diplomas. |
| 3 | 0 | Empty | Conflict | Exactly five and at most two missing badges cannot coexist. |

This arithmetic explains the results independently. Logibra returns
checked models, refutations or a base conflict. For example, its first
countermodel has two applicants with only a diploma and three with
only a badge. Its other model has no applicants. The optimizer gives
the actual extrema and concrete assignments on feasible inputs.
The recordings store each optimum as `[value, x, y, z]`, with `null`
for an explicitly infeasible solve. These outputs alone do not certify
optimality. The independent enumeration does that for these inputs.

The initial problem has two constraints in each system, plus the
optimizer's integrality declaration. One addition, one replacement
and one further addition suffice on both sides. The Logibra goal
takes 43 bytes in the typed request. It asks about the original
intersection directly. The alternative uses two 16-byte objective
lines, each followed by the same constraints and declaration (37, 45,
44 and 56 shared bytes respectively). The caller designs the three
regions, compares the extrema with four and combines both statuses.
The optimizer wins on rendered size and reports a sharper interval.
Logibra avoids that manual translation and supplies replayable evidence.

Fresh timings compare one Logibra invocation to the combined time of
two solver invocations. Logibra's medians were lower. The different
process counts and outputs prevent an inference about algorithmic
speed. No in-process optimizer timing was taken.

## What the trials establish

All twelve revisions agreed on the questions asked. The comparisons
show a practical gain for Logibra when a caller needs checked evidence,
explicit open answers or provenance through a dispute. The alternative
programs for routes and counts were smaller. The two database programs
were equally easy to change by the registered measure of edited
statements. No trial establishes an overall language winner, a
scaling result or a preference among human readers.
