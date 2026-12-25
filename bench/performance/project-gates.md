# Phase 42 review · Release controls

Frozen at `895224b170570e30eeda90e4afb2ddf74f2c312f`.
Follow the [measurement rules](README.md) and keep all runs local.
Check the cumulative release inputs against 39.1. On a clean parent
export build the maintained oracle and differential executables.
Run the former at 20,000 (default seed 20260704) and the latter
against the frozen JavaScript with `-mass -seed 420423`. Expect seven
oracle groups and zero unexplained differences under the established
exceptions. Allow 7,200 seconds per long gate. Run the maintained
suite and offline performance checks. Keep adverse outcomes and
diagnose before changes. Do not time trials alongside long gates.
Require a separate Phase 42 review before closing. The project
measurements and holdout have their own protocol.
