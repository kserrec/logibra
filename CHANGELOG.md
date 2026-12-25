# Term Logibra changelog

## Unreleased

- Optionally require a [saved build fingerprint](docs/projects.md#checking-a-saved-fingerprint)
  when asking a project question, exporting its evidence or replaying
  the record. Project export also accepts a work limit. The version 1
  evidence format is unchanged.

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
