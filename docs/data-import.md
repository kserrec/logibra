# Term Logibra data import

## Mapping contract

Data import is an explicit host operation over an immutable, compiled
base. The host supplies a source label, format, contents and ordered
mapping. No path is opened. [Project data](projects.md) still contributes
only to project identity. A matching field name by itself creates no
fact or declaration. The caller must trust the mapping and decide which
records to supply.

The key field identifies the subject. Its value must equal the canonical
TFL spelling of an explicit `@object` in the base. The same rule applies
to a link destination. Compare decoded strings byte for byte without
trimming, case folding or Unicode normalization. A name mentioned only
in a fact is ineligible. Distinct names need not denote distinct people.
No field is parsed as TFL. Resolve symbols first and print facts from
their internal names.

| Mapped column | Declared target | Present value | Fact |
| --- | --- | --- | --- |
| Flag | `@term Reader` | true | `±Ada*+Reader` |
| Flag | same | false | `±Ada*−Reader` |
| Positive link | `@relation Knows 2` | `Ben*` | `±Ada*+(Knows±Ben*)` |
| Negative link | same | `Ben*` | `±Ada*−(Knows±Ben*)` |

Use a plain binary relation base with no role suffix. Facts appear in
record order, then mapping order, regardless of column or member order.
Two columns may independently assert opposite signs or repeat a claim.
Keep every occurrence. A missing value emits nothing for either sign.
No default value, invented identifier, identity assumption, inferred
declaration, arbitrary expression or higher-arity tuple is supported.

Reject an empty mapping, repeated field name (including the key), unknown
field, undeclared target, wrong symbol kind, bad arity, missing subject,
duplicate subject within a batch or ill-typed value. Validate the mapping
even for zero records. A failure anywhere, including final compilation,
withholds the entire candidate. Replacing a batch starts from the base,
so successive loads never accumulate stale rows. A base edit must also
revalidate its attached batch before publication.

### CSV

Use UTF-8, comma separators, a required header and LF or CRLF record
ends. An optional final record end adds no row. Double quotes enclose
fields, doubled quotes encode a quote and quoted fields can contain
commas and line breaks. Reject bare quotes, trailing junk after a quote,
bare CR outside quotes and ragged rows. For a long row the diagnostic
points to the first extra cell. For a short row it names the first
missing field on the line where the record ended. The header must list each mapped
field and the key exactly once. An empty cell is missing. Flags take
only the exact strings `true` and `false`.

### JSON

Use a UTF-8 array of objects with unique decoded member names. Require
a string key value. Absent or null mapped values are missing. Flags take
JSON booleans, links take strings. Empty strings are present and must
pass the target type check. Reject comments, unquoted keys, extra fields
and nested values. Empty input is invalid in both formats. A header
alone or an empty array is a valid empty batch.

### Provenance and limits

Each generated premise carries its one-based occurrence ID, source label,
one-based record number excluding the header, key value and both field
names. CSV also supplies the one-based column and starting physical line
of each cell, counting quoted newlines. For JSON use the array index
(record minus one) and decoded property name. Follow a support step's
premise ID to the origin in that same session. A rule step points to its
parents. The base's own occurrences retain their ordinary source spans.

Allow up to 1 MiB of input, 1,024 records and 128 total fields including
the key. Field names are nonempty UTF-8 of at most 256 bytes. Labels
are nonempty UTF-8 of at most 4,096 bytes. Reject NUL in either. Standard
[program limits](operational-safety.md) include the generated source and
all base declarations. Report the failing record and field when known.
Diagnostics must omit raw row contents. Save proofs and share query
results only when authorized to disclose the corresponding program.

## Acceptance example

Compile this base once.

```text
@object Ada*
@object Ben*
@term Reader
@term Member
@relation Knows 2
```

Map `person` as the key, `reads` as the Reader flag and `friend` as a
positive Knows link. Load each of these equivalent batches separately.

```csv
person,reads,friend
Ada*,true,Ben*
Ben*,false,
```

```json
[{"person":"Ada*","reads":true,"friend":"Ben*"},
 {"person":"Ben*","reads":false,"friend":null}]
```

Under [named support](support.md), use the rule with body
`±?x+Reader` and head `±?x+Member`. Expect support only for Ada's
membership and Ada knowing Ben, opposition only for Ben being a reader
and neither side for Ben's membership. Ada's membership must trace
through the rule to the first record's `reads` field. Changing the last
record to a duplicate key must fail without changing any prior answer.
Measure query work, proof bytes and elapsed time separately. Check the
same sequence through an installed client and the JSON engine.

## OCaml CSV client

```ocaml
open Tfl
open Data_import

let mapping = {key="person"; columns=[
  "reads", Flag "Reader";
  "friend", Link ("Knows", Positive)
]}

let import_roster base csv_text =
  match csv ~label:"roster.csv" mapping base csv_text with
  | Error diagnostic -> Error diagnostic
  | Ok data -> Ok (session data, origins data)
```

Supply a `Tfl.Session.t` base. `records data` counts rows, including
those that make no assertions. `origins data` contains one entry for
each new premise. The key and value coordinates are in `subject` and
`value`. Keep the base to replace the batch later.

## OCaml JSON client

Pass the original array text to
`Tfl.Data_import.json ~label:"roster.json" mapping base json_text`.
It returns the same result and origin types. Both coordinate options
are empty for JSON. Map `origin.record - 1` to the array element and
use `origin.value.field` as its member key. Two container levels suffice
for an array of flat records. The decoder checks that bound before
calling Yojson, preserving duplicate keys for rejection.
