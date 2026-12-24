# Term Logibra offline examples

Run from the root of a [built checkout](../README.md#build-and-test-from-source).
Start with Ada. She chose a book and kept it. Can we prove that she kept
a book she chose? Can we name the book?

```sh
opam exec -- dune exec examples/tour.exe -- scope
```

The first answer is **yes**. A local reference, called a proterm,
ties the two actions to one book. There is no supported name for it.
If we only know that Ada chose a book and kept a book, the answer
is **open**. The books could differ.

Run every section or list the names you can use in place of `scope`.

```sh
opam exec -- dune exec examples/tour.exe
opam exec -- dune exec examples/tour.exe -- --list
```

## Run the offline checks

The ordinary `dune test` run includes the OCaml tour. For the full
[CI check](check_offline.py), including the Python roster client, use
Python 3.7 or newer and the same checkout. Dune copies the declared
inputs into a fresh directory. The checks use local executables and
need no account, API key, network or live model.

```sh
opam exec -- dune build @examples/offline --sandbox=copy --force
```

This runs each section separately and together, compares coverage with
the [version 1 evidence fixtures](../test/evidence-v1.records) and
replays each record through the command. It also exercises the reading
list and club, Moss comparison, formatting, in-memory edits, assertions,
explanations and both data formats. A different source, changed question,
truncated proof or exhausted replay budget must withhold the answer.

## Choose a question

The source column links to the actual inputs. For OCaml examples,
find the function named after the section. The tour selects each
operation explicitly. A class file, a rule module and a typed argument
have different input languages.

| Section | Question and expected result | Source |
|---|---|---|
| `core` | Does Ada's classification imply membership? Yes. Describing Ada returns two results under a bounded search. | [Core operations](tour_database.ml) |
| `readers` | Which names are readers? Ada yes, Ben no, Cal open. With 20,000 work units, only Ada was checked. | [Classes and complements](readers.tfl) |
| `books` | Which non-staff readers read a book? Project nine assignments onto Ada, retaining Blue and Gold as witnesses. | [Library facts](library.tfl) |
| `dispute` | What if both signs are present? Four support states, one integrity violation, a classical conflict. | [Disputed facts](disputed.tfl) |
| `alternatives` | Either reader would trigger the alert. A named rule leaves it open. Two classical conditionals prove it. | [Rule and conditionals](tour_database.ml) |
| `club` | Who is eligible after linking three modules? Ada yes, Ben open. | [Project manifest](reading_club/logibra.json) |
| `family` | Is Mei an ancestor of Eve? Yes, through Leo. Direct parenthood stays open. Inspect the plan and replay the incremental answer. | [Family](family.tfl) |
| `organization` | Does Desk have an escalation route to someone on call? Yes. Desk's own on-call status stays open. | [Teams](organization.tfl) |
| `statements` | Do the invitation rule and Ada's membership in Reader imply an invitation? Yes. A second conditional exchanges relation roles. | [Compound statements](tour_logic.ml) |
| `relations` | Does regrouping retain the pair? The general search hits its point limit. The two-point decision succeeds. A separate unrestricted query proves existence without naming a book. | [Paired and quantified relations](tour_logic.ml) |
| `scope` | Do choosing and keeping refer to the same book? Compare shared and independent witnesses. Then try a barber who shaves themself. | [Local references](tour_logic.ml) |
| `giving` | Who gave what to whom? One supported tuple among 27, with the same roles after permutation. | [Three-place relations](tour_logic.ml) |
| `finite` | Must Ben return Ada's visit? Yes at size one, open at size two. One supplied structure shows why. | [Finite universes](tour_logic.ml) |
| `existence` | Does a name supply a witness? Compare free terms with requirements on a model or one statement. | [Three policies](tour_logic.ml) |
| `counts` | How many applicants lack a badge or diploma? The rules leave the bound undecided. Exact counting proves five as an upper bound and leaves four open. | [Murphree](tour_numbers.ml) |
| `comparison` | Does a proper subclass have fewer members? Yes for finite sizes. This operation refuses unrestricted sizes. | [Szabolcsi](tour_numbers.ml) |
| `shares` | Do strict majorities overlap? Yes. Two halves may be disjoint. Calling a share “many” needs a threshold. | [Szabolcsi and Peterson](tour_numbers.ml) |
| `teachers` | Did any teacher give at least three books? Compare local proofs, aligned counted relations, a fixed size and one classroom. | [Numerical relations](tour_numbers.ml) |
| `modal` | Does a predicate hold necessarily? Moving the necessity operator changes a proof into a countermodel. | [Possible worlds](tour_profiles.ml) |
| `relevance` | Does one proof use both duplicate premises? One proof leaves this unresolved. A complete search rules it out. | [Premise use](tour_profiles.ml) |
| `synthetic` | What survives combining counts, necessity and premise use? All eight profiles replay a six-branch proof. | [Profile combinations](tour_profiles.ml) |
| `moss` | Does the conclusion about giraffes follow? Open until transitivity is supplied. See translations from all eleven fragments. | [Source profiles](tour_profiles.ml) |

## Reuse the path rules

The version 1 standard library contains one [module](stdlib/v1/paths.tfl).
Both [family](family.tfl) and [organization](organization.tfl) use the
two relations and two rules. The example root is `examples/`. Each
entry loads its own theory.

```text
@import PathsV1 "stdlib/v1/paths.tfl"
```

With the `positive-rules-0.1` profile, put this line after the module
header and before the first declaration. Supply directed
`PathsV1.Direct` facts and ask about `PathsV1.Reach`. A path uses at
least one link. One rule copies a direct link and the second extends
a path by one link. A cycle can establish a path back to its start.
Without evidence, a path question can stay open.

In a new project, keep the [file](stdlib/v1/paths.tfl) under the
project root and use the correct relative import from your entry.
There is no implicit search path. The version is explicit in both
the module identity and the directory. One linked project shares
one pair of relations across all imports of that file. Keep unrelated
graphs in separate projects. The application facts and the on-call
policy belong to their callers. See [module resolution](../docs/modules.md).

```sh
opam exec -- dune exec examples/tour.exe -- family
opam exec -- dune exec examples/tour.exe -- organization
```

## Read the evidence

Each answer passes the [checker](tour_check.ml), export and replay
against its original source and query. An open answer has models for
both sides. A partial scan leaves some assignments unchecked. A refusal
produces a diagnostic and no evidence for that request. A derivation procedure can also
report that it found no proof. See [the guarantees](../docs/evidence.md)
for the difference between certificate replay and recomputing a result.

To inspect full records, including all premises, query fields and proof
data, add `--records`. Each line is one JSON value. The newline separates
records and is outside the exact bytes accepted by `tfl replay`.
Keep the output private if you substitute your own data. It includes
comments and private modules.

```sh
opam exec -- dune exec examples/tour.exe -- --records relevance
```

## Use the file commands

Run a saved suite including the answers, work limit and unsupported
question. Then inspect the countermodel for two separate books.
Here `why-not` prints `open` and exits with status 1 because the premises
allow the claim to fail. This is the expected result.

```sh
opam exec -- dune exec tfl -- test --snapshot examples/readers.snapshot.jsonl examples/readers.tfl examples/readers.test.jsonl
opam exec -- dune exec tfl -- why-not examples/shared-reader.tfl "$(cat examples/separate-books.json)"
```

For a proof with one shared book, replace `separate-books.json` with
[shared-book.json](shared-book.json) and use `why`. To try an in-memory
edit, [retract the disputed line](../docs/sessions.md#try-an-edit).
The [formatter and editor](../docs/editor.md) can check the single-file
examples. For projects, use [the manifest commands](../docs/projects.md).

## Import data and follow a proof back to a row

Run the [Python client](import_roster.py) with Python 3.7 or newer.
It uses the standard library and the local engine.

```sh
opam exec -- dune exec -- python3 examples/import_roster.py
```

The [CSV](roster.csv) and [JSON](roster.json) imports each establish
membership for Ada via record 1, field `reads`. Ben has explicit
opposition to being a reader. Neither sign of membership is supported.
The [embedding protocol](../docs/embedding.md) replays these proofs
against the imported data in the same local session.

For longer traces, run the [reading list](reading_list.ml),
[reading club](reading_club.ml) or [Moss comparison](moss.ml).

```sh
opam exec -- dune exec examples/reading_list.exe
opam exec -- dune exec examples/reading_club.exe
opam exec -- dune exec examples/moss.exe
```
