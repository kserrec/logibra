# Step 44.3c · Term Logibra integration and stress repeat

[Protocol](reintegration-protocol.md) · [Report](reintegration/report.json)
· [Checks](../../LOG.md#step-443c) · [Earlier run](integration.md)

The [two builds](reintegration/builds.json) compare the fixed reference
`c409677` with the immediate parent `a35c6dc`. They have the same
release inputs. Neither the [editor index](editor-recheck.md) nor
the [UTF-8 shortcut](utf8.md) qualified. The comparison tests
repeatability, including previous adverse cases. Differences in
elapsed times between these builds cannot demonstrate an optimization.

## Historical controls

Both exports ran the [recorded aliases and five suites](reintegration/recorded.json).
The 192 completed and 288 refused planner pairs, 1,017 model
comparisons, operation, command and engine checks matched 44.3.
So did the 53 frozen replays per build, compiler and project
identities, command exits, engine stream and 29 cumulative controls.

The [native client](reintegration/native.jsonl) matched the two
mode-specific plans and the exact 354,635-byte record stream across
all four combinations of build and replay mode. All ten cases kept
their status, work and proof identity. The table shows medians of
seven launch medians in milliseconds. The last column counts pairs
with lower indexed time on the parent.

| Database case | Reference indexed / direct | Parent indexed / direct | Lower |
|---|---:|---:|---:|
| Chain | 8.90 / 14.53 | 9.14 / 13.97 | 7 |
| Diamond | 7.88 / 13.36 | 7.95 / 13.43 | 6 |
| Cycle | 16.34 / 25.42 | 16.49 / 25.05 | 6 |
| Pairs | 3.90 / 4.59 | 4.47 / 4.53 | 3 |
| Chain at one unit | 0.0029 / 0.0012 | 0.0029 / 0.0031 | 4 |

The first three cases support retaining the existing indexed replay.
Pairs exercises the same algorithm on both sides. The one-unit
refusal takes microseconds. Neither control supports a speed claim.
The historical seven-pair timer does not qualify a new implementation
under the [nine-pair rule](README.md).

The [reference](reintegration/original/scale.json) and
[parent](reintegration/reviewed/scale.json) live scale grids matched
the historical outcomes, work and complete record sizes on all three
observations per cell. Each had 60 complete, four partial and ten
refused native cases. The four partial results exhausted 8,000,000
units. People at 64 checked 22 entries and left 42 unchecked. At
128 it checked six and left 122. Conflict at 128 checked 99 and
left 29. At 256 it checked 50 and left 206.

The supplementary native probe repeated all 74 scale inputs and
both earlier 30-case series. Two tiny pairs share identical requests,
giving 132 distinct historical requests. All 134 answers or refusals
matched 44.3 including the saved proof digests. For the 124 results
with records, each build replayed the other build's evidence against
the expected request. This includes the four checked prefixes.
No conclusion follows about the unchecked suffixes.

| Parent observation | Wall ms | CPU ms | Allocated bytes | Live words | Peak KiB |
|---|---:|---:|---:|---:|---:|
| Path 8 | 82.26 | 81.38 | 38,569,152 | 19,966 | 9,608 |
| Path 16, refused | 27.45 | 27.48 | 15,081,584 | 14,404 | 8,968 |
| People 64, partial | 1,147.18 | 1,146.42 | 328,880,272 | 52,942 | 11,908 |
| Conflict 256, partial | 439.00 | 436.26 | 203,055,536 | 314,194 | 25,268 |

These are single observations from request construction through
checking, serialization and replay, or through refusal. They exclude
process launch, JSON input decoding and final collection. The probe
holds the answer across collection. Allocated bytes are cumulative.

## Persistent clients

Each build completed [7,750 exchanges](reintegration/stress.jsonl).
The engine handled 3,000 parses, 750 timeouts and 250 interrupts.
The REPL handled 3,000 successful controls, 500 rejected edits and
250 interrupts. In each client 125 interrupts went to the supervisor
and 125 to its process group. The schedule continued across rate
changes. After each stop the next control succeeded. Both reply
transcripts matched 44.3 byte for byte. All 48 descriptor samples
contained just standard input, output and error. No child remained
after a control. After TERM, HUP or KILL of the supervisor the driver
observed EOF in all six blocked replay cases and collected each
worker with status SIGKILL.

| Build and client | 100/s | 400/s | Unpaced | CPU seconds | Peak KiB |
|---|---:|---:|---:|---:|---:|
| Reference engine | 100.1 | 358.4 | 436.3 | 6.44 | 9,172 |
| Parent engine | 100.1 | 328.4 | 375.3 | 6.67 | 9,272 |
| Reference REPL | 100.0 | 319.1 | 283.0 | 8.81 | 20,616 |
| Parent REPL | 100.0 | 273.5 | 287.0 | 9.44 | 20,688 |

Rates count successful controls per elapsed second including the
interleaved stops, one outstanding request at a time. Both clients
sustained 100/s. Neither sustained 400/s during that block. Peak
memory covers the parent, and CPU includes waited children through
control 3,000. Finite observations cannot bound future memory or
guarantee a throughput level.

## History and evidence costs

All 376 [earlier histories](reintegration/histories.jsonl) matched their
saved rows exactly. These cover 6,528 observations from 42.1, including
all 256 payment masks and both versions, plus the 640 observations
added in 44.3. Each build recovered from the history cancellation.
The client compared full outputs, checked predicted derivations and
written source occurrences, and replayed the reference records with
the corresponding requests on the parent.

| Parent median, ms per operation | Fresh | Cached | Evidence | Replay |
|---|---:|---:|---:|---:|
| Dispute | 0.542 | 0.080 | 0.863 | 0.780 |
| Diamond | 3.600 | 1.172 | 7.264 | 4.102 |

Each median uses nine launches. Timings include periods of concurrent
work. Caching an answer still leaves substantial work to produce and
check a record. All six 1,024-step heap runs started at 19,066 live
words, peaked at 21,373 sampled words and ended at 19,126. The
sampled process high-water marks reached 9,744–9,964 KiB.

## Fresh checks

The [fresh recording](reintegration/fresh.jsonl) uses two new seeds,
separate from the earlier mixed and holdout inputs. All 60 new native
requests completed on both exports. They covered ten families three
times per seed and added 60 distinct requests to the earlier 132.
Work ranged from 4,224 to 2,296,936 units and record sizes from
1,385 to 113,129 bytes. All records replayed on the other build.
These deliberately small cases test repeatability. Distinct request
bytes can result from a changed comment or name alone.

The 80 graph histories added 640 observations, with no repeated
request digest among the combined 456 histories. Of the 640 queried
states, 622 had support alone and 18 had neither sign. This skew
limits what the fresh histories alone establish about conflicts.
The historical payments separately cover both signs and opposition.

Each export also replayed the previous editor transcript and two
seeded variants, with 578 responses per session. Both servers
agreed on complete frames, UTF-16 locations, rejected updates,
invalidation and reopening. In each of three engine sessions the
valid Unicode source compiled, the malformed source returned the
predicted lexical error and the following parse succeeded. These
checks exercise the unchanged executables. Neither private experiment
was run again.

## Live alternatives

[Live results](reintegration/live.jsonl) and separate runs with
a 768 MiB limit inherited by all subprocesses reproduced all twelve
original comparisons on each export. The [capped reference](reintegration/limited-original),
[capped parent](reintegration/limited-reviewed) and
[capped extended studies](reintegration/limited-extended) remain
separate. Both extended runs on the parent passed the 20 stronger
baselines and six explanation checks. They used the historical
query-plan supplement for order and identity. The separate
[payment comparison](reintegration/reviewed/dispute_summary.json)
matched both 256-mask populations. Four masks changed their state.
Twelve kept the state but changed reasons. A checked derivation
alone still does not establish every sufficient reason or withdrawal.

| Policy set | Edits | Violations | Python ms | Z3 ms | Logibra ms | ZEN ms |
|---|---:|---:|---:|---:|---:|---:|
| Original | 38 | 17 | 0.31 | 8.43 | 14.19 | 29.55 |
| Historical holdout | 24 | 20 | 0.96 | 10.52 | 35.44 | 80.55 |
| Original, capped repeat | 38 | 17 | 0.33 | 15.31 | 30.69 | 128.95 |
| Historical holdout, capped repeat | 24 | 20 | 1.09 | 16.49 | 57.33 | 231.96 |

Each of these four methods detected all violations on the
[restricted domain](../compare/protocol.md) in both runs. Hypothesis
found 12 and 16, and examples found seven and eleven. Remaining
bounded attempts were inconclusive. Times are median search costs
across edits, including native batch launch for Logibra and excluding
translation, loading, oracle generation and witness validation.
The capped studies overlapped other drivers. The difference in
timings cannot be attributed to the cap. These observations give
no reason to prefer Logibra for detection alone. They do not measure
demand for independent evidence.

All 45 Z3 scale observations per export completed. In both grids
SQLite completed 69 observations and timed out on the three dense
256-node runs. Its dense 128-node runs all completed in 6.61–8.00 s.
All six [isolated repeats](reintegration/repeat.jsonl) completed
in 5.87–6.81 s, including three queries per child. I expected
less headroom below 12 s based on 44.3. The previous three timeouts
at 128 remain valid observations from that run. The new runs
do not isolate the cause. Each timeout is an operational stop.

## Decision

Proceed to final confirmation with the release implementation and
unchanged limits. No unexplained answer, evidence or recovery
difference remains in this comparison. Keep the final seed,
installation checks, long gates and independent phase review for
44.4. No private change earned integration here.

## Reproduction

The archived run uses the two revisions in the [protocol](reintegration-protocol.md).
To check the committed evidence and reconstruct the report offline from
the repository root, use Python 3.12.

```sh
python3 -IB bench/performance/test_reintegration.py
python3 -IB bench/performance/reintegration_report.py bench/performance/reintegration | cmp - bench/performance/reintegration/report.json
```

A new run requires Linux with procfs and GNU time, the locked OCaml
4.14.5 switch, project test tools, Racket with Datalog, lp_solve,
Python 3.12 and uv. Installation of the four existing benchmark
packages may need network access. The stress harness sends signals
to the private clients it starts. Its session and process group are
separate from the invoking shell. The following Bash commands retain
the exports, logs, raw results, metadata and assembled report under
a new temporary directory.

```bash
set -e
dir=$(mktemp -d)
uv venv --no-config --no-cache --python 3.12 "$dir/venv"
uv pip install --no-config --no-cache --python "$dir/venv/bin/python" --only-binary :all: -r bench/compare/requirements.txt
driver=bench/performance/reintegration.py
for study in build recorded grids native stress; do
  opam exec -- python3 -IB "$driver" "$study" "$dir"
done
pids=()
for study in live histories limited-original limited-reviewed limited-extended; do
  opam exec -- python3 -IB "$driver" "$study" "$dir" > "$dir/$study.log" 2>&1 &
  pids+=("$!")
done
study_exit=0
for pid in "${pids[@]}"; do wait "$pid" || study_exit=1; done
test "$study_exit" = 0
opam exec -- python3 -IB "$driver" fresh "$dir"
opam exec -- python3 -IB "$driver" repeat "$dir"
python3 -IB bench/performance/reintegration_report.py --assemble "$dir" > "$dir/report.json"
```

[The collector](reintegration.py) runs the original build, recorded,
native, history, stress, memory-capped and SQLite checks with the
new revision pair. The two live grids run before the remaining live
studies. The [reader](reintegration_report.py) assembles their logs
in the old reader's expected order. The stage files under
[meta](reintegration/meta) record the actual execution windows.
[Additional cases](reintegration_new.py) use the same engine, editor
server, history client and native cell probe as the earlier work.

The archive digest binds the stored files. The offline checks validate
the request schedule, deterministic fields and observations. Most
large proofs are represented by sizes and digests. Checking the full
bytes and replaying them against the intended requests happens during
collection. Both builds use the same checker implementation. A matching
report cannot independently attest that the collection took place.
