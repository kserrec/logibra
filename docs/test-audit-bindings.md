# Test audit of named subject queries

Term Logibra · 2026-12-20 · Steps 19.1–19.3

The [engineering standard](../CLAUDE.md#engineering-principles)
calls out “hidden incompleteness” and “interface drift”. Here a
missing charge can make a partial result look complete. A lost
singular flag changes the identity of a checked name. The
[earlier audit](test-audit-2026-12-20.md) covers the wider tiers.

## Five changes that escaped detection

In an isolated copy, 30 of 35 deliberate faults failed their target
suite on the first attempt. The remaining five exposed two gaps.

- The [binding tests](../test/test_bindings.ml) forced interruptions,
  but dropping any one of the charges for a candidate, template or
  ground spelling still stopped on the same row. A check now accounts
  for the cost of padding, isolates a lower bound for grounding after
  deducting checked reports and requires a refusal when the budget
  covers the base and template but cannot also cover the catalog.
- The [engine tests](../test/test_cli.ml) accepted a key with its star
  erased and a byte refusal serialized as work exhaustion. The tests
  now inspect a starred key, a prime and the distinct interruption
  reasons including a ground claim too large to ask.

All 35 faults failed their respective tests after strengthening.
No tests were removed. Other mutations covered the parser, names,
spans, bounds, reuse of the remaining budget, row order, loss of
unchecked names, escaping, conflict reporting and exit statuses.
Each experiment restored the source, compared file hashes and reran
the passing control.

Independent review identified a further gap. Giving a partial result
priority over a known conflict passed all command tests. The existing
cases exercised conflicts and interruptions separately. The new case
checks both together after a reload. It requires status 5 in both the
file command and REPL while preserving two unchecked names. The source
padding check now also requires the documented 16 units per byte.

## Repetition and limits

The parser, bindings, engine and command suites passed together three
times in 2.6, 2.7 and 2.6 seconds. After strengthening they passed
in 3.3, 3.1 and 3.7 seconds with 6, 26, 123 and 36 checks respectively.
The [ground comparison](../LOG.md#step-192) is independent of the
command adapters. These mutations do not test the completeness proof
of the underlying decision procedure.

The wider run exposed a separate intermittent CPU threshold failure in
legacy proof search. See [the investigation](../LOG.md#step-193).

The reversed priority and a reduction to 15 units per byte each failed
the new checks. Both restored controls passed. The final four suites
passed three more times in 4.9, 3.6 and 3.5 seconds.
