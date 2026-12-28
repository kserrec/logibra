# Term Logibra · Checking a complete recursive answer

## Step 46.1 decision

**Test one ordinary solution before building any integration.** Suppose a
program analysis tool sends another project the complete list of procedures
reachable from an entry point. The recipient has a frozen list of possible
calls and wants to detect an invented procedure, an omission or a report
for yesterday's graph. A path to one procedure answers only part of that
request. Direct traversal of the recipient's graph may already do everything
required. This is a candidate for a small falsification test, with no
demonstrated advantage for Logibra.

## Why this case

- **Operational requirements elsewhere.** [SV-COMP 2026](https://sv-comp.sosy-lab.org/2026/rules.php)
  specifies witness validation for applicable program verification results.
  The [SAT Competition 2025 Main track](https://satcompetition.github.io/2025/tracks.html)
  required certificates for both satisfiable and unsatisfiable instances.
  These are concrete examples of results crossing a checking boundary.
  Their input languages and proof obligations go well beyond our example.
  Neither competition is a prospective user established by this research.
- **A proposed application.** Osprey's [Certified Datalog Fact Layer](https://www.ospreylang.dev/spec/0059-certifieddatalogfacts/)
  describes evidence for derived facts and closure for absences, with a
  planned program analysis that constructs a call graph. The page explicitly
  says this design is unbuilt. We take just positive reachability on an
  already supplied graph. This omits extraction, call resolution, negation,
  shortest derivations, incremental execution and formal verification of the
  checker. Our example is synthetic. It establishes no external demand.
- **Existing explanations.** [Soufflé provenance](https://souffle-lang.github.io/provenance)
  provides proof trees and interactive investigation of missing tuples.
  That is useful for debugging a named result. A tree for one answer
  leaves open whether another reachable procedure was silently omitted.
- **Existing independent checking.** Tantow and colleagues [verify Datalog
  proof checking in Lean](https://drops.dagstuhl.de/storage/00lipics/lipics-vol352-itp2025/html/LIPIcs.ITP.2025.36/LIPIcs.ITP.2025.36.html).
  They explicitly discuss how their evaluation JSON takes leaves as input
  facts and why production use would benefit from explicit assumptions.
  The [checker definitions](https://github.com/knowsys/CertifyingDatalog/blob/b82a6c0d7f7a62a65f74cc46bd43141acb8af8df/Main.lean#L22-L40)
  use different database assumptions for validity and model checking.
  In the [command line program](https://github.com/knowsys/CertifyingDatalog/blob/b82a6c0d7f7a62a65f74cc46bd43141acb8af8df/Main.lean#L131-L173)
  `-c` selects model checking in place of proof validation. A recipient
  would still need to match assumed leaves, required facts, rules and
  the reported answers to the independently retained problem, and ensure
  both checks cover that problem. This is an integration obligation.
  We found no defect in the verified results.

These are document and source comparisons. We did not execute those
external tools. The narrow gap is between an explanation supplied by the
producer and a checked, complete answer to the recipient's request.
There is no evidence yet that mature tools struggle to close it.

## What the recipient should accept

Keep the operation and version, vertex set, directed edges, entry, rule
and question independently. Require the report to identify that request.
A self-consistent identifier supplied only by the producer cannot
authenticate the source. Require the reported set to equal exactly the
vertices reached by zero or more calls from the entry. The recipient
trusts the supplied graph and the interpretation of the rule. A missing
edge in the original extraction is outside this check.

Take vertices A, B, C, X and Y. Start at A. The edges are A→B, A→C,
B→C, C→B, X→Y and Y→X. The only rule propagates reachability along a
call. The answer is {A, B, C}. Consider three reports.

1. {A, B} has genuine paths to every listed vertex. Following B→C
   exposes an omission.
2. {A, B, C, X, Y} contains the entry and is closed under all edges.
   X and Y can point to one another forever. Neither has a path from A.
3. Delete A→C and produce a fresh report. A→B→C still suffices.
   The same set is correct for both graphs. If the report declares
   the edited graph, it fails the original request check. A set alone
   cannot tell which graph the producer used.

A recipient can traverse from A and compare sets. Alternatively, require
the entry at depth zero and one actual incoming edge from a listed vertex
of strictly smaller nonnegative depth for every other listed vertex.
Reject out-of-domain entries. Following parents must terminate at A,
so each listed vertex has a path. Also check every edge from a listed
vertex ends at a listed vertex. Induction on path length then gives
every reachable vertex. Both parts together prove equality for this
finite positive rule. For a single absence, a closed set containing A
and excluding the queried vertex already suffices.

Both ordinary methods need the same request comparison, input validation
and handling of incomplete checks. A recipient implementing either
method separately still trusts its own parser, mapping and checker.

## What Logibra checks today

The [replay API](../../docs/evidence.md#replay) can compare the operation
and inputs with the recipient's own request before checking the evidence.
For [direct support](../../docs/support.md#direct-checks) the
[dispatcher](../../lib/tfl/evidence_check.ml#L117) calls
[Support.verify](../../lib/tfl/support.ml#L172), which runs `ask` again
and compares the report. A shared reasoning error can survive this check.
A separate process and a separate copy of the request do not supply a
second implementation of the inference rules.

Reproduce the [predeclared controls](../../PLAN.md#phase-46--checking-a-complete-answer-from-another-rule-engine)
from the repository root in the existing development environment.

```sh
opam exec -- dune build bench/northstar/support_driver.exe bench/northstar/review_replay.exe
python3 -ESB bench/certificates/request_probe.py
```

The [probe](request_probe.py) passes the serialized record from the private
[support driver](../northstar/support_driver.ml) to the existing
[replay driver](../northstar/review_replay.ml). Each subprocess has ten
seconds. Replay has 8,000,000 work units except for the final one-unit
control. All three runs produced the following statuses.

| Record and intended question | Embedded request only | Recipient's request supplied |
|---|---|---|
| C on original graph | accepted | accepted |
| C on edited graph, original intended | accepted | different_request |
| X on original graph | accepted | accepted |
| X on edited graph, original intended | accepted | different_request |
| C record, X intended | accepted | different_request |
| C on original graph, one unit | resource_limit | resource_limit |

The probe also checks that both graphs yield `supported-only` for C and
`neither` for X. Neither sign has support for X. This is no explicit
negative assertion about X. A resource limit leaves verification
unfinished. These two ground questions exercise request comparison and
replay only. They do not test a complete list, attest to the producer's
identity, measure speed or certify any actual program's behavior.

## Next decision

[Step 46.2](../../PLAN.md#phase-46--checking-a-complete-answer-from-another-rule-engine)
should first register a small test against an independent finite reference.
Three labeled vertices with loops allow 512 graphs, three roots and eight
candidate sets per graph and root, or 12,288 comparisons per method.
Keep the five-vertex example and separate wrong-request and interrupted
checks. Count construction and verification work for comparable outputs.
These are proposed cases, with no measurements yet. If direct traversal
or the parent and closure check meets the obligation, recommend that
method and close the investigation in Step 46.3. A stronger requirement
would need its own evidence before motivating a Logibra adapter.
