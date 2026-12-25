#!/bin/sh
# Run from the root of the Term Logibra distribution.
set -eu
root=$PWD
work=$(mktemp -d)
trap 'unlink "$work/result" 2>/dev/null || true; rmdir "$work"' EXIT
trial="$root/checks/trial"
native="$root/checks/native"
python3 -ESB bench/trials/run.py --recorded --trial "$trial" --tfl "$(command -v tfl)"
python3 -ESB bench/trials/test_trials.py
python3 -ESB bench/compare/audit.py "$native" "$trial" > "$work/result"
cmp "$work/result" bench/compare/results/audit.json
python3 -ESB bench/compare/test_recordings.py
python3 -ESB bench/compare/verify.py "$native" > "$work/result"
cmp "$work/result" bench/compare/results/summary.json
python3 -ESB bench/compare/test_dispute.py "$native"
python3 -ESB bench/compare/dispute.py --verify "$native" > "$work/result"
cmp "$work/result" bench/compare/results/dispute_summary.json
printf '%s\n' 'Recorded comparisons verified.'
