# Independent Term Logibra comparison exercise

Use only Python 3.12 standard library. Deliver a single importable file.
No I/O at import or during calls. Implement `compare(before, after)`.
Both arguments are lists of valid rows in this reduced decision table
format. Each row is a dict with unique string `id`, `effect` equal to
`allow` or `deny`, and optional fields `min` (inclusive integer cents),
`max` (exclusive integer cents), `member`, `promo`, `approved` (bool).
Omitted fields impose no restriction. Amounts range from 0 to 10000
inclusive and all three flags are independently true or false. Bounds
may range from 0 to 10001. Conjoin present tests. Collect every matching
row in source order. The state is `allow`, `deny`, `both` or `neither`
according to the presence of each sign. Only allow alone is accepted.

Return a dict mapping each of `new`, `lost` and `changed` to either None or
one exact witness dict. New and lost refer to acceptance and changed
covers ANY different state, including changes between nonaccepted states.
Witness keys are `amount`, `member`, `promo`, `approved`, `before`, `after`.
The last two are lists of all matching row ids. No ordering preference
among witnesses. Handle empty tables, overlaps and contradictory guards.
A no-change claim must cover the whole domain. Aim for simple, efficient
code with no Logibra dependency. Tests and additional requirements are
withheld until both attempts are frozen. This is a programming exercise,
not an estimate of human work.
