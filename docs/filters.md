# Combining and projecting named answers

Term Logibra · Phase 21 · typed query operation on the
[named ground interpretation](named-relations.md)

## What a row establishes

For each complete binding ask every condition independently on the
same file. Each answer retains both sides of its [ground evidence](runtime-api.md#named-ground-relations).
A row asks which conditions have individual support. Combine statuses
left to right with this symmetric table.

| Earlier conditions | yes | no | open | conflict |
|---|---|---|---|---|
| yes | yes | no | open | conflict |
| no | no | no | no | conflict |
| open | open | no | open | conflict |
| conflict | conflict | conflict | conflict | conflict |

A yes row has every condition established. A no row has at least one
opposed condition and no conflict. An open row has at least one open
condition with all others open or supported. Never stop at a no and
lose a later conflict. An inconsistent file already establishes a
conflict before enumeration, including an empty catalog.

Two open conditions do not settle the denial of their conjunction.
Take `±a*−(+A+B)`. Membership of a in each class is open. A model
with just a in A alone and a second model with a in B alone witness
both uncertainties. The compound membership question itself has
answer no. With only the declarations of a, A and B, the same two
individual questions are open and compound membership is open too.
This difference is why the operation returns the separate reports.

## Host operations

Use an ordered nonempty list of conditions. Each has its own scope
for offsets and diagnostics. These are host requests, outside the
grammar for program lines.

| Condition | Effect |
|---|---|
| `Class "±?reader+(+Reader−Staff)"` | Ground one [signed subject](query-variables.md#one-free-subject) on the full ground profile. |
| `Relation "±?reader+(Reads±?book)"` | Ground both written [participants](query-variables.md#free-participants-of-a-binary-fact), preserving their roles. |
| `Equal ("?x","?y")` | Ask the positive identity of the two bound names. |
| `Different ("?x","?y")` | Ask the explicit negative identity of those names. |

Only participant and class conditions bind variables. Each filter
must refer to named variables already introduced by previous conditions.
A repeated variable always chooses the same catalog key. Different
variables can choose the same key or distinct aliases. For independent
a and b with no evidence about their identity both filters return open.
A shared property alone does not change that. Adding `±a*+b*` yields
yes for equality and no for difference. Adding just `±a*−b*` reverses
these two answers.

Each `?_` occurrence in a condition binds a fresh hidden column at that
position. Its name cannot be used by a filter, requested as an output
column or shared across conditions. It tries every catalog name. Use
a shared named variable to require the same book twice. Anonymous
individuals in a logical model never become new binding candidates.

## Coverage and projection

Form the [ordered product](query-variables.md#pairs-and-repeated-variables)
over first occurrences, including hidden columns. Validate the full
request before the first row. Check one complete assignment at a time
under one work allowance. No incomplete row contributes evidence.
Report the first unchecked index, count and reason on interruption.
The checked prefix cannot establish the absence of a later positive,
additional contributing rows or a later conflict.

Projection takes an ordered list of distinct visible columns. Keep
only yes rows. Group by the structural keys of these columns in first
support order. Each group cites all contributing full rows including
hidden names and their evidence. Zero requested columns give one
empty tuple exactly when at least one checked named row succeeds.
Keep conflicts separately visible, including those encountered after
the first match. Never relabel an incomplete result as complete.

For `−(−a*)+b*` and `+Reader+Reader` the first premise restricts
everyone to a or b. Two distinct individuals with only a reading
satisfy both. So do the same two individuals with only b reading.
The existential follows and no specific named reader follows. Thus
even a complete, empty projection cannot answer a model-level
existential question.

## Acceptance workload

Ask for a non-staff reader who reads a book. Use the first two
conditions in the host table and the class condition `±?book+Book`.
Give Ada the compound classification and two positive Reads edges
to different named books. Each target also has a Book fact. With
three names the product has nine assignments. Expect two supported
bindings and one projected reader with both witnesses. Check the
first eight and the complete set separately, vary the order of
the inputs to place support late and force a conflict after a
supported condition in the status table. A bound on work must never
yield a claim that the listed books are the only possible ones.

## Run the example

From the checkout, run this offline application.

```bash
opam exec -- dune exec examples/reading_list.exe
```

The [program](../examples/library.tfl) classifies Ada on line 1.
Lines 2 and 4 establish a Reads edge and a Book classification
for Blue. Lines 3 and 5 do so for Gold. The [query](../examples/reading_list.ml)
projects to the reader. Ada appears once with two contributing rows.
The application independently verifies every contributing ground
report. Both books remain visible. It makes no claim that the file
lists every book or that Blue and Gold must be different individuals.
The [selection result](runtime-api.md#selecting-columns) keeps all
nine checks available as rows with three reports each.
