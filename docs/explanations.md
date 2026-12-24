# Explaining an answer in Term Logibra

Give `why` the question you want to trace. It uses the current premises,
including successful edits in the REPL. It remembers no earlier answer.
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
question itself becomes open.

## Request and reply fields

In the REPL type `why` followed by a question or one JSON object on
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

Set a work limit once, as `--max-work N` or JSON `max_work` in the
envelope or query object. The range is 1 through 8,000,000. A separate
fixed budget bounds traversal and display across the entire response.
A display refusal cannot produce a truncated proof.

The `explanation` object carries schema `logibra-explanation-1`, method,
profile and limit. Classical answers give `verdict`, `reason` and
`proof`. A proof under `positive` closes the denial, `negative` closes
the question, and `base` closes inconsistent premises. Signed proofs
use the [signed record encoding](runtime-api.md#signed-answer-records)
with one-based vocabulary positions and premise numbers. Zero denotes
the assumption. Scoped proofs list nodes in preorder with explicit
parent IDs, zero for the root, and child counts for splits. A clash
closes a branch. Projection separates `answer`, `rows` and
`named_witness`. Named support gives `state`, `support` and
`opposition`. A null root means there was no derivation for that sign.
