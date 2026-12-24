# Term Logibra explanation and trust experiment

[Source](trust.py) · [Six records per implementation and timings](results/trust.json)
· [Policy cases](policy.md)

All cases use the corresponding shipping source, no membership and no
approval. In the bypass at $49 with a promo, the first row fails the
minimum and membership. The second matches promo alone. In the exception
at $50 with a promo, both rows match, producing a dispute. Under the
correct restriction at $50 without promo, the first lacks membership,
the second lacks promo. No row grants or denies. Each explanation uses
row positions in the original JSON, such as `/nodes/1/content/rules/1`.
The host constructs the list of failed tests even for Logibra. A missing
proof alone would not tell a reviewer which condition to change.

## Observations after the edit

Nine warm samples per operation, medians in ms. Times omit graph loading
and input translation. Each row lists bypass, dispute and absence in order.
Bytes count only the indicated artifact. The others need a separately
retained source to establish context. Native Logibra includes its translated
request. None of these files authenticates the business policy.

| Operation | Bytes | Generate | Check after serialization |
|---|---|---|---|
| Python receipt | 94 / 99 / 91 | 0.005 / 0.003 / 0.003 | 0.034 / 0.017 / 0.016 |
| ZEN native trace | 764 / 1049 / 485 | 0.579 / 0.871 / 0.476 | 0.060 / 0.041 / 0.048 for the projected answer |
| Logibra support evidence | 4174 / 4458 / 3832 | 0.056 / 0.054 / 0.051 query | 0.149 / 0.165 / 0.134 |
| Z3 model, core and proof text | 6570 / 6644 / 5312 | 9.419 / 9.833 / 8.750 | model fields inspected, proof unchecked |

Logibra additionally spent 0.143–0.173 ms checking before export and
0.029–0.036 ms exporting. Query costs include constructing the derivation.
There is no separately measured proof-free native path. ZEN without trace
took 0.452–0.643 ms. Python and ZEN serialization times are separate in
the raw file. Z3 includes construction of constraints, satisfiability,
proof of impossibility of a different state at this input and formatting
the proof. This is much more work than extracting a model. Z3's logical
proof here concerns a concrete state, not a proof of policy equivalence.

## What must be trusted

- The independent cell evaluator reads the supplied canonical JDM and
  exact input separately. It recalculates every hit, state and failed
  guard. It checks the Python receipt after serialization and the ZEN
  trace's reported input, matching IDs and output. It does not validate
  runtime timings or all interpreter internals. It trusts the restricted
  cell semantics and JSON parser. It shares the host and fixture schema,
  but uses neither ZEN, the translator nor Logibra for that calculation.
  For equal behavior on different sources it cannot establish identity.
- ZEN provides a useful native trace, including rule IDs, positions and
  references. Z3 provides model values and actual proof text. The test
  checks model assignments, state and inclusion of the tracked contrary
  assertion. It does not parse a Z3 proof with a second checker. A core
  here identifies assumptions, not a complete source-level explanation.
- Logibra replays the full serialized selection under an external typed
  request. The support verifier reconstructs closure with the same library.
  It trusts that implementation, the codec and the translator. A second
  implementation checks row IDs and the aggregate decision during the
  trial. An additional offline check verifies the sign of each row.
  Raw amount, source row text and exact original graph are outside this
  request. Two inputs that yield the same predicate facts can share
  a translated proof. Keep the original document, point and adapter
  version for a business audit. See [substitution tests](audit.md).
- The [SQLite planner](https://www.sqlite.org/eqp.html) and a recursive
  derivation answer different questions. [Soufflé](https://souffle-lang.github.io/provenance)
  also has proof-tree facilities. No exclusive provenance claim follows.

For this subset a receipt with an independent cell evaluator supplies the
necessary source check cheaply. The richer reusable record is interesting
when the derivation graph actually matters. A user study would have to
establish that benefit.

## Additional check after review

The timed point checks combined positive and negative row IDs. Swapping
the two effects in a conflict could preserve both the ID list and state.
The [offline projection](receipts.py) now compares each positive and
negative proof step with the corresponding source row, reconstructs
failed conditions, checks ZEN trace inputs, outputs, references and
positions, and checks Z3 assignments. The [negative controls](test_recordings.py)
include the swap even when the aggregate state stays identical. All six
saved explanations passed. No measurements include this extra work.
This independent check covers source-cell interpretation and projection.
The OCaml implementation remains trusted for proof replay. Z3 proof
text is retained without an independent proof checker.
