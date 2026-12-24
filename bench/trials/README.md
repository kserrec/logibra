# Term Logibra comparative trials

[Protocol](protocol.md) · [Predeclared answers](expected.json) · [Programs](programs.py) · [Independent checks](checks.py)

Run from the root of a [source checkout](../../README.md#build-and-test-from-source).
Use Python 3.9 or newer. Live database comparisons also need Racket with
its Datalog collection. The trial programs use local processes only.
The comparison tools stay outside Logibra's package dependencies.

```sh
opam exec -- dune build bench/trials/trial.exe bin/tfl_command.exe
python3 -ESB bench/trials/run.py
```

To inspect the inputs and answers for one task or collect new timings
on standard output, use the task name. Measurement prints its summary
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
the reported medians. A live run fails when a required tool is missing.

```sh
opam exec -- dune build @bench/trials/recorded --sandbox=copy --force
```

## How to read the tables

Each row is one snapshot in the order fixed by the
[protocol](protocol.md) at commit `dd943fd`. Pairs put Logibra first.
Input bytes include the entire UTF-8 request. The [OCaml driver](trial.ml)
uses compact JSON to pass fields to public operations. This transport is
local to the experiment. Source size includes those field names and
escaping. It excludes both drivers and shared test code.

Work counts the units reported by the Logibra operation. Compilation
of the base file has its own limits. Evidence bytes count a complete
export with the request. The driver checks the record against that request,
then the built `tfl` command replays it and rejects a truncated copy. Other tools have no corresponding Logibra work unit or evidence size.

The host ran Ubuntu 24.04.5 on an Intel Core i5-8350U with OCaml 4.14.5,
Dune 3.25.0, Python 3.12.3 and Racket 8.10 CS. The Datalog collection
checksum was `d6557f7f2d6a918348195c6121e2ef52cccd341c`. Each fresh
median includes process startup, input, solving, output and process exit.
The Python clock stops before answer normalization and independent checks.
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

Across all snapshots, individual fresh samples ranged from 3.872–9.337
and 668.120–870.722 ms respectively. That gap includes Racket startup
and loading its libraries. Warm samples ranged from 0.279–1.427 and
0.650–1.556 ms. The warm medians favor different programs on different
revisions. The clearest gain here is the checked explanation.
