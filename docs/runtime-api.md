# Term Logibra public runtime API

| Contract metadata | Value |
|---|---|
| Schema | `logibra-runtime-0.1` |
| Introduced | 2026-08-09 |
| Product and schema identity updated | 2026-12-19 |
| Source-span fields added | 2026-08-11 |
| Checked answer added | 2026-12-20 · `logibra-answer-0.1` |
| Signed class records added | 2026-12-20 · `logibra-signed-0.1` |
| Named query records added | 2026-12-20 · `logibra-bindings-0.1` |
| OCaml module | `Tfl.Runtime` |
| Process | `logibra-engine` (`bin/tfl_cli.exe` in the source tree) |
| Human command | `tfl`, specified separately in [command-line.md](command-line.md) |

This is the production boundary for executing a complete `core-0.1` TFL program. The
lower-level `Tfl.Program` module deliberately retains partial parses for tooling and
conformance work; callers executing untrusted program text use this runtime instead.

After installation and environment activation, the process command is exactly `logibra-engine`.
`opam exec --` and `dune exec` are source-development launch mechanisms, not parts of that
public command name. The current prerelease source installation uses opam; Phase 38 requires
precompiled end-user artifacts that do not require OCaml, opam, or Dune.

## Time limits

Use `Tfl.Operation.run ~timeout_ms ~cancelled` around a long OCaml call,
or include one top-level integer `timeout_ms` in an engine request.
A `timeout` or `cancelled` protocol error has no logical answer. The next
request can use the same process. See [execution conditions and examples](operational-safety.md#time-limits-and-cancellation).

## Upgrading the engine

As of 2026-12-19, launch `logibra-engine` and expect `logibra-runtime-0.1` in
the `schema` field of both successful runtime records and runtime errors. Update
the process name and the schema check together. This pre-1.0 change has no
compatibility alias. The [rename record](../LOG.md#2026-12-19) lists both names.

Request formats, the legacy `check`, `parse` and `render` replies, and protocol
errors are unchanged. The human command keeps `tfl-cli-0.1` and `tfl-repl-0.1`.

## Complete-program compilation

`Tfl.Runtime.compile` accepts one UTF-8, line-oriented program and returns an abstract
compiled value only when every nonblank, non-comment line parses and passes
declaration checks and core-fragment validation. It never returns a value containing only the valid subset of a
malformed source. In-memory byte, line-count and nesting guards run before
per-line error collection. A guard can therefore report excessive nesting
on a later line before decoding diagnostics for an earlier line. The file
loader validates UTF-8 before compilation. After parsing, more than 1,024
successfully parsed entries (propositions and declarations together)
gives a single `resource_limit`, even
when other lines have errors. Within all these bounds, independent
bad lines are returned together as `Tfl.Safe.failure` records
and retain their `line N` attribution, original physical source line, and half-open source
span. Parser-local `position`/`end_position` values remain zero-based Unicode code-point
offsets into the individual input for compatibility. The structured span is authoritative
across complete programs: its start and end positions contain one-based line and column
plus an explicitly named zero-based `codepoint_offset` into the complete input.

The compiled value is abstract. `Tfl.Runtime.statements` exposes immutable source records
containing the line number, original physical line, comment-stripped source, half-open
source span, canonical source spelling, inference canonical form, and deterministic English
reading. A file loader adds the exact path without changing the span. A caller cannot
construct a partially validated runtime program by filling a public record itself.

### In-memory sessions

Embedding clients and `tfl repl` share [`Tfl.Session`](sessions.md).
Pass `Session.runtime session` to any compiled-program operation.
Each successful edit supplies a new immutable version. The original
`logibra-engine` commands take a complete program per operation.
Use [versioned embedding](embedding.md) for repeated JSON questions
over one session with mapped CSV or JSON facts. Interactive clients
can also use the [REPL stream](command-line.md#repl).

### Declarations

`Tfl.Runtime.declarations program` returns the explicit
[declarations](declarations.md) in file order. Every object and
general term introduces one logical statement at that point, with
the original directive as its source. A relation constrains uses of
its base throughout the program and in `query` and `describe`. It
introduces no logical statement. The core expression and low-level
program parsers still accept only core syntax.

When declarations are present, the engine's `compile` reply, the
command's `check` reply and REPL `ready` and successful `reload`
events add `extension` with value `declarations-0.1` and a
`declarations` array. Each item contains the following fields.

| Field | Value |
|---|---|
| `kind`, `key` | `object`, `term` or `relation`, and a record with `name` and `singular` |
| `text`, `span`, `name_span` | Trimmed declaration without comment, its range and the full name token range |
| `arity`, `arity_span` | Participant count and its written range for a relation, otherwise both null |
| `statement_id` | One-based position in `statements` for an object or term, null for a relation |

Absent declarations leave the existing records byte-compatible. No
failed compilation publishes a partial table.

### Named query parsing

`Tfl.Runtime.Signed.parse_find program "±?who+(+Reader−Staff)"`
validates a [query template](query-variables.md) against the entire
compiled program. It returns a `Tfl.Named_query.t` with the original
`source`, trimmed `span`, exact `variable` (including the question
mark), `variable_span` and parsed signed `predicate`. The operation
checks admissibility without enumerating objects or deciding membership.
It can succeed with an empty catalog. An unknown predicate atom gets
a `name_resolution` diagnostic at its first unknown token. A signed
profile refusal in the file identifies its original premise.

### Named subject enumeration

`Tfl.Runtime.Signed.find ?max_work program "±?who+Reader"` runs the
[unary named query](query-variables.md). Its result has a parsed
`template`, a verified `base` consistency report, ordered `rows`,
`coverage`, the effective `limit` and total work `spent`. Each row
pairs a catalog `candidate` with `evidence`, the full report of
`Signed.ask` on the ground claim in `evidence.result.goal.text`.
Use `Signed.verify_answer` to replay that check. Bindings for fixed
aliases remain separate. A base conflict skips the two polarity checks.

`Complete` counts all named candidates, even if there are none or
some rows are open. `Partial {reason; unchecked}` identifies the first
unfinished candidate and every later one. The reason is `Work_limit`
or `Ground_size` when the compact claim exceeds 65,536 bytes.
Failures in validation, output reservation or base checking produce an
error without a report. The allowance is shared across the request
and capped at 8,000,000 units. The enclosing cost includes grounding
and catalog metadata. Ground and base report costs retain their
standalone meanings.

### Named objects

`Tfl.Runtime.named_objects program` returns the compiled list of
`Tfl.Object_catalog.entry` records. The first written occurrence sets
the order. Each entry has a structural `key` of type `string * bool`
(decoded name and singular flag), a `first` mention and a `later` list
of every subsequent mention in source order. A mention records the
one-based `statement_id` and a half-open `span` for the full token,
including quotes and any outside star. An object declaration contributes
one mention. Statement IDs count logical premises. Blank lines, comments
and relation declarations influence line numbers only. A loaded file
uses the same positions. Get its path from `Tfl.Source_file.path`.

```ocaml
let () =
  let source = "±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff" in
  let k = Tfl.Runtime.compile source |> Result.get_ok in
  let objects = Tfl.Runtime.named_objects k in
  List.iter (fun (item : Tfl.Object_catalog.entry) ->
      let name, singular = item.key in
      let token = Tfl.Notation.print_term (Tfl.Ast.Atom { name; singular }) in
      let at = item.first.span.start_pos in
      Printf.printf "%s at %d:%d\n" token at.line at.column) objects
```

The candidates are Ada*, Ben* and Cal*, each starting at column 2 of
its line. The existential on line 4 adds none. A ground question about
an unmentioned name cannot add a candidate. A checked question about
`±Ben*+Reader` gives `no`. Replacing Ben with an unknown individual
gives `name_resolution`.

**Eligibility.** Use the original parsed program, before normalization
or proof search. Include fixed atoms as subjects, predicates or relation
objects, under complements and in signed groups, even in a vacuous
inclusion. Include these same roles inside an embedded proposition.
Exclude relation head expressions and bare statement symbols such as
`[p*]`. No general predicate, anonymous witness, generated proterm or
future local binder supplies a name. Recording an occurrence makes no
claim that a particular reasoning profile accepts that program.

**Identity.** The [lexer](core-language.md#31-names) treats `Ada*` and
`"Ada"*` alike. `ada*` is distinct. In `"Ada*"` the star is inside the
name and the term is general. A written name ending in an ASCII prime
is fixed, even without a star. Bare `n′` and `n'` agree, as do bare
`n″`, `n"` and `n''`. Quoted text is literal, so `"n′"` has no final
ASCII prime. The singular flag still distinguishes `n'*` from `n'`.
An explicit identity like `±s*+t*` keeps two keys. Both can denote
one individual. Listing all keys does not enumerate the model domain.

The [collector](../lib/tfl/object_catalog.ml) pairs atoms in written
order with the original tokens during compilation. It skips excluded
roles while advancing the same token cursor. It uses a balanced map
for membership and a separate first-mention order. A program with n
tokens and k names takes one additional traversal with logarithmic
map operations per fixed occurrence. Storage is linear in the number
of mentions and distinct keys, under the whole-program input caps.
The object catalog itself is available through the OCaml API.

Every operation is total: it returns `Ok` or a classified `Tfl.Safe.failure`, and no parser,
validation, inference, or rendering exception crosses the boundary. Existing byte, line,
nesting, proposition-count, proof-search, and equivalence-work limits still apply.
Non-atomic saturation has an 8,000,000-term-node work budget; one argument shares it across
direct, indirect, and contradictory-side proof attempts. Atomic search
shares 8,000,000 work units across both directions, including implication
propagation, case splits and singleton assignments. A ground operation that exhausts its allowance returns `resource_limit`
without a verdict. A named query can preserve completed rows when
a later check stops. Neither case mutates the compiled program.

## Operations and records

The API includes the following operations.

| Operation | OCaml function | Result |
|---|---|---|
| Compile | `compile source` | abstract program plus stable statement views |
| Ground proposition query | `query program source` | `yes`, `no`, or `unknown`; method, completeness, and support |
| Checked ground question | `ask program source` | `yes`, `no`, `open` or `conflict`, with evidence for every completed check |
| Named subject query | `Signed.find program source` | base report, checked rows, catalog coverage and work |
| Term description | `describe program source` | bounded list filtered by unary implication, with a derivation for each answer |
| Consistency | `check_consistency program` | `consistent`, `inconsistent`, or `undetermined`; method, completeness, and evidence |
| Equivalence | `equivalent ~left ~right` | Boolean result, method, completeness, and truth-table or available rewrite evidence |

Legacy ground queries stop at the first proof. The record cannot distinguish
two-sided support from a single positive proof. An inconsistent program
can support unrelated propositions. The [operation table](ordinary-tfl.md#procedures-and-guarantees)
distinguishes this legacy behavior from the checked operation.
Description requires level zero on both inputs. See [the restriction](core-language.md#102-term-description-query).
Legacy equivalence automatically chooses [one-world semantics](ordinary-tfl.md#statement-semantics-must-be-explicit)
on eligible inputs. That result cannot justify an arbitrary class rewrite.

A proposition view always contains three distinct fields:

- `tfl`: canonical source spelling, preserving the parsed proposition;
- `canonical`: the current inference identity;
- `english`: deterministic display text, which never determines a result.

Proof lines contain a one-based number, canonical TFL (or `⊥`), English reading, rule name,
and one-based parent numbers. Other evidence variants retain P/Z closure certificates,
numerical-condition records, equivalence rewrite paths, or truth-table rows. The [versioned evidence format](evidence.md)
checks and saves these runtime records alongside the explicit profiles.

A proof requiring joint assignments adds the `Singleton_refutation`
evidence variant, encoded as `{"kind":"singleton-refutation","tree":…}`.
OCaml callers that exhaustively match evidence should handle this variant.
Number the points after forced merges starting at one, in the
[closure order](port-spec.md#11-the-categorical-decision-pz-via-closure).
A node `{"split":i,"cases":[{"owner":j,"reason":…},…]}` means point i
cannot avoid every other name. Each case joins i into one other named
point j and keeps j's number. Cases cover all other owners. A leaf
`{"closed":j}` means the accumulated requirements at j are jointly
impossible under the universal implications. For an argument the points
include the denial of the supported claim. Local certificates retain
their existing encoding.

### Checked ground questions

`Tfl.Runtime.ask ?max_work program source` implements
[logibra-answer-0.1](database-answers.md) on the `atomic-0.1` profile.
Compilation records the vocabulary once. An incompatible program can
still compile for other operations. Asking about it locates the first
incompatible statement. A new atom in a question yields `name_resolution`
on the question. Only a level-zero unary program, question and exact
denial are admitted. The method is always P/Z.

The record carries the ordered vocabulary, question, denial, answer and
work consumed. Use `Tfl.Answer_policy.verdict result.answer` to obtain
the verdict and `Tfl.Runtime.answer_verdict_name` for its spelling.
`Inconsistent proof` reports a premise conflict with both sides skipped.
`Compared { base; positive; negative }` contains a model of the program
and two complete checks. Each check is a refutation (`Closed`) or a
countermodel (`Model`). See [reading the evidence](database-answers.md#reading-the-evidence)
for the interpretation of the two kinds of integer IDs. Both checks
and consistency share up to 8,000,000 units, including model checks.
Callers can only lower this limit. A nonpositive budget or exhausted
work returns `resource_limit` with no partial answer. A new request
gets its own budget even on the same compiled value.

The record also includes the ordered premise occurrences and goal.
Use `Tfl.Runtime.verify_answer program source result` for [independent
replay](database-answers.md#replaying-an-atomic-answer). It checks the
typed OCaml evidence. The [embedding replay command](embedding.md#answers-and-evidence)
accepts named support records only. Atomic answer replay here uses OCaml.

## Signed class operations

`Tfl.Runtime.Signed` explicitly selects
[`signed-terms-0.1`](signed-terms.md). Use the same compiled program
as for the atomic operations. Every request checks the complete program
under the selected profile and builds a fixed vocabulary for the request.
The same compiled value can still be used with the earlier operations.

| Function in `Tfl.Runtime.Signed` | Report result | Independent check |
|---|---|---|
| `ask program question` | Goal occurrence, proposition, denial and checked `answer`. Apply `Tfl.Answer_policy.verdict` to that field. | `verify_answer program question report` |
| `consistency program` | `Model` for consistency or `Closed` for a premise conflict. | `verify_consistency program report` |
| `equivalent ~left ~right ()` | `forward` and `reverse` checks. `is_equivalent report.result` requires closure in both directions. | `verify_equivalence ~left ~right report` |

Each report includes `profile`, ordered `inputs`, `vocabulary`, `result`
and `work`. The inputs are the premises with occurrence IDs, text and
spans. For equivalence they are the two original texts, each with its
own span. The question occurrence has ID zero and its own input span.
The dictionary orders keys by name then star flag. Model rows use
one-based dictionary positions. See [the proof format](signed-terms.md#questions-equivalence-and-evidence)
for point numbers and local case splits.

Every producer checks the evidence on the original formulas within
the same allowance before returning it. Independent replay checks
source bindings, profile, vocabulary, the range of reported work and
the [semantic evidence](signed-terms.md#independent-replay) without
search. Another valid presentation is allowed. Work is a bounded
measurement, without an authenticated execution history. A rejected
report yields `Ok false`. Each operation takes optional `max_work` up
to 8,000,000. A limit, unsupported input or missing name returns a
classified failure without a logical answer. Replay gets a fresh
allowance. It does not require the original solver session.

### Direct signed derivations

`Tfl.Runtime.Signed.verify_derivation ?max_work program source report steps`
checks a caller-supplied direct derivation of a signed **yes** answer.
It first verifies the semantic evidence for that program and question.
It then checks the rule, parents and conclusion of each step and the final
conclusion against the original question. There is no second search.
See [the four rules and their conditions](signed-terms.md#direct-rule-replay).

```ocaml
let () =
  let open Tfl.Signed_derivation in
  let module S = Tfl.Runtime.Signed in
  let k = Tfl.Runtime.compile "±Ada*+(+Reader−Staff)" |> Result.get_ok in
  let goal = "±Ada*−Staff" in
  let report = S.ask k goal |> Result.get_ok in
  let steps =
    [ Simp (Premise 1, (Tfl.Infer.On_predicate, []), 0), "±Ada*+(−Staff)";
      IN (Line 1), goal ]
  in
  assert (S.verify_derivation k goal report steps = Ok true)
```

`Ok false` rejects the supplied proof or report. It says nothing about
whether another proof exists. An unsupported claim or malformed expression
produces a classified failure with a one-based derivation line location.
For a non-positive report or a failed answer replay, the checker stops
before parsing claims. The proof has at most 1,024 steps, 65,536 bytes
per conclusion and 1,048,576 bytes across conclusions. The answer replay,
line parsing and rule checks share a single allowance, capped at 8,000,000.
This OCaml operation takes an explicit proof. The signed commands continue
to issue the semantic evidence described below.

## Completeness

Every inherited logical result carries `{ complete; reason }`. This describes
the ability of the procedure to decide the question. In `ask` each reported
check is complete by construction. An interrupted request has no answer.

| Method | Complete? | Incomplete reason when applicable |
|---|---:|---|
| Level-zero atomic P/Z | yes | — |
| Numerical sufficient-condition query | no | `numerical-rule-set` |
| Non-atomic ground search | no | `bounded-search` |
| Term description | no | `bounded-term-saturation` |
| Non-atomic consistency search | no | `bounded-refutation` |
| Numerical consistency | no | `numerical-consistency-unavailable` |
| Eligible propositional truth table | yes | — |
| Immediate-rule equivalence | no | `bounded-rewrite` |

A complete atomic `unknown` establishes that neither side follows. The
earlier `singleton-choices` reason remains reserved for compatibility.
Step 6.4 decides those cases or returns a resource refusal.
An incomplete `no` retains the proof of the contradictory.
A non-atomic or numerical `unknown` remains procedural incompleteness. Consistency uses
`undetermined`, rather than a bare `true`, when an incomplete search found no contradiction.

For numerical questions, read `query.tfl` for the original quantity.
The legacy `canonical` field omits levels. For example, `+S²+P` over
`−S−P` yields `unknown`, method `numerical`, reason `numerical-rule-set`,
and null support. No exact denial rule exists here for a nonzero level.
Numerical premises can still establish the contradictory of a level-zero
question. On `no`, `support.proposition.tfl` gives that actual claim.

## JSON-lines process

Each request is one JSON object on one physical input line. Newline characters inside a
program are JSON escapes. Each request receives exactly one response, including malformed
programs and runtime failures; a refusal cannot terminate the process or consume the next
request. Blank lines are ignored and receive no response.

Responses are always well-formed UTF-8. Yojson can accept a malformed byte inside a JSON
string. Within the input limits the decoder reports malformed UTF-8 as
a lexical error even inside quotes or comments. An oversized question
receives `resource_limit` before decoding.
The process represents each such byte in response display strings as the four
ASCII characters `\\xNN`, with uppercase hexadecimal digits. An actual U+FFFD in
a quoted name is still valid.

Long-lived bidirectional callers must use request/reply lockstep: write one request, flush
it, and read its response before sending the next request. Writing an entire batch before
reading can fill both operating-system pipes when a proof or equivalence response is large,
leaving the engine blocked on output while its caller is blocked on input. Shell pipelines
are safe when the downstream process reads responses concurrently.

The Phase 2 commands are:

```json
{"cmd":"compile","program":"-Man+Animal\n+-Socrates*+Man"}
{"cmd":"query","program":"+-Socrates*+Man\n-Man+Mortal","query":"+-Socrates*+Mortal"}
{"cmd":"describe","program":"+-Socrates*+Man\n-Man+Mortal","term":"Socrates*"}
{"cmd":"consistency","program":"+-Socrates*+Man\n+-Socrates*-Man"}
{"cmd":"equivalence","left":"-Dog+Mammal","right":"-(−Mammal)+(−Dog)"}
```

Successful Phase 2 responses contain:

```json
{"ok":true,"schema":"logibra-runtime-0.1","operation":"..."}
```

Compile or operation failures contain `ok:false`, the same schema, and an `errors` array.
Every error has `class`, `message`, `position`, `end_position`, `where`, `span`, and
`source_line`; null means that field does not apply. `position` and `end_position` are the
legacy half-open, zero-based Unicode code-point range in the individual parser input.
`span.start` and `span.end` each contain `line`, `column`, and `codepoint_offset`, so a byte
index cannot be mistaken for a character column. Lexical and syntactic parser failures
underline the offending token, including a zero-width end-of-input error; an
`outside_fragment` operation failure spans the complete parsed proposition or term.
`internal` failures deliberately carry no source excerpt because they classify an
implementation defect, not bad user input. Malformed protocol JSON and missing or wrongly
typed request fields remain protocol errors rather than runtime records.

The public diagnostic vocabulary keeps `lexical`, `syntactic`, `name_resolution`,
`outside_fragment`, `incomplete_search`, `resource_limit`, and `internal` distinct.
`name_resolution` identifies an unknown atom in `ask`, `signed-ask` or `signed-find`,
a declaration error or a mismatched relation arity. A legacy query that completes its
work budget but reaches an incomplete logical bound reports that abstention through the
result's `completeness` record. Exceeding the inference work budget is instead a
`resource_limit` operation failure, never disguised as `unknown` or non-entailment.

The older `check`, `parse`, and `render` commands remain available with their existing
response shapes. Their error records receive the same additive range metadata: the legacy
`pos` remains, while `end_pos`, `span`, and `source_line` carry the new boundary. This
preserves callers using the original argument-checking boundary while the complete-program
commands add the production runtime.

The one-shot human `tfl` commands are not a second JSON-lines request protocol. They load
one UTF-8 `.tfl` file, print terminal-oriented text by default, and emit one `tfl-cli-0.1`
record when the user requests `--json`. `tfl repl` instead loads the file once and accepts
plain interactive command lines; its optional `tfl-repl-0.1` JSON-lines output records one
result per command while keeping the session alive after handled failures. Both structured
surfaces reuse the serializers above so proof, completeness, and evidence records cannot
drift from this process boundary. The command grammar and session contract are specified
in [command-line.md](command-line.md).

### Checked answer records

```json
{"cmd":"ask","program":"−A+B\n±a*+A","query":"±a*+B"}
```

The reply uses the same `logibra-runtime-0.1` envelope with `operation`
equal to `ask`. The `answer` object has its own schema. File and REPL
machine output carry the identical object for the same program and
byte-identical question passed to the runtime. The REPL trims command
whitespace around the question before calculating work and positions.
Failure responses use the ordinary diagnostic shape and omit `answer`.

| Field inside `answer` | Meaning |
|---|---|
| `schema`, `profile`, `method` | `logibra-answer-0.1`, `atomic-0.1`, `PZ` |
| `work` | Integer work units charged to the request |
| `verdict` | `yes`, `no`, `open` or `conflict` |
| `premises`, `goal` | Ordered array of statement occurrences and a separate question occurrence. Each contains `id`, `text`, and `span`. Zero identifies the goal. Premise IDs start at one. |
| `vocabulary` | Ordered array of atom keys, each with the string `name` and boolean `singular` |
| `query`, `denial` | Proposition views for Q and its exact contradictory |
| `consistency` | `consistent` with a model or `inconsistent` with a refutation |
| `positive`, `negative` | Support for Q and for its denial respectively. A check is `established` with a refutation or `not-entailed` with a model. Both fields are null on premise conflict. |

Every completed check has `status`, `complete:true` and exactly one of
`model` or `refutation`. The latter uses the same point tree as singleton
evidence. For the request above the positive check has
`"refutation":{"closed":1}`. The negative check has `"model":[[1,2,3]]`.
The individual belongs to A and B and denotes a*. See
[model rows and proof points](database-answers.md#reading-the-evidence).
A premise conflict still has `ok:true`. Always inspect the verdict.

### Signed answer records

```json
{"cmd":"signed-ask","program":"±Ada*+(+Reader−Staff)","query":"±Ada*+Reader"}
{"cmd":"signed-consistency","program":"±Ada*+(+Reader−Staff)"}
{"cmd":"signed-equivalence","left":"−A+(+B+C)","right":"−A+B"}
```

Successful `logibra-runtime-0.1` replies put the command name in
`operation`. Runtime failures omit both `operation` and `answer`. The
`answer` object has schema `logibra-signed-0.1`, profile `signed-terms-0.1`,
integer `work`, ordered `inputs` with occurrence IDs,
text and spans, and the ordered `vocabulary`. Models use the same row
and dictionary format as the atomic operation.
The [command line](command-line.md#signed-class-commands) and REPL use
their own envelopes around the same answer.

| Operation | Additional fields inside `answer` |
|---|---|
| `signed-ask` | `goal`, `query`, `denial`, `verdict`, `consistency`, `positive` and `negative` as in the atomic operation, with signed refutations. The premises are in `inputs`. |
| `signed-consistency` | `consistency` with status `consistent` or `inconsistent`. The premises are in `inputs`. |
| `signed-equivalence` | `inputs` holds left then right. Boolean `equivalent` is true exactly when both `forward` and `reverse` are established. A directional check carries `established` with a refutation or `countermodel` with a model. |

The comparison above establishes the forward direction. In reverse the
model `[[1,2]]` has one individual in A and B outside C. It satisfies
the right proposition and falsifies the left.

Every completed check has `status`, `complete:true` and exactly one
of `model` and `refutation`. The signed refutation is a flat array of
events in prefix order. Decode one tree and require the end of the array.

| Event | What follows it |
|---|---|
| `{"impossible":p}` | A local proof that point p fails with other names free. |
| `{"join":p,"owners":[i,j]}` | A local proof that p fails separately, then one tree per listed owner in order. The array lists every possible target. |
| `{"test":a}` | Two local proofs, first with atom a false and then with a true. |
| `{"fails":i}` | A leaf citing the violated occurrence. Zero denotes the added assumption. |

For the Ada question the positive check contains
`[{"impossible":1},{"test":2},{"fails":1},{"fails":0}]`.
If Ada is outside Reader, premise 1 fails. Otherwise the denial fails.
See [point numbering and directional assumptions](signed-terms.md#questions-equivalence-and-evidence)
and [independent replay](signed-terms.md#independent-replay).

## Named query records

```json
{"cmd":"signed-find","program":"±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff","query":"±?who+Reader","max_work":20000}
```

The optional `max_work` must appear at most once and be a JSON
integer between 1 and 8,000,000 inclusive. Omitting it selects the
ceiling. A malformed field is a protocol error. A rejected program,
template or preflight check returns the usual runtime diagnostics
without an answer.

A successful `signed-find` response contains the following `answer`
object. The file command and REPL share it.

| Field | Meaning |
|---|---|
| `schema`, `profile` | `logibra-bindings-0.1` and `named-unary-0.1` |
| `work`, `limit` | Total request work charged and effective allowance |
| `template` | Original `source`, trimmed `span`, exact `variable` and `variable_span` |
| `base` | The [signed consistency answer](#signed-answer-records), including when there are no names |
| `rows` | In order, a `candidate` and its full `evidence`, identical to the signed answer for the ground claim |
| `coverage` | `status` is `complete` or `partial`. The `reason` is null on completion, otherwise `work_limit` or `ground_size`. The `unchecked` array contains all remaining candidates in order. |

Each candidate contains a `key` with `name` and `singular`, plus the
first mention's `statement_id` and `span`. The query example returns
Ada's row with verdict `yes`, then Ben and Cal in `unchecked`. Removing
the limit completes the other two rows with verdicts `no` and `open`.
Use `evidence.goal.text` for the exact ground question. A response
may be larger than a pipe buffer. Read it fully before sending another
request.

## Named ground relations

Select `Tfl.Runtime.Ground` for the
[fixed participant profile](named-relations.md). This is an opt-in
typed operation on the same compiled program. A relation declaration
supplies a symbol and arity even without a fact. In the following
example, the passive question is supported and the unmarked reversal
is open.

```ocaml
let k = Result.get_ok (Tfl.Runtime.compile "±Ada*+(Reads±Book*)")
let q = "±Book*+(Reads₂₁±Ada*)"
let r = Result.get_ok (Tfl.Runtime.Ground.ask k q)
let verdict = Tfl.Answer_policy.verdict r.result.answer
let checked = Tfl.Runtime.Ground.verify_answer k q r
```

The question result includes the original goal occurrence, its compact
spelling, the compact denial and the checked answer. For consistency
use `Ground.consistency k` and `Ground.verify_consistency k report`.
The check is a model or a closed proof. An inconsistent base ends
the question with a conflict. A consistent base includes the two
separate checks and its own model.

Reports bind the profile, all premise occurrences, explicit declarations,
the unary vocabulary, relation keys and each relational occurrence.
The premise number is one-based. Zero denotes the question. The head
span covers the written token including any suffix. The positions
give keys and half-open spans in original text order with one-based
destination roles. See [certificates](named-relations.md#evidence-for-fixed-tuples)
for the distinct order of model coordinates and proof branches.

The optional positive `max_work` is capped at 8,000,000. An issue call
reserves evidence, searches and checks the result with a shared budget.
Independent verification repeats preparation and checks the supplied
evidence without a new decision. As on signed reports the work field
is telemetry checked for range. A verifier does not reconstruct the
producer's exact search cost. Input failures, an unsupported combination,
an unknown question symbol and a work refusal return errors. A
well-formed request to check mismatched evidence returns `Ok false`.

## Ground relation bindings

`Tfl.Runtime.Ground.find ?max_work program template` uses the
[participant grammar and result order](query-variables.md#free-participants-of-a-binary-fact).
For example, after loading `±Ada*+(Reads±Book*)`, the template
`±?who+(Reads±Book*)` returns Ada with `yes` and Book with `open`.
Each row can be replayed by passing its `evidence.result.goal.text`
and its `evidence` to `Ground.verify_answer` with the same program.

## Checking multiple conditions

`Tfl.Runtime.Ground.join ?max_work program conditions` runs the
[host conditions](filters.md#host-operations) with a shared allowance.
Pass 1–1,024 conditions. The diagnostic identifies the condition,
counting from one. Class and relation conditions use individual query
limits. Internal column labels `?_1`, `?_2` and so on identify
separate uses of `?_` in the evidence. They cannot be bound directly.
Refuse a product too large to count before expanding it.

The report carries the original conditions, variable order, catalog,
checked base and the same coverage and work fields as a relation query.
A row contains its ordered assignment, [combined verdict](filters.md#what-a-row-establishes)
and one complete ground report per condition in input order. Each
report can be replayed with `Ground.verify_answer`. A cutoff within an
assignment leaves that whole assignment unchecked. A contradiction
cannot be hidden by an empty product or a later condition.

## Selecting columns

`Tfl.Runtime.Ground.select ?max_work program conditions ~columns`
validates the requested variables before enumerating. The complete
join is available as `checked`, including partial coverage, the
unchecked index, work spent and the base report. Inspect
`checked.coverage` even with no groups. A work cutoff can occur
before the first supported row or between its witnesses.

Each group has its ordered list of structural `values` and all
`witnesses` as zero-based indices into `checked.rows`, in order.
`conflicts` uses the same indexing. `inconsistent` records a closed
base even when no rows exist. With `~columns:[]` any supported rows
contribute to a single empty tuple. See [the named existential distinction](filters.md#coverage-and-projection)
and the [worked application](../examples/reading_list.ml).

## Explanations

```json
{"cmd":"why","program":"±Ada*+(+Reader−Staff)","query":"±?who+Reader"}
{"cmd":"why-not","program":"±Cal*+Staff\n@term Reader","query":"±Cal*+Reader"}
```

Both commands accept the same inputs, including optional `max_work`.
A successful request returns an `explanation` record. An open classical
answer to `why-not` includes models for both possibilities. Refusals
retain the original failure class and location. See [methods, evidence
and limits](explanations.md#request-and-reply-fields) for rule and
scoped requests and the correspondence with the REPL.

## Named support

Use `cmd` set to `support` with exactly `program` and `query`.
Each example is one engine request.

```jsonl
{"cmd":"support","program":"±a*+Reader\n±a*−Reader","query":"±a*+Reader"}
{"cmd":"support","program":"±a*+Reader\n@term Flag","query":{"goal":"±a*+Flag","rules":[{"body":["±?x+Reader"],"head":"±?x+Flag"}]}}
{"cmd":"support","program":"±a*+Reader\n±a*−Reader","query":{"conditions":["±?x+Reader"],"columns":["?x"]}}
```

A question string abbreviates a `goal` object. Pass `conditions`
together with `columns` for a selection. Objects accept optional
`rules` and an integer `max_work` from 1 through 8,000,000. Reject
duplicates, unknown fields and mixed requests. The same object is
one argument to [the human command](command-line.md#support).

A success carries `profile` equal to `named-support-0.1`, `work` and
the [evidence](support.md#identity-evidence). `inputs`, `declarations`
and `rules` retain the sources. `identities` records each representative
and positive link. Each entry in `steps` supplies a key and either a
premise ID, reflexivity or a rule instance with its parents. Step,
premise and rule IDs start at one. Assignment indices start at zero.

Direct answers give the original `query`, normalized `question`,
`state`, `support` and `opposition`. Each side gives `reason` equal to
`derived` with step IDs or `no-derivation` with an empty list.
Selections give `conditions`, `columns`, `complete`, `rows` and
`groups`. Each row includes a binding and the separate checks.
A disputed result is successful. A failed compilation, rejected
field or unfinished direct or selection search withholds the result.

### Integrity records

Use `constraints` in place of a goal or selection. Pass a nonempty
array of [denial constraints](support.md#integrity-constraints). For example

```jsonl
{"cmd":"support","program":"±a*+Reader\n±a*−Reader","query":{"constraints":[["±?x+Reader","±?x−Reader"]]}}
```

The report repeats `constraints` and the shared proof tables.
Each entry in `violations` has a one-based `constraint` and a `row`
with its zero-based assignment index, binding, state and checks.
`checked` and `total` count assignments across all constraints.

| `integrity` | `complete` | `violations` | `next` |
|---|---|---|---|
| `clear` | true | Empty | null |
| `violations` | true | All established matches | null |
| `incomplete` | false | All matches in the checked prefix, possibly empty | First unchecked `constraint`, `assignment` and diagnostic `reason` |

All three records have `ok` set to true. Errors before the scan
return no report. A limited scan preserves the states of the
violations already checked.

## Counted statements

The [OCaml interface](../lib/tfl/numerical.mli) `Tfl.Numerical` applies
[Murphree's counts](numerical-terms.md) under the evidence profile
`numerical-terms-0.1`. Use `compile` for validation, `evaluate` to
count one supplied model, `ask` to derive by the rules and `verify`
to check a certificate against the original statements. `Not_derived`
means that the rules were exhausted. It never claims that the
conclusion fails to follow. An exhausted budget is a separate error.
Counts have no file directive or process command, and the levels
`^1` to `^3` keep their inherited meaning.

## Other quantity systems

[`Tfl.Szabolcsi`](../lib/tfl/szabolcsi.mli) reads the same signs with
exclusive values and compares two counts. [`Tfl.Proportions`](../lib/tfl/proportions.mli)
covers fractions and Peterson's five quantities. Both follow the
[comparison of systems](quantities.md) and have the operations `compile`,
`evaluate`, `ask` and `verify`. The system and any context are part
of the evidence. A certificate from one does not verify under another.

## Alternative existence policies

The [OCaml interface](../lib/tfl/existence.mli) takes a mandatory
`policy`, a list of premise fields and a goal field on each call.
Use `Tfl.Existence.compile` for validation, `evaluate` for one
supplied interpretation, `ask` for unrestricted decisions and
`verify` for checking a certificate against the original input.

| Policy | Evidence profile | Reading |
|---|---|---|
| `Free` | `free-terms-0.1` | [Quantify over X](existence.md#free-terms) within a nonempty outer domain. |
| `Model_adaptive classes` | `restricted-classes-0.1` | [Require a witness](existence.md#restricted-models) for each listed class. |
| `Language_adaptive` | `explicit-import-0.1` | [Add existence conditions](existence.md#explicit-import) inside selected formulas. |

The [worked example](existence.md#asking-and-checking) shows how
to inspect and replay a result. A supplied model can be inadmissible
under the selected restrictions. A proof request on inconsistent
premises instead returns a checked conflict. These typed operations
have no file directive or process command. Existing process commands
retain their original denotation and consistency rules.
