# Step 42.3 · Preparing a project and checking its answer

Freeze before the trial at `895224b170570e30eeda90e4afb2ddf74f2c312f`.
Apply [phase gates](project-gates.md) and the [40.1 controls](README.md).
Use temporary locked Linux release exports of 39.1 and the parent,
a private prototype and separate traced builds of parent and prototype.
Require matching release inputs. Retain every compiler ID. Reject
old pins in private builds. No changes to release inputs, previous
experiments, public APIs or work allowances.

## Prediction

The graph walker tracks normalized paths. Expect one manifest read,
one read and header parse per reachable file despite a diamond, and
one read per declared data file. Data contributes bytes to the build
identity. Import into an embedding is a separate operation. Do not
infer a data parse from a project build.

Link validation and the first question both compile the full linked
program. Treat a second identical full-program compilation as sufficient
duplication to prototype. Transfer only the immutable compiled program
from link validation to that snapshot's question. Never share a plan,
work budget, checked answer, reader or filesystem cache. Preserve the
full charge before ground preparation. Rebuild extensions normally.
Keep the checker's reconstruction from the external request separate.
Expect fewer compilations and lower allocations but extra retained
memory. Reject any difference in results, work, provenance, failure
order or replay. Strict v1 separately forbids a changed project ID.

## Jobs and controls

Use People imported directly and via Members. Members derives Member
from Reader. One object, Ada, is a Reader, with 0, 16 or 64 additional
Staff facts. Predict yes. From the middle size move the root, normalize
the manifest paths, edit the shared source to remove Reader (open),
move a Unicode comment, swap declarations or change only data. Require
root and equivalent manifest spellings to preserve fingerprints.
Changing data or replacing CSV with JSON changes the fingerprint alone.
Edits to reachable contents change logical source identity too.
Independently frame every fingerprint, check location spans in the wire
and bind evidence to the supplied files and question. Check missing
manifest, dependency and data, duplicate normalized paths, overlap,
invalid names before missing data, reordered inputs, one shared file
changed in place, recovery and old snapshots. Exercise 65,536 manifest
bytes and 1,048,576 data bytes at and above the boundary, adjacent
work cutoffs, short allowances and wrong requests.

Use the maintained roster client with the installed engine, tagged
1.0.0 engine, fresh builds and prototype. Compare generated CSV and
JSON pairs for 2, 16 and 64 people. Alternate flags and include a link
from the first to the second. Require the same expansion, proof and
answer and distinct snapshot IDs and field locations. Check edited
data, stale proofs, malformed inputs, byte ceilings and recovery.
Expect one base compilation and one compilation of the expanded
program. Never skip validation of generated facts.

Trace read lengths, module parses, linked claims, rule field parses,
full runtime compilations (including their exact input identities)
and CSV/JSON decodes. Count successful returned bytes, not physical
storage traffic. Exclude instrumentation from all timings.

## Phase review

Recheck the complete 42.1 history requests and responses at 39.1 and
the parent, and verify the 42.2 archive against its model. Repeat the
40.1 grid and 41.1 signed controls including partial coverage and
refusal. Run the 53 frozen records and process controls. Derive the
Phase 42 holdout per README with this parent. Shuffle declarations
and vary extra facts in eight unseen diamonds, cycling Reader positive,
absent, negative and both. Use an explicit Reader question for the
four expected outcomes yes, open, no and conflict. Add eight new seeds
for the five 42.1 graph histories. Do not tune on the holdout.

## Measurement

After the gates, run two series of nine alternating fresh pairs per
timed case with reversed initial order. Compare 39.1 to parent for
calibration and parent to prototype. Measure the three sizes, edited,
relocated, data-only and JSON projects, and both 16-person imports.
Warm each stage once. Use eight calls per stage, two for 64 extra
facts. For projects separate build, snapshot ask and full build plus
ask plus evidence check, as in project-ask before rendering. For
imports separate base compilation, batch load and full compile, load,
ask and evidence generation. Record peak RSS, live words, wall time,
CPU, allocation, work, record size and verdict. The primary target is
full project wall time. Apply ground_report.decision with the 5%
floor, 10% noise veto, 8/9 direction and both orders. Require a
confirmed primary gain and no material regressions, including retained
memory. Preserve inconclusive and adverse results. No timing claim for
startup, cold storage or other machines. Limit builds to 600 s per
invocation and measured children to 12 s and 768 MiB. Allow 900 s
per recorded series. Keep failed attempts.
