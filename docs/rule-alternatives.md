# When either reader would trigger the same alert

Term Logibra · Step 22.3 · Decision on uncertain facts

## Acceptance workload

Use [the two possible readers](filters.md#coverage-and-projection) with
a single shared conclusion, Alert(a). Check the same question using
individual ground proofs and classical conditionals.

- Require two open memberships, a proved existential and no rule output.
  Alert(a) must remain open under the rules and follow from both
  conditionals together. Neither conditional alone should suffice.
- Check what changes with a known reader, with aliases, without the
  existential, and when the alert is independently established or denied.
- Compare both readings against a complete census for the stated domain
  restriction. Verify the evidence, including a conflict. A stopped
  search must withhold the result. Measure completed and refused checks,
  work, evidence size and CPU time separately.

## Decision

The [finite rule operation](finite-rules.md) requires a proof of each
signed condition for a **particular substitution** in a consistent
round. Several possible substitutions cannot pool their evidence.
A proof may use all of TFL admitted by that operation, including an
indirect proof of a membership.

Use [compound statements](statements.md#shared-classes) to reason
classically across alternatives. An implementation must never translate
the rules silently into conditionals. The two requests can differ even
when there are no unnamed individuals.

## One question, two readings

Every individual is a or b. There is at least one reader. We want
to know whether a should receive an alert if either person reads.
The recipient stays a in both cases.

```text
−(−a*)+b*
+Reader+Reader
```

The first line puts everyone outside the singleton a inside the
singleton b. The names may coincide. Two models suffice to see the
uncertainty. Give the names distinct owners and make only a a reader
in the first model and only b in the second. Both satisfy both lines.

### Individual support

Make the two classes available in the ground program with `@term Reader`
and `@term Alert`. A declaration imposes no membership. Consider these
two mathematical rule instances.

```text
Reader(a) ⇒ Alert(a)
Reader(b) ⇒ Alert(a)
```

`Runtime.Ground.ask` answers yes to `+Reader+Reader` and open to each
of `±a*+Reader` and `±b*+Reader`. Each proposed body has a countermodel.
No head is added. Assigning Alert either the empty set or the singleton
a still satisfies the premises, so `±a*+Alert` is **open**. No negative
alert follows from the absence of a firing.

### Classical implication

Supply the following four premises to `Tfl.Statements.ask` and ask
`+[±a*+Alert]`.

```text
+[−(−a*)+b*]
+[+Reader+Reader]
−[±a*+Reader]+[±a*+Alert]
−[±b*+Reader]+[±a*+Alert]
```

The answer is **yes**. Suppose a receives no alert. The third and fourth
lines then exclude both a and b from Reader. The first line leaves
nobody else who could satisfy the second. The premises themselves are
consistent, for example with a as the only reader and alert recipient.
This argument never chooses which person must be the reader.

Remove the conditional about b and the model with only b reading can
have an empty Alert class. Removing the conditional about a works the
other way around. Without the first premise a third, unnamed reader
also defeats the conclusion. Without the second there may be no reader.

## Nearby cases

Each row adds one premise to the original example. The columns report
the final answer about Alert(a).

| Extra premise | Individual support | Classical conditionals | Reason |
|---|---|---|---|
| None | open | yes | The reader can vary between models. |
| `±a*−Reader` | yes | yes | b must read, so its rule can fire. |
| `±a*+b*` | yes | yes | Both names denote the only individual, who reads. |
| `±a*+Alert` | yes | yes | The original facts already settle the question. |
| `±a*−Alert` | no | conflict | The rules add nothing. Both implications together contradict the denial. |

An inconsistent input or batch receives the [premise conflict](database-answers.md).
An incomplete check supplies no answer. The finite operation keeps
the actual rule parents. The classical operation keeps its checked
case analysis, which supplies no proof of an individual membership.

## Reproduce the comparison

```bash
opam exec -- dune runtest test/test_rule_alternatives.exe --force
```

The [tests](../test/test_rule_alternatives.ml) hand-expand the two
instances and replay each ground judgment and statement report. The
independent census uses the coverage premise. It allows one point
with both names or two points with either ordering of the names.
There are 4 interpretations on one point and 32 on two after choosing
the Reader and Alert subsets independently. No larger domain satisfies
coverage. This bound comes from the premise, never from the catalog.

The census varies reader existence and independently leaves identity,
each membership and the alert unspecified, asserted or denied. This
gives 2 × 3⁴ = 162 inputs. It checks which memberships hold throughout
the consistent models for individual support and evaluates the two
implications within each model for the classical reading. The separate
unnamed-reader test drops coverage and uses the unrestricted statement
operation. See [results and costs](../LOG.md#step-223).
