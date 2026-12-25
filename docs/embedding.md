# Term Logibra embedding version 1

Use a single private `logibra-engine` process or an immutable
[`Tfl.Embedding.V1`](../lib/tfl/embedding.mli) value. Both accept a
declared base, one replaceable [typed dataset](data-import.md) and
repeated [named support](support.md) questions. Compilation and edits
accept general TFL programs. At query time the named support profile
requires explicitly signed ground facts and accepts optional rules.
It keeps positive and negative derivations separate. An unsupported
program returns a diagnostic at this point. No fallback solver runs.

## Choose the process boundary

For a stateless query over a complete program, use the
[runtime protocol](runtime-api.md). For repeated support questions
use the session below. A typed OCaml caller can select additional
[language profiles](v1.md#capability-and-limitation-table). A successful
negotiation does not select a calculus for ordinary runtime commands.

A host should track the negotiated version, current snapshot and
independently held inputs together. After each reply validate framing,
schema, operation and `ok` before adopting a new snapshot. Dispatch
[errors](errors.md) separately from the four support states. Reuse
the exact goal and ordered rules for evidence and replay.

## Try the client

With the installed engine on PATH and Python 3.7 or newer, run the
[example](../examples/import_roster.py) from the checkout.

```sh
python3 examples/import_roster.py
```

The client compiles [the base](../examples/roster.tfl), loads
[CSV](../examples/roster.csv), asks four questions, saves and replays
a proof, then replaces the batch with [JSON](../examples/roster.json).
Both traces end at record 1, field `reads`. In CSV this is line 2,
column 2. In JSON it is the first array element's `reads` property.
The script uses only Python's standard library. It sends no network
requests and keeps proofs in memory.

## Compatibility

Start with one UTF-8 JSON object on one line. Flush after each request
and read the reply before sending another. Blank lines get no response.

```json
{"cmd":"embed","op":"negotiate","versions":["logibra-embed-1"]}
```

The engine accepts up to 32 offered strings. Success includes
`"version":"logibra-embed-1"` and `operations`, the available operation
names. No match returns `class: incompatible` with `supported`.
Negotiation changes no state. Clients pinned to this version can send
it directly. Every other operation requires the exact `version` field.
Reject incompatible versions and stop using this protocol on a different
schema. Clients should tolerate additional response fields. An
incompatible change requires a new version. Existing
[complete-program commands](runtime-api.md) keep their own contracts
and never use the active embedding session.

OCaml callers match `Tfl.Embedding.negotiate ["logibra-embed-1"]`
against `Ok V1` before using the V1 module. Its functions return
`result`. Keep any previous value for branching or recovery.
[The installed consumer](../test/installed/consumer.ml) uses only
`logibra.tfl` and follows the same proof trace.

## Operations

Every request has `cmd` set to `embed` and an `op`. Use
`timeout_ms` for [supervision](operational-safety.md#time-limits-and-cancellation).
Fields must be unique and known, including inside mappings and rules.
Text is UTF-8. Only integers are accepted for numbers. Every embedding
response includes `schema` equal to `logibra-embed-1`, `op` and `ok`.
An unrecognized operation is reported as `unknown`. Malformed outer JSON,
oversized lines and excessive outer nesting can be rejected before
dispatch by the [engine reader](runtime-api.md).

```json
{"cmd":"embed","op":"compile","version":"logibra-embed-1","program":"@object Ada*\n@object Ben*\n@term Reader\n@term Member\n@relation Knows 2"}
```

Compilation starts or replaces a session and clears any old dataset.
Copy the returned `snapshot` into every subsequent request for that
session. A successful change returns the new identifier. A stale one
is rejected. The process holds one current session, replaced only
after the entire candidate and reply succeed. Closing the process
discards it. Never share a process between mutually untrusted clients.

| Operation | Other fields | Result |
| --- | --- | --- |
| `compile` | `program` string | New base and summary |
| `import` | `format` of `csv` or `json`, `label`, `mapping`, `contents` | New batch and summary |
| `edit` | `edit` object | Updated base and revalidated batch |
| `inspect` | None | Current summary |
| `ask` | `goal` string, optional `rules` and `max_work` | Summary and support report |
| `evidence` | Same as `ask` | Snapshot and checked `proof` |
| `replay` | Same as `ask`, plus `proof` | Summary and rechecked support report |
| `close` | None | Session removed |

Send `contents` as the original text in a JSON string even for JSON
records. This preserves duplicate keys, whitespace and line endings.
The label identifies the data to the client. It never selects a file.
Example mapping for the roster follows.

```json
{"key":"person","columns":[{"field":"reads","term":"Reader"},{"field":"friend","relation":"Knows","sign":"positive"}]}
```

A column selects a `term` or a `relation` and a required `sign` of
`positive` or `negative`. See [the import contract](data-import.md)
for value types, ordering and missing fields. Edits use **base line**
numbers, including blank lines and comments. Valid shapes follow the
[session rules](sessions.md#atomic-changes).

```json
{"action":"add","text":"±Ben*+Member"}
{"action":"replace","line":6,"text":"±Ben*−Member"}
{"action":"retract","line":6}
```

A summary contains `snapshot`, `premises` (logical input count),
`records` (data record count) and `origins`. Each origin has a
`premise` ID, `label`, one-based `record`, `key`, and `subject` and
`value` cell objects. Cells contain `field`, `line` and `column`.
The last two are null for JSON. Resolve references only within one
snapshot. Base edits can move every imported premise ID.

## Answers and evidence

A rule object has a `body` array of strings and a `head` string.
Supply rules on each applicable request. The optional `max_work` is
an integer from 1 to 8,000,000. The default is the upper bound. The
report includes `goal`, `work`, `profile`, `question`, `state`,
`support`, `opposition` and the [support evidence](support.md).
An `ok` response can have any of the four states `supported-only`,
`opposed-only`, `both` and `neither`. Follow the IDs in a side's
`steps` to steps with matching `id`. A rule step has `parents`
with step references. A written step has a `premise` referencing an
input occurrence. Match it to an origin or the base. Reflexive steps
and identity links are explained separately in the report.

`evidence` divides one allowance between the query and verification.
The proof object contains the session `snapshot` and a canonical
[evidence record](evidence.md) string in `record`. Supply the same
goal and rules independently for replay. The checker validates the
record against the expanded program, rules and goal. Use the returned
origins from your own session. The proof does not authenticate an
external file or a caller's choice of mapping.

Snapshot IDs cover the version, exact base bytes and, when supplied,
format, label, key field, ordered column mappings and exact dataset
bytes. The SHA-256 input uses decimal byte length, a colon and each
component in sequence. For each column the components are field name,
`flag`, `positive` or `negative`, then target spelling. The digest
is lowercase hexadecimal with prefix `sha256:`. It detects mismatches
and supplies no signature. A different label can change the snapshot
without changing a logical proof.

The JSON request limit is 1 MiB including escaping. A proof is refused
if the compact UTF-8 replay request with those same fields, excluding
optional timeout, cannot fit. Additional whitespace or escaping can
still take it over the limit. The OCaml API can handle the full 16 MiB
record allowance. Proofs contain the whole expanded source and rules.
Reports reveal facts and record identifiers. Share these only with
readers authorized for the underlying data.

## Diagnostics

On failure `ok` is false, with `class` and `error`. Compilation and
edit errors include an `errors` array with source coordinates. Import
diagnostics include nullable `record`, `field`, `line` and `column`
and omit cell values. Query failures retain the runtime failure fields.
Besides syntax, lexical, name, fragment and resource failures, handle
`incompatible`, `no_session`, `stale_snapshot`, `different_request`,
`invalid_evidence`, `usage`, `timeout`, `cancelled` and `internal`.
A refusal gives no logical verdict or new snapshot. Keep the previous
identifier. If transport itself fails, start a fresh process and reload
from independently held inputs.
