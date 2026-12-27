# Term Logibra · Which explanations survive a policy change?

Step 45.12 · [Registration](reasons-protocol.md) · [Readings](reason_run/records.jsonl)
· [Scores](reason_run/summary.json) · [Environment](reason_run/environment.json)

**Keep every applicable rule with its binding and reconstruct the
alternatives.** Following every final Logibra proof through its cited
parents missed eight of 24 changes to reasons alone in the development
reviews. The full record recovered all 24. Indexed Python and ZEN hits
with the same host calculation did too. For these cases the extra
Logibra proof detail supplied no unique coverage benefit.

## An approval route disappeared

Consider [replenishment order 21](reason_run/records.jsonl#L1707-L1708)
on July 1 at 5,000 cents. The supplier was listed. A buyer had delegated
authority, and a standing mandate was also present. The signed request,
budget and other background facts were fixed. The order still qualified
after the edit, with no objection. The cited proof used delegated
authority both times.

| Minimal variable reports | Before | After |
|---|---|---|
| Listed supplier and delegated buyer | Sufficient | Sufficient |
| Listed supplier and standing mandate | Sufficient | Insufficient |

In [the second development pair](challenge_run/review/inputs.jsonl#L2)
PR05 moved from `hits1` row 27 to row 54, counting from zero. Its upper
bound changed from below 7,501 cents to below 5,000. Exactly 5,000
now fails. [MA09](policies/changes.csv#L4) still grants delegation and
[PR06](policies/2025-01/procurement.csv#L7) accepts it. Both routes
formerly supplied purchase authority to [PR08](policies/2025-01/procurement.csv#L9).
[PR11](policies/2025-01/procurement.csv#L12) still receives purchase,
funding and restock support. A reader following only the cited parent
of PR08 never sees the lost mandate. Whether that loss was intended is
a separate policy question.

## How many reasons were recovered?

One reason is an inclusion-minimal set of present variable report IDs
sufficient for one sign, holding context fixed. There can be several
reasons of different sizes. Count each once per input and sign. The
columns below count reasons, including on contested decisions. The
applications column counts fired instances per method across the whole
policy or the delegation edges, including ones that add no new fact.

| Population | Applications | Expected reasons | One proof per present sign | All Logibra roots via cited parents | All applications, each available method |
|---|---:|---:|---:|---:|---:|
| 1,536 versioned public orders | 3,112 | 1,744 | 1,296 | 1,704 | 1,744 |
| 384 versioned development reviews | 3,218 | 528 | 408 | 508 | 528 |
| 256 versioned activation controls | 2,265 | 352 | 268 | 340 | 352 |
| 27 graphs completed by all four methods | 221 | 541 | 256 | 370 | 541 |
| All 35 graphs for Python, SQLite and Prolog | 799 | 1,045 | 760 | Unavailable on eight | 1,045 |

The last row includes the preceding 27. Logibra reached its work limit
on eight graphs. No signs or reasons were assigned to those stops.
The original dispatch version is counted once here and used in both
edit comparisons below. The two activation controls remain outside
the development review denominator.

| Population | Support reasons | Missed via cited parents | Opposition reasons | Missed via cited parents |
|---|---:|---:|---:|---:|
| Dispatch | 208 | 40 | 1,536 | 0 |
| Development | 144 | 20 | 384 | 0 |
| Activation controls | 96 | 12 | 256 | 0 |
| Common graphs | 283 | 114 | 258 | 57 |

Every recovered witness in these records was sufficient and minimal.
All readings distinguished presence and absence correctly on completed
records. A single witness can be sufficient yet contain redundant
reports in general. The [tests](test_reasons.py) include that case.
The [scores](reason_run/summary.json) separate nonminimal extras,
invalid sets, missed reasons and incorrect presence for each sign.

## Does the omission hide a change?

Count a change here only if both signs keep their prior presence but
at least one family of minimal reasons changes. This breakdown by
witness choice is descriptive. The choice of a first proof matters.

| Comparison | Orders | Actual changes of reasons alone | First host witness | First native proof | All native roots via citations | Full reconstruction |
|---|---:|---:|---:|---:|---:|---:|
| Original to director | 512 | 24 | 8 | 24 | 24 | 24 |
| Original to bypass | 512 | 24 | 24 | 24 | 24 | 24 |
| Three development pairs | 192 | 24 | 12 | 12 | 16 | 24 |
| Two activation controls | 128 | 20 | 20 | 12 | 12 | 20 |

There were no false alarms for this comparison. Each public edit also
changed eight states and two permissions. A fortunate witness choice
can reveal a particular edit while omitting another sufficient route.
No first-proof strategy here reliably detected every change.

## Reading the source

The [public rule brief](zen-controls.md#dispatch) maps D01 and D02 to
`hits1` rows 0 and 1. D03, D04 and D05 are `hits2` rows 0, 1 and 2.
Only the bypass adds D06 at `hits2` row 3. The records identify every
fired row and each unmet condition on every upstream blocked row.
For a missing intermediate, follow its producers as well.

| Example and exact recording | What fired and what was missing |
|---|---|
| Dispute, [original](zen_run/original.json) [95](reason_run/records.jsonl#L286) | D01 Current and D02 Waiver each supplied credit to D03. D04 Hold opposed dispatch. D05 lacked Adverse. Both signs held. |
| Absence, [director](zen_run/director.json) [7](reason_run/records.jsonl#L23) | D01 lacked Current. D02 lacked Waiver and Director. D03 lacked credit. D04 lacked Hold and D05 lacked Adverse. Neither sign held. |
| Unintended permission, [original to bypass](zen_run/bypass.json) [263](reason_run/records.jsonl#L790-L792) | D01 and D02 lacked Current and Waiver respectively. D03 lacked credit. D04 and D05 lacked Hold and Adverse. The new D06 accepted sale, stock, insurance and promotion without credit. |
| Reasons alone, [original to director](zen_run/director.json) [31](reason_run/records.jsonl#L94-L95) | D01 and D03 fired in both. D02 lost its waiver route for lack of Director. D04 and D05 lacked Hold and Adverse. Dispatch stayed permitted. |

On 31, one Logibra parent led to Waiver in the original. The first
host witness used Current. The complete sets before and after were
`{15, 23}` and `{15}` under the [mask convention](dispatch.md#how-to-read-an-answer).
Renaming D02 to WaiverRoute in a copy of the indexed source preserved
the reasons on all 512 masks. This checks a label change in the reader.
It grants no permission to substitute records across source revisions.

## Shared prerequisites, duplicates and cycles

* On [development dispatch 63](reason_run/records.jsonl#L1919-L1920),
  [Shipping SH13](policies/2025-01/shipping.csv#L14) and
  [Management MA13](policies/2025-01/management.csv#L14) both used
  payment support despite opposition. In 44 of 384 development
  inputs and 160 of 256 controls an upstream signed key had firing
  consumers in multiple departments.
* In [duplicates-4](reason_run/records.jsonl#L2179), four positive
  reports at (0,0) individually sufficed at (0,2). One downstream
  parent retained only the last occurrence. The four objections at
  (0,1) likewise gave four separate reasons at (0,2). By contrast
  [two merging paths](reason_run/records.jsonl#L2183) from a single
  report gave one positive reason at (0,3).
* The [started two-name ring](reason_run/records.jsonl#L2177) had
  two applications and the same singleton reason at both destinations.
  Returning to the start supplied no independent reason. Every empty
  ring stayed empty. With fixed edges each blocked signed transfer
  lacks the corresponding signed authority at the sending holder.

## Method and limits

The [policy reader](reason_tables.py) checks the actual hits against a
source scan. It reads Logibra rule numbers, bindings and signed parent
keys from the restored proof bytes. The [graph reader](reason_graphs.py)
uses the saved edge applications. For native citations it follows the
recorded IDs, taking one parent per required condition as specified in
[named support](../../docs/support.md#rules-in-support-mode). Other
records get a host witness from the first available producer in rounds.
A list of fired rules alone does not enumerate combinations of parents.

[Common reconstruction](reasons.py) starts from written occurrences.
It unions report masks across conjuncts and collects alternatives from
all producers of each key. A strict superset can be discarded safely
because adding any further requirements by union preserves inclusion.
Apply rules again whenever a family changes, even when the key already
existed. Each new set has a finite derivation. There are finitely many
masks and each change expands the collection of sufficient supersets.
No rule can start a cycle from nothing.

[Grading](grade_reasons.py) uses the independent [dispatch subsets](fixtures/dispatch.jsonl),
[development answers](challenge_run/answers.jsonl) and
[separate controls](challenge_run/controls/answers.jsonl).
For graphs the [matrix reference](graph_reference.py) runs on each
report alone. A transfer preserves the issuer and sign and has one
variable premise. Every possible proof therefore traces to one
sufficient start. This shortcut would fail for a rule requiring two
variable premises. For general policies the number of minimal sets can
grow exponentially. Exhaustion withholds a complete result.

The 2,211 [records](reason_run/records.jsonl) use support then opposition.
`one`, `cited` and `full` contain lists of masks. An empty list denotes no
reason and `[0]` denotes a reason needing only fixed context. Graph bits
index the ordered report occurrences in [the inputs](graph-inputs.jsonl).
Use exact integers for up to 65 bits. On completed graphs omitted pairs
have empty families. The new offline pass took 3.545 s summed across
41 extraction timers and wrote 1,434,911 bytes. It excludes earlier
engine execution, replay and reference grading. It makes no claim about
end-to-end review time, final comparisons or customer value.

## Reproduction

Design `a2ce139`, extraction `cd9cc9d`, sealed readings `4cb3295`.
From the repository root the following verifies the input recordings,
reconstructs and compares all readings and scores byte for byte and
runs the controls. No new engine installation is needed.

```bash
opam exec -- dune build @bench/northstar/reasons --sandbox=copy --force
```

For a separate offline extraction and grade, use a fresh directory.

```bash
out=$(mktemp -d)
cd bench/northstar
python3 -ESB collect_reasons.py "$out/run"
python3 -ESB grade_reasons.py "$out/run" > "$out/summary.json"
printf '%s\n' "$out"
```
