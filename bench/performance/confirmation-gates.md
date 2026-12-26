# Step 44.4 · Term Logibra final correctness gates

Freeze before the run. Use [the Phase 43 gate procedure](phase43-gates.md)
and its unchanged [runner](phase43_gates.py) on committed parent
95174647066c9b2298f8c5e928934a9088f8fac4. Only the Git revision
changes. Require identical release inputs, oracle, mass differential,
JavaScript reference and maintained test sources to the last long run.
Retain the built-in oracle seed 20260704 and differential seed 431143
to compare every final group and coverage count including exclusions.
The new holdout and confirmation seeds are reserved for the final
comparison, separate from these regression gates.

Use two clean Git exports with the locked OCaml 4.14.5 switch.
Allow 600 seconds to build, 3,600 for the clean Dune test suite at
one job and 7,200 per long check. Run the three in parallel. Expect
the maintained suite totals, seven successful oracle groups with
20,000 iterations apiece and all 18 mass groups covering 884,000
generated cases. Keep the original exceptions and sampled or
capped cases explicit. Require zero failed groups, successful exits
and the same seeded output apart from times. Preserve failures
and investigate any difference. Other correctness and installation
checks may overlap. Run the timed final profile only after the gates
and other heavy jobs finish. No release, publication or remote CI.
