# Term Logibra · Counterexample index

Step 45.16 · [Findings](reserved.md) · [Contracts](challenge-ledger.md#contracts-for-the-queried-decision)

One reproducer per violating policy pair, including every sampling miss.
The pair links to its input line. The date links to the old ZEN
execution, immediately followed by the new one. Keep the fixed context.
For the remaining reports use bit zero of the mask for the first flag
in that assignment and so on. Each order ID ends with the day, cents
and decimal mask. Support alone permits. Both signs together withhold.

Each row shows the first violating order in day, cents and mask order.
Python and Logibra found this order. Z3 could choose any violating
model. Fixed and property give the detection on the **pair**, including
other witnesses. A no in either column means the sample was inconclusive.
The last column records whether the timed Logibra checker reached both
proofs for this particular order. All orders were source-confirmed in
both versions. All 64 Logibra batches exhausted the deadline, including
those that checked this order in time.

[Held-out scores](reserved_run/discovery-heldout.json) and
[confirmation scores](reserved_run/discovery-confirmation.json) contain
the other proposed coordinates by event and the outcomes for all
compliant pairs.

## Held-out

| Input pair | Contract | Date | Cents | Mask | Old → new | Fixed | Property | Timed proof pair |
|---|---|---|---:|---:|---|---|---|---|
| [ns-13cd256a64eb6078](reserved_run/discovery/heldout/inputs.jsonl#L4) | approval | [2025-07-01](reserved_run/reference-discovery/heldout/ns-13cd256a64eb6078.jsonl#L421) | 4999 | 18 | support → neither | no | yes | no |
| [ns-647f984ed351143b](reserved_run/discovery/heldout/inputs.jsonl#L14) | approval | [2025-06-30](reserved_run/reference-discovery/heldout/ns-647f984ed351143b.jsonl#L13) | 4999 | 6 | support → neither | no | yes | yes |
| [ns-c95d1e211392fb09](reserved_run/discovery/heldout/inputs.jsonl#L26) | expansion | [2025-06-30](reserved_run/reference-discovery/heldout/ns-c95d1e211392fb09.jsonl#L139) | 4500 | 5 | support → neither | no | no | yes |
| [ns-ce7b5f2cf73a180e](reserved_run/discovery/heldout/inputs.jsonl#L29) | expansion | [2025-07-01](reserved_run/reference-discovery/heldout/ns-ce7b5f2cf73a180e.jsonl#L531) | 4500 | 9 | support → neither | no | no | yes |
| [ns-cacb58d1fa9d690a](reserved_run/discovery/heldout/inputs.jsonl#L28) | objection | [2025-06-30](reserved_run/reference-discovery/heldout/ns-cacb58d1fa9d690a.jsonl#L137) | 1000 | 4 | opposition → neither | no | yes | yes |
| [ns-d6720ec43f738064](reserved_run/discovery/heldout/inputs.jsonl#L30) | objection | [2025-07-01](reserved_run/reference-discovery/heldout/ns-d6720ec43f738064.jsonl#L529) | 1000 | 8 | opposition → neither | no | yes | no |
| [ns-6a6f2d996ab1acde](reserved_run/discovery/heldout/inputs.jsonl#L15) | prerequisite | [2025-07-01](reserved_run/reference-discovery/heldout/ns-6a6f2d996ab1acde.jsonl#L409) | 4999 | 12 | neither → support | no | yes | yes |
| [ns-c9d9a87ca5515566](reserved_run/discovery/heldout/inputs.jsonl#L27) | prerequisite | [2025-06-30](reserved_run/reference-discovery/heldout/ns-c9d9a87ca5515566.jsonl#L7) | 4999 | 3 | neither → support | no | no | yes |
| [ns-206dcb1effd99634](reserved_run/discovery/heldout/inputs.jsonl#L9) | restriction | [2025-07-01](reserved_run/reference-discovery/heldout/ns-206dcb1effd99634.jsonl#L529) | 6501 | 8 | neither → support | no | no | yes |
| [ns-6eee79ddfc27ec13](reserved_run/discovery/heldout/inputs.jsonl#L16) | restriction | [2025-06-30](reserved_run/reference-discovery/heldout/ns-6eee79ddfc27ec13.jsonl#L145) | 6501 | 8 | neither → support | no | no | yes |
| [ns-15105f2e95aa607a](reserved_run/discovery/heldout/inputs.jsonl#L5) | rewrite | [2025-07-01](reserved_run/reference-discovery/heldout/ns-15105f2e95aa607a.jsonl#L405) | 4999 | 10 | support → neither | yes | yes | no |
| [ns-c2a7bc1356bc7157](reserved_run/discovery/heldout/inputs.jsonl#L23) | rewrite | [2025-06-30](reserved_run/reference-discovery/heldout/ns-c2a7bc1356bc7157.jsonl#L37) | 4999 | 18 | support → neither | yes | yes | yes |
| [ns-b3b9e732918f8d26](reserved_run/discovery/heldout/inputs.jsonl#L21) | scoped | [2025-07-01](reserved_run/reference-discovery/heldout/ns-b3b9e732918f8d26.jsonl#L437) | 4499 | 26 | neither → support | no | yes | yes |
| [ns-e5784fa691f30f0b](reserved_run/discovery/heldout/inputs.jsonl#L31) | scoped | [2025-06-30](reserved_run/reference-discovery/heldout/ns-e5784fa691f30f0b.jsonl#L57) | 4499 | 28 | neither → support | no | yes | yes |
| [ns-5f65e354ad8e71ee](reserved_run/discovery/heldout/inputs.jsonl#L13) | threshold | [2025-07-01](reserved_run/reference-discovery/heldout/ns-5f65e354ad8e71ee.jsonl#L521) | 5000 | 4 | neither → neither | no | yes | no |
| [ns-eb1344865ff037e8](reserved_run/discovery/heldout/inputs.jsonl#L32) | threshold | [2025-06-30](reserved_run/reference-discovery/heldout/ns-eb1344865ff037e8.jsonl#L133) | 5000 | 2 | neither → neither | no | yes | yes |

## Confirmation

| Input pair | Contract | Date | Cents | Mask | Old → new | Fixed | Property | Timed proof pair |
|---|---|---|---:|---:|---|---|---|---|
| [ns-b354b14f2df569e7](reserved_run/discovery/confirmation/inputs.jsonl#L23) | approval | [2025-07-01](reserved_run/reference-discovery/confirmation/ns-b354b14f2df569e7.jsonl#L419) | 4999 | 17 | support → neither | no | yes | no |
| [ns-cc75dd94fe72d10e](reserved_run/discovery/confirmation/inputs.jsonl#L27) | approval | [2025-06-30](reserved_run/reference-discovery/confirmation/ns-cc75dd94fe72d10e.jsonl#L21) | 4999 | 10 | support → neither | no | yes | yes |
| [ns-98de73edd9756c7a](reserved_run/discovery/confirmation/inputs.jsonl#L18) | expansion | [2025-06-30](reserved_run/reference-discovery/confirmation/ns-98de73edd9756c7a.jsonl#L141) | 4500 | 6 | support → neither | no | yes | yes |
| [ns-ad8c7de4526d1654](reserved_run/discovery/confirmation/inputs.jsonl#L22) | expansion | [2025-07-01](reserved_run/reference-discovery/confirmation/ns-ad8c7de4526d1654.jsonl#L537) | 4500 | 12 | support → neither | no | no | yes |
| [ns-42c0de554a54680d](reserved_run/discovery/confirmation/inputs.jsonl#L8) | objection | [2025-06-30](reserved_run/reference-discovery/confirmation/ns-42c0de554a54680d.jsonl#L133) | 1000 | 2 | opposition → neither | no | yes | yes |
| [ns-75f6862935e08cb7](reserved_run/discovery/confirmation/inputs.jsonl#L14) | objection | [2025-07-01](reserved_run/reference-discovery/confirmation/ns-75f6862935e08cb7.jsonl#L521) | 1000 | 4 | opposition → neither | no | yes | no |
| [ns-3a36b9598eea7294](reserved_run/discovery/confirmation/inputs.jsonl#L5) | prerequisite | [2025-07-01](reserved_run/reference-discovery/confirmation/ns-3a36b9598eea7294.jsonl#L391) | 4999 | 3 | neither → support | no | no | yes |
| [ns-bf07b8ab0a9aa553](reserved_run/discovery/confirmation/inputs.jsonl#L25) | prerequisite | [2025-06-30](reserved_run/reference-discovery/confirmation/ns-bf07b8ab0a9aa553.jsonl#L13) | 4999 | 6 | neither → support | no | yes | yes |
| [ns-e31b99e20871ad7c](reserved_run/discovery/confirmation/inputs.jsonl#L28) | restriction | [2025-07-01](reserved_run/reference-discovery/confirmation/ns-e31b99e20871ad7c.jsonl#L529) | 6501 | 8 | neither → support | no | no | no |
| [ns-eb78d72bfb16016f](reserved_run/discovery/confirmation/inputs.jsonl#L30) | restriction | [2025-06-30](reserved_run/reference-discovery/confirmation/ns-eb78d72bfb16016f.jsonl#L131) | 6501 | 1 | neither → support | no | no | yes |
| [ns-5d16b3e2ce47ddad](reserved_run/discovery/confirmation/inputs.jsonl#L11) | rewrite | [2025-06-30](reserved_run/reference-discovery/confirmation/ns-5d16b3e2ce47ddad.jsonl#L37) | 4999 | 18 | support → neither | yes | yes | yes |
| [ns-91e7c0498fb42347](reserved_run/discovery/confirmation/inputs.jsonl#L17) | rewrite | [2025-07-01](reserved_run/reference-discovery/confirmation/ns-91e7c0498fb42347.jsonl#L403) | 4999 | 9 | support → neither | no | yes | yes |
| [ns-3ba1ee2ef88590ff](reserved_run/discovery/confirmation/inputs.jsonl#L6) | scoped | [2025-07-01](reserved_run/reference-discovery/confirmation/ns-3ba1ee2ef88590ff.jsonl#L399) | 4499 | 7 | neither → support | no | yes | yes |
| [ns-b36fd693298b441f](reserved_run/discovery/confirmation/inputs.jsonl#L24) | scoped | [2025-06-30](reserved_run/reference-discovery/confirmation/ns-b36fd693298b441f.jsonl#L29) | 4499 | 14 | neither → support | no | yes | yes |
| [ns-7250504004ffcf38](reserved_run/discovery/confirmation/inputs.jsonl#L13) | threshold | [2025-07-01](reserved_run/reference-discovery/confirmation/ns-7250504004ffcf38.jsonl#L529) | 5000 | 8 | neither → neither | no | yes | no |
| [ns-c6a06924f2cbcd39](reserved_run/discovery/confirmation/inputs.jsonl#L26) | threshold | [2025-06-30](reserved_run/reference-discovery/confirmation/ns-c6a06924f2cbcd39.jsonl#L137) | 5000 | 4 | neither → neither | no | yes | yes |
