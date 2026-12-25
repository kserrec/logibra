# Term Logibra rule comparison protocol

Step 40.3 is a correctness experiment before changing enumeration.
Keep the [comparison matrix](README.md), [historical timings](baseline.md)
and [private experiment](ground.md) intact. Compare separate native
release builds of `c40967762ce6521812d541b01451adf4bebf254a` and
the immediate parent `0a282d596bf37b5a52fde7972fff4d00305b9741`.
Require identical release inputs and the strict process and frozen
evidence controls. Also exercise the private Step 40.2 build separately
with its predicted identity change. No new production code or changes
to work. No timing or capacity claim.

## Fixed inputs and predictions

- Start with tiny named witnesses for a missing premise, duplicate
  written reasons, competing derived reasons and multiple assignments.
  Expect a newer eligible parent even when an older one proves the
  same fact. A proof from the current round cannot be a parent.
- Enumerate every directed graph including loops for 1, 2 and 3
  declared names (2 + 16 + 512). Direct implies Reach. Reach followed
  by Direct implies Reach. Require every ordered pair, including
  unreachable ones. A diagonal needs an actual nonempty path.
- Independently turn each sign of the four possible edges on two
  names on or off (256 masks). Use separate explicit propagation
  rules for each sign. Require all four states across the set.
  A missing sign is never inferred. Check both exhaustive series by
  transitive closure on adjacency matrices.
- For each development seed 40031–40038 generate one diamond with
  converging proofs, one alias and disputed identity case, a repeated
  variable case, a skewed graph and a graph with irrelevant rules.
  Vary source or catalog order and include unequal name lengths,
  duplicate facts, fixed slots and a ground rule. Do not use the
  phase holdout. These are samples. No claim of exhaustive rules.
- Compare closure from a separate set of signed facts with an ordered
  model of proofs and a linked OCaml client. Require the same key,
  substitution, assignment, proof ID, newest parent IDs, reason order,
  rule, round, final stable pass, condition observations including
  misses, cost at reads and cost per pass. Preserve separate reasons
  for the same canonical key. Require ordered selection rows and groups.
  Keep parser, initial index and verifier trust boundaries explicit.
- Check exact completion work, one unit below, one above and a fresh
  successful query after refusal. Exercise internal cutoffs in tiny
  tests. Compare refusal locations, exact serialized evidence and
  re-export across builds. Reject a mismatched expected request and
  a plausible older parent in an otherwise valid report.
- Deliberately change parent choice, omit misses, change ordering,
  shift the round and mischarge traversal separately in disposable
  builds. Require a mismatch at the intended layer, not a build failure
  or changed stamp. Restore and check each control. Preserve the
  first distinguishing example and any unexpected failures.

## Limits and records

Use Python 3.12, the locked OCaml switch and existing dependencies.
Allow 600 seconds per build, 12 seconds and 768 MiB per native batch
of at most 16 cases, 8,000,000 units per default selection and
900 seconds for a comparison after setup. Stop on drift, timeout
or other failure. Keep incomplete results in the requested output.
Record per-batch solve elapsed time, CPU, allocation, live heap after
collection and peak process memory, work, outcomes, proof lengths
and deterministic digests. Raw inputs must regenerate by case name.
These observations include instrumentation overhead and have no
performance threshold. Repeat the deterministic comparison to check
stability. Only freeze the reference after independent checks agree.
