# Term Logibra · Offline reconstruction of the Northstar study

## Reproduce offline

From the repository root with a configured opam switch, run

```sh
python3 -ESB bench/northstar/reproduce.py
```

The [entry point](reproduce.py) compares the archive before and after
a fresh `@bench/northstar/verify` build. It uses Dune's copy sandbox,
forces the checks, disables the shared build cache and removes its
temporary build directory on exit. A nonzero exit means the study
was not verified. Keep the recordings in place and investigate the
first discrepancy. Generating replacement pins would change the study.

For a local copy of the regenerated files, use

```sh
opam exec -- dune build bench/northstar/study.actual.json bench/northstar/study.actual.md --sandbox=copy --cache=disabled
cmp bench/northstar/study.json _build/default/bench/northstar/study.actual.json
cmp bench/northstar/study.md _build/default/bench/northstar/study.actual.md
```

These two build targets work without the saved study outputs. The
first command above, `reproduce.py`, also checks the recording trees
and the complete set of component tests. No Git history, optional
solver, package download or network service is needed for grading.
The build here used Linux x86-64, CPython 3.12.3 with the standard
library, OCaml 4.14.5, Dune 3.25.0, Yojson 3.0.0 and Digestif 1.4.2.
Have the normal project build dependencies installed before going offline.

## Scope registered before reconstruction

Step 45.19 starts from `4bfcac6cde3a9a343995ab271319ee35a2187986`.
This is a retrospective consistency check on the [registered study](protocol.md)
and its amendments. There are no new method runs, selections or thresholds.

1. Pin the matrix, protocols, source policies, fixtures, saved draws and
   recording trees, including environments, stopped executions and
   component summaries. Compare both relative names and contents.
   Treat the checked-out pins and verification code as trusted. A digest
   detects a changed archive relative to those pins. It cannot establish
   who collected it or that the original host reported truthful times.
2. Rebuild all 19 component summaries from the existing offline checks
   in a fresh Dune directory. Require byte agreement with the retained
   summaries and their pins. Check the [task matrix](tasks.csv) against
   those results, including split, implementation, unit, expected
   population and version. Depend on the component graders for the
   individual request, transcript and proof checks. Compare the
   reserved cases and timed subsample across stages.
3. Report assignments by the registered unit. Preserve separate counts
   for completed executions, checked conclusions and useful partial
   results. A timed repetition is no new order. One requirement stays
   one requirement regardless of its regression grid. Keep diagnostic
   controls and minimal methods separate from the matched comparison.
   Reapply the existing timing decision and expose all stops.
4. Generate JSON and Markdown without consulting the saved study
   answers. Require identical bytes on regeneration. Test missing,
   duplicate, substituted and stale observations, changed method labels,
   incomplete measurements and inconsistent summaries. A damaged
   archive fails verification. A faithfully recorded failure remains
   data.

Only the installed build toolchain and Python standard library are
needed. Replaying retained observations does not repeat a third-party
execution or reproduce elapsed times. Clean-checkout runs with optional
tools, independent review and any recommendation belong to Step 45.20.

## What the checks establish

The [manifest](study-pins.json) records SHA-256 for 23 named inputs
and the 19 component results. Its 18 directory entries cover 1,136
files including those results and 25 environment records. Each tree
digest covers a JSON list of relative name and file digest pairs in
path-component order. The trees contain the fixtures, policies, pilot
and 15 run directories. Extra ordinary files there also change the
digest. Keep new collections elsewhere.

The [Dune rules](dune) reconstruct individual grades from retained
requests, observations and reference data. Some graders consult earlier
saved grades, for example to check timing eligibility. Those grades
are themselves rebuilt and compared. The [study reader](study.py)
consumes the generated `.actual` files. It binds each to its pinned
role, then [checks the joins](study_cases.py) against the matrix,
generated assignments and other stages. For example, exchanging two
columns of successful reviews can preserve every success count. Even
recomputing the totals cannot make the exchanged bytes match the pin.

Use the [JSON](study.json) `tasks` map for the registered units and
`components` for the paths to the detailed results. Counts from
different rows cannot be added as independent evidence. The timing
sets reuse review orders, the evidence controls share records, and
the methods share parts of the reasoning and checking code.
The [Markdown report](study.md) is a reading of this fixed archive.
The [tests](test_study.py) check that it renders identically after
serializing and reading the JSON.

## Original collection records

The [seed rules](protocol.md), [assignment ledger](challenge-ledger.md)
and [implementation freeze](reserved_run/freeze.txt) identify the
draws. The JSON `revisions` map pins the compiler, development draw,
implementations, timer, maintenance brief, runner and input archive.
The optional [Python packages](../compare/requirements.txt) apply to
collection. Consult the individual reports for the original commands,
method changes, controls, costs and limits.

| Stage | Procedure and records |
|---|---|
| Source and selection | [Dispatch](dispatch.md), [ZEN](zen.md), [history](history.md), [challenges](challenge.md), [activation](challenge-controls.md) |
| Development | [Python and sampling](python.md), [Logibra](logibra.md), [Z3](symbolic.md) |
| Recursive cases | [Graphs](graphs.md), [SQLite and SWI-Prolog](alternatives.md), [environment](alternatives_run/environment.json) |
| Explanation and checking | [Reasons](reasons.md), [edits](edits.md), [external checks](external.md), [hybrids](hybrid.md) |
| Both reserved sets | [Procedures](reserved.md), [review environment](reserved_run/review/heldout/environment.json), [search environment](reserved_run/discovery/confirmation/environment.json) |
| Timing and scale | [Procedures](timing.md), [environment](timing_run/environment.json) |
| Maintenance | [Procedures](maintenance.md), [environment](maintenance_run/review/reserved/environment.json) |
