# Term Logibra changelog

## 1.1.0

[Download Term Logibra 1.1.0](https://github.com/kserrec/logibra/releases/tag/v1.1.0)
for Ubuntu 24.04 on x86-64. The three commands still run offline without
an OCaml toolchain.

- Optionally require a [saved build fingerprint](docs/projects.md#checking-a-saved-fingerprint)
  when asking a project question, exporting its evidence or replaying
  the record. Use `--expect-fingerprint ID` to reject a different build
  even if its answer and proof are identical. Project evidence export
  also accepts `--max-work N`. See the [command syntax](docs/command-line.md#project-ask).
- Reduced repeated work during proof search and rule validation. In the
  [integration trials](bench/performance/adoption.md), two demanding
  searches used 29–30% less CPU time than the pre-integration build.
  Results on dense graphs and catalogs were [inconclusive](bench/performance/rollout.md).
  These measurements do not predict the speedup for a particular project.

**Upgrading from 1.0.0.** The compiler identity changed. Keep the old
build and any approved fingerprints together. Review the new compiler,
project files, declared data and work limit before approving a new
fingerprint. A mismatch stops the guarded operation with `different_build`.
Never automatically replace the saved value on failure. Existing commands
without this option still work. The version 1 evidence format is unchanged.

## 1.0.0

The [first release](https://github.com/kserrec/logibra/releases/tag/v1.0.0)
includes prebuilt commands for Ubuntu 24.04 on x86-64.

- Write signed classifications, relations and declarations. Ask checked
  ground questions, enumerate names and inspect positive and opposing
  evidence. Use explicit support mode for disputed facts.
- Link modules, run finite named rules including positive recursion,
  and ask entry-scope questions with `tfl project-ask`. Save and replay
  the linked proof against the original source files and question.
- Use typed OCaml operations for scoped references, quantified relations,
  explicit domains, numerical decisions, modal and relevance proofs,
  synthetic profiles and Moss translations. See the [limits](docs/v1.md).
- Run versioned program tests, check snapshots, format files, use the
  language server and embed a local process with typed CSV or JSON input.
- The [inference review](PLAN.md#findings-at-the-review-commit) records
  the relational witness, joint assignment and quantity corrections
  relative to earlier development builds. [Upgrade notes](docs/v1.md#interfaces-and-compatibility)
  cover renamed interfaces and replay. There is no automatic upgrade of
  stored user files.
- The [comparisons](bench/compare/README.md) include incomplete and
  unfavorable results. Performance, evidence size and the scope of
  replay remain constraints on adoption.
