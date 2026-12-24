# Term Logibra implementation effort

[Shared brief](brief.md) · [Source inventory](results/inventory.json) · [Hidden cases](withheld.py)
· [Every attempt and witness](results/attempts.json)

Two isolated agents from the same model, in separate directories with no
conversation history, received the same brief and no test fixtures. They
could self-test. A and B were frozen at `75619fe`. Both then received a
fourth independent flag, staff, and had to detect any state change among
nonstaff without a promo. The revisions were frozen at `eab06e8`. No
feedback from scoring reached either agent. The scorer was written after
the attempts. It iterates over all amounts for each flag combination
using per-amount states, then separately checks the type, applicability
and ordering of every reported row in each witness. Six boundary pairs
and 128 seeded pairs per version include empty tables, unsatisfiable
guards, reorderings, overlapping signs and endpoints.

| Implementation | Nonblank lines | UTF-8 bytes | Passed | Witnesses | Median ms |
|---|---:|---:|---:|---:|---:|
| [A](attempts/A.py) | 49 | 2138 | 134/134 | 250 | 0.103 |
| [B](attempts/B.py) | 50 | 2082 | 134/134 | 250 | 0.077 |
| [A revised](attempts/A_change.py) | 51 | 2280 | 134/134 | 372 | 0.156 |
| [B revised](attempts/B_change.py) | 52 | 2217 | 134/134 | 372 | 0.125 |

Both used Python integer bitsets, one bit per cent, and scanned each
flag assignment. Both edits added six and removed four physical lines.
This is a strong implementation option on a small bounded integer range.
Space grows with the range and the number of flag combinations grows
exponentially. Both attempts assumed valid normalized inputs. They do
not parse JDM, authenticate source files, check certificates or implement
general recursion. Same-model convergence and synthetic rules limit
independence. No authoring time, human productivity or AI ranking is
inferred. The timing includes the searches only, one call per pair.
The extra flag consumes more random draws and changes the generated
inputs. The timing difference cannot be attributed to the edit alone.

## Work hidden outside the rules

The [inventory generator](inventory.py) counts nonblank physical lines
including comments, and bytes including whitespace. Selected function
groups omit imports. They overlap and should not be summed as project
totals. File totals include instrumentation. Moving work into libraries
reduces these counts even when it increases operational dependencies.

| Responsibility | Lines | Bytes | Boundary |
|---|---:|---:|---|
| Validate inputs and translate JDM | 23 | 1212 | Shared by Python, Z3 and Logibra |
| Threshold cover, intent and witness search | 22 | 926 | Finite approaches |
| Direct Python rows | 8 | 448 | Both signs and ordered IDs |
| ZEN rows | 10 | 380 | Native engine, call and normalize |
| Logibra rows | 34 | 1914 | Host threshold facts, rules, process and normalization |
| Z3 search | 32 | 1406 | Formula construction, four solver calls, model extraction |
| Independent receipt and diagnostics | 25 | 1115 | Reevaluate source cells and identify failed guards |
| Z3 proof | 15 | 829 | Model, contradiction, core and proof, no independent proof reader |
| Logibra receipt | 11 | 634 | Project native steps to original row numbers |
| Property generation | 10 | 351 | Excludes Hypothesis library |
| Independent truth and differential tests | 39 | 1874 | Excludes separate regression suite |

The full experimental policy path additionally includes the 81-line
domain and fixture generator, 102-line adapter file, 171-line search
and scoring file, 128-line trust experiment, 48-line translation tests
and shared 57-line measurement utilities. Logibra also uses a 167-line
OCaml driver shared with scaling and the audit. These are file totals
containing the smaller functions above. The separate 96-line withheld
scorer is research infrastructure. The original drivers themselves cost
71 OCaml and 27 Racket lines plus 457 Python lines for construction,
checking and running, excluded from the original input-size comparison.
[Dependency costs](baselines.md) are additional.

Business logic is duplicated in the hand oracle, the source generator
and the symbolic tests for intent. The direct receipt checker duplicates
part of the JDM grammar deliberately. Threshold interpretation lives in
the Logibra adapter, alongside an index-to-source mapping. Updating a
threshold in a real table changes one cell. A new kind of comparison
requires changes to the validator, cover, translators, independent
checker and tests. All approaches need a rule for handling a conflict
and a business owner to specify intended changes. ZEN avoids translating
rows for execution. Python alone can reproduce this bounded comparison
and an independently checked receipt at modest source cost. No empirical
maintenance advantage for Logibra appeared.
