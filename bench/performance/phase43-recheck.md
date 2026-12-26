# Step 43.11 · Reconfirmation after a checker correction

The [first attempt](phase43/stopped.jsonl) stopped on the 42nd
question after the releases returned identical records. The new
checker looked for source positions 1 and 3. [Ancestry extraction](../../lib/tfl/derive.ml)
keeps only ancestors in source order and assigns new one-based line
numbers. Here the second premise disappears. The two surviving
premises are proof lines 1 and 2. Check the whole extracted proof
in order, including canonical premise texts, numbering and donor
before host in the final parents. Preserve the complete stopped
prefix and its exact error.

Repeat the unchanged [72 questions](phase43-protocol.md), including
the failing one. Require the same bytes throughout the saved prefix.
Before reevaluation also register a second set using the original
seed derivation with ASCII `-reconfirmation-1` appended to the full
parent, yielding 15942706431996143443. Same generator, predictions
and checks. The ordered 72 tuples have SHA-256
`9c36bd3d681e8aaafcf0ddd442171ee0db382aff327506bd7299d1b487fbadc4`.
No overlap with the first set. Repeat both deterministic series on
fresh builds. The second set is a correctness check only. Keep
all original limits, the diagnostic sample on the first set and
the distinction between an incorrect checker and a solver failure.
