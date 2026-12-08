# Code and review conventions

What the repository itself records about how code is written, checked and reviewed. Audience: an engineer who is about to open the first change. Every rule below points to the file and line that holds it. What is not recorded is marked Not proven.

## Linters and their settings

`make lint` is the one command that runs them all (`Makefile:138`). It runs, in order:

| Step | Command | Settings |
|---|---|---|
| ruff | `ruff check .` and `ruff format --check .` (`Makefile:139`) | line length 100, rules `E F I B UP N SIM RUF` (`pyproject.toml:30`, `pyproject.toml:48`) |
| shell syntax | `bash -n` on every tracked `*.sh` (`Makefile:140`) | none |
| shellcheck | `shellcheck -x -S warning` (`Makefile:141`) | warnings and above |
| mypy | `mypy` (`Makefile:142`) | `strict = true`, folders listed in `files` (`pyproject.toml:58`) |
| yamllint | `yamllint -c .yamllint docker observability airflow .github` (`Makefile:143`) | line length 140 (`.yamllint:4`) |
| sqlfluff | `sqlfluff lint oltp/migrations`, then `models macros tests` of dbt (`Makefile:144`, `Makefile:145`) | dialect `postgres`, line length 100 (`.sqlfluff:2`, `.sqlfluff:4`) |
| compose | `docker compose --profile '*' config -q` (`Makefile:146`) | none |

`make test` runs `pytest tests/unit` (`Makefile:154`). `make check` runs both and records that this tree passed (`Makefile:157`). [Run one test](tests.md#run-one-test) shows the narrow forms.

## Pre-commit hooks

`make hooks` installs them into `.git` (`Makefile:16`). The hooks run on each commit (`.pre-commit-config.yaml`):

- file hygiene: `trailing-whitespace`, `end-of-file-fixer`, `check-yaml`, `check-json`, `check-added-large-files` with a limit of 1024 KB, `detect-private-key` (`.pre-commit-config.yaml:10` to `.pre-commit-config.yaml:18`);
- `ruff-check` with `--fix` and `ruff-format` (`.pre-commit-config.yaml:22`, `.pre-commit-config.yaml:24`);
- `yamllint` with `.yamllint` (`.pre-commit-config.yaml:28`);
- `gitleaks` (`.pre-commit-config.yaml:33`).

There is no hook for mypy, sqlfluff or tests: they run in `make check` and in CI. Nothing checks the commit message.

## Commit messages

The history uses `<area>: <what was done>`. Counted with `git log --format=%s | cut -d: -f1 | sort | uniq -c`, the most frequent areas are `docs`, `infra`, `handbook`, `lake`, `orchestrate`, `obs`, `ci` and `stream`. Examples from `git log --oneline -20`:

```text
handbook: translations of the handbook's own pages in both directions
handbook: gold catalog page generated from dbt models, exposures and the build schedule
handbook: ten lessons, six deep on cdc, kafka, spark streaming, iceberg and silver, diagrams d19 d20 d21
docs: package 23 documentation audit 2026-12-08, completion plan P09
```

The format is observed in the history. No hook or test enforces it. Not proven as a rule.

## Language

Code, comments, commit messages and the public top-level documents (README, ARCHITECTURE, OPERATIONS, DECISIONS) are in English; observed, not stated in a public file. The handbook is the exception: every page has a Russian and an English version, and the two must match in headings, tables, list items and code blocks (`handbook/languages.toml:1`, [handbook/README.md](../../../handbook/README.md)). The tests `handbook/tests/test_translations.py` and `handbook/tests/test_public_rules.py` check this.

## Data rules

Five invariants hold for every change: a rerun changes nothing, silver equals the source on seven tables, money is a decimal, deletes are soft, and mart dates come from the purchase time. The table with the file and the check for each is in [Change process, Data invariants](../guides/change-process.md#data-invariants-a-change-must-keep). A change that breaks one needs a decision record and the approval of the owner of the data platform.

## Decision records

`DECISIONS.md:3` says one entry per decision that someone might question. The newest record, ADR-026, has five parts: Status, Context, Decision, Alternatives, Consequences (`DECISIONS.md:447`, `DECISIONS.md:450`, `DECISIONS.md:455`, `DECISIONS.md:464`, `DECISIONS.md:468`). Older records are shorter: of 25, 22 have Context and 7 have Alternatives; the status is in the table at the top. No file states a required template: Not proven as a rule. A note on an older row says when a record replaces part of it. A change to a contract always needs one (`contracts/README.md:3`). When to write one: [Change process](../guides/change-process.md), step 3.

## Pinned versions

Every image compose takes from a registry and every base image in a `FROM` is `name:tag@sha256:<digest>`; the `lakehouse/*` images are built here and carry no digest (`docker/compose.yaml:9`). Every every third-party action is `owner/repo@<commit sha> # vX.Y.Z`. `tests/unit/test_pinning.py` fails on a tag alone. How to change a pin: [`docs/supply-chain.md`](../../../docs/supply-chain.md).

## Secrets

Secrets live in `.env` only, which is not committed. `make secrets` generates it from `.env.example` (`README.md:78`). Two scans look for leaked secrets: the `gitleaks` pre-commit hook (`.pre-commit-config.yaml:33`) and the `gitleaks-action` step of CI (`.github/workflows/ci.yml:74`).

## Review and approval

Two roles approve, as [Change process, What writes data and who approves](../guides/change-process.md#what-writes-data-and-who-approves) records: the owner of the data platform approves everything done to the stand and to the data, and the owner of the data approves what data and metrics mean. Editing tests and documents writes nothing to the stand.

Who merges a pull request is not recorded in the repository. Not proven: a company that adopts the repository sets its own order, and the first merge is agreed with the owner of the data platform.

## Sources

- [`Makefile`](../../../Makefile)
- [`pyproject.toml`](../../../pyproject.toml)
- [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)
- [`.yamllint`](../../../.yamllint)
- [`.sqlfluff`](../../../.sqlfluff)
- [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml)
- [DECISIONS](../../../DECISIONS.md)
- [Supply chain](../../../docs/supply-chain.md)
- [Change process](../guides/change-process.md)
