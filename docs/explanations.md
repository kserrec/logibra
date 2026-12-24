# Explaining an answer in Term Logibra

Give `why` the question you want to trace. Use `why-not` with the
same question to see what prevents a conclusion. Both use the current premises,
including successful edits in the REPL. Neither relies on an earlier answer.
A JSON reply contains the same evidence as the human display. For a
durable, independently checkable record use [saved evidence](evidence.md).

## Which readers qualify?

From the checkout with the [development tools](../README.md) installed,
run the following command.

```sh
opam exec -- dune exec tfl -- why examples/readers.tfl '±?who+Reader'
```

Ada's ground question is `±Ada*+Reader`. Assume the denial. If Ada
is outside Reader, line 1 fails. If Ada is in Reader, the denial fails.
That closes both branches of the test. Ben has an explicit negative
fact on line 2. Cal's Staff membership leaves Reader open. Now try
`why ±?who+(+Reader−Staff)` in a REPL loaded with the same file.
Cal is excluded by the Staff fact. An unnamed Reader on line 4 never
becomes an extra named binding.

`--max-work 20000` on the first query checks Ada and leaves Ben and
Cal unchecked. The reply distinguishes a completed list of named
bindings from a partial list and gives the stop reason. A completed
list can still have open rows.

## Why is Cal's answer open?

```sh
opam exec -- dune exec tfl -- why-not examples/readers.tfl '±?who+Reader'
```

Look at Cal's row. In one model Cal is Staff and outside Reader.
In the other Cal belongs to both. Both models satisfy every premise.
A model describes one possible interpretation. An omitted membership
is false **in that model**. The program can leave it open.

| Outcome | What `why-not` shows |
|---|---|
| Established | The conclusion already follows. The trace gives its proof. |
| Contrary | Ben's exclusion follows from line 2. His proof closes the question. A countermodel shows the question false. |
| Open | Both possible interpretations for a classical question. Named support with neither sign has no derivation for either side. |
| Conflict | Add `±Ada*−Reader` in the REPL. Signed answers show the inconsistent base. Named support retains both derivations when it has both signs. |
| Unsupported | For `±?who+(Read+Book)` the signed method reports `outside_fragment` at the predicate. |
| Exhausted | A refusal before any result returns the original error. A partial named enumeration lists the remaining names as unchecked. |

Suggestions about missing links appear only on open answers. They
never enter a proof, become facts or edit the program. Use `reload`
to discard session edits and restore the on-disk premises.

## Which rule and which parents?

Named support uses atomic facts. Try this request in the
[JSON-lines engine](runtime-api.md#json-lines-process).

```json
{"cmd":"why","program":"±a*+A\n±a*+B\n@term C","query":{"method":"support","goal":"±a*+C","rules":[{"body":["±?x+A","±?x+B"],"head":"±?x+C"},{"body":["±?x+A"],"head":"±?x+C"}]}}
```

Both rules apply. The chosen proof uses rule 2 with `?x=a*`, cites
step 1 as its parent and shows the source premise. Support and
opposition are independent. Each side ranks the roots recorded by
[the support engine](support.md) by number of distinct steps plus
distinct identity links used to justify substitutions. Ties keep
the first recorded root. The trace keeps each application's actual
parents and counts shared steps once. There is no search for a global
minimum. Signed and scoped decisions supply a single proof per closed
check. All branches of that proof matter.

If two names denote the same object, the trace includes the identity
links connecting the spellings that differ. For example, given
`±a*+b*`, `±x*+y*`, `±a*+(Read±x*)` and `±b*+(Read±x*)`,
asking for `±b*+(Read±y*)` selects the last fact. Only `x*=y*`
is needed. Relation arguments keep their role order. An identity can
be read in either direction. In JSON, `representative` identifies the
original group of names. The `via` entries give the selected links
from the [identity evidence](support.md#identity-evidence).

## Did Ada choose and keep the same book?

```sh
opam exec -- dune exec tfl -- why examples/shared-reader.tfl "$(cat examples/shared-book.json)"
```

In the [reader argument](scoped-proterms.md#reader-argument), the rule
for each non-Staff Reader binds one book for both relations. In the
goal the two verbs occur in the reverse order. The proof still closes.
The only name, Ada, remains open as a candidate book. The assertion
that some such book exists has its own proof. Change the request to
[separate books](../examples/separate-books.json) and the existential
question itself becomes open. This command exits with status 1.

```sh
opam exec -- dune exec tfl -- why-not examples/shared-reader.tfl "$(cat examples/separate-books.json)"
```

The countermodel gives Ada point 0. `Chose(0,1)` and `Kept(0,2)`
use two different books. Nothing requires a common book. A second
model satisfies both predicates at the same pair. To check what
identifying one book adds, enter the following line in the REPL,
then repeat the original shared-book query.

```text
add ±Blue*+(+Book+(Kept₂₁±Ada*)+(Chose₂₁±Ada*))
```

Blue now appears as a supported candidate. To check the conditional
alone, use `scoped` with the `each` object as the goal and an empty
program. The shared rule as a premise proves it. The separate
existentials leave it open. With Ada also in the program, asking the
solver to prove the entire shared rule from itself reaches the
8,000,000 work limit. The grounded and projected questions above
finish within the limit.

## Request and reply fields

In the REPL type `why` or `why-not` followed by a question or one JSON object on
the same line. The file command takes that same argument after the
file name. In the engine send it as `query` alongside `cmd` and
`program`. A string asks a signed class question or, for a subject
variable, enumerates named objects. An object specifies `method` and
`goal`. Extra and duplicate fields are rejected.

| Method | Goal | Additional input |
|---|---|---|
| `signed-ask` | Ground signed question | None |
| `signed-find` | Signed question with a subject variable | None |
| `support` | One ground named question | Optional `rules` array, each with `body` and `head` |
| `scoped` | One scoped statement | Optional `premises` array |
| `scoped-project` | Shared object with fixed subject | Optional `premises` array |

Scoped statements use a plain string, `{"shared":S}`,
`{"self":binder,"body":text}` or `{"each":binder,"guard":text,"same":S}`.
Use `"test":text` in place of `"same":S` for a simple consequence.
Here `S` has string fields `binder`, `target` and `body`. See the
[complete request](../examples/shared-book.json). Scoped methods
append these premises to the program's plain statements and reject
program declarations. Supplied fields retain their own source spans.
If a scoped method refuses a statement from the program, its
diagnostic uses the original physical line, indentation and
code-point offsets, including after a REPL edit.

Set a work limit once, as `--max-work N` or JSON `max_work` in the
envelope or query object. The range is 1 through 8,000,000. A separate
fixed budget bounds traversal and display across the entire response.
A display refusal cannot produce a truncated proof.

The `explanation` object carries schema `logibra-explanation-1`, method,
profile and limit. The profile identifies the proof method. For
`signed-find` this is `signed-terms-0.1` for the consistency check
and each ground answer. The native [binding record](runtime-api.md#named-query-records)
uses `named-unary-0.1` for the enumeration around those checks.
Classical answers give `verdict`, `reason` and
`proof`. A proof under `positive` closes the denial, `negative` closes
the question, and `base` closes inconsistent premises. Signed proofs
use the [signed record encoding](runtime-api.md#signed-answer-records)
with one-based vocabulary positions and premise numbers. Zero denotes
the assumption. Scoped proofs list nodes in preorder with explicit
parent IDs, zero for the root, and child counts for splits. A clash
closes a branch. Projection separates `answer`, `rows` and
`named_witness`. Named support gives `state`, `support` and
`opposition`. A null root means there was no derivation for that sign.

For `why-not`, `countermodel` satisfies the premises and the denial.
`model_for_question` satisfies the premises and the question. Signed
models list one array of one-based vocabulary IDs per point. Scoped
models give `size`, the point assigned to each name in `owners`, and
the true class and directed relation `facts`. Points start at zero.
Named support reports only recorded derivations. Open answers can
include a `suggestions` array with `kind` set to `suggestion`.
Runtime refusals retain the diagnostic in `errors` and omit
`explanation`. The engine uses its usual `error` field for a
malformed request envelope.
