# Add an alert with a runbook

## When to use

You want Prometheus to flag a condition that today nobody sees: a metric that crosses a threshold, a series that disappears, a restart loop. Every rule needs a runbook, because the tests refuse a rule without one. How the alerts work and what each one means is in [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts) and in the [alert reference](../reference/alerts.md). An incident that fires an existing alert is a different task: open the runbook of that alert.

There is no Alertmanager ([ADR-023](../../../DECISIONS.md#adr-023-observability-metric-sources)): a firing alert is read in the Prometheus UI, in `/api/v1/alerts` and in the "Firing alerts" panel, and nothing is sent anywhere ([OPERATIONS, Alerts](../../../OPERATIONS.md#alerts)).

## Level and prerequisites

Level: intermediate. You read PromQL and YAML. A check "on a copy" in this guide means a copy of the stand: see [Change process, Where to check](change-process.md#where-to-check-a-copy-of-the-stand).

Read first:

- [Alert reference](../reference/alerts.md) for the rules that exist, so you do not add a second one for the same symptom.
- [Architecture, Quality](../architecture/quality.md) for where the checks and alerts sit on the data path.
- [Operations](../operations/index.md) for how the stand is run.
- [Engineering, Tests](../engineering/tests.md) for what `make alerts-test` covers.
- [Change process](change-process.md) for the order of checks and when a decision record is needed.

## Files in edit order

1. `tests/unit/test_alerts.py:53` (`test_sixteen_rules`): the number of rules. A new rule changes it, so this is a place to edit, not a check to weaken. Write the new number first and see the test fail, and rename the test to the new number, as the names with a number in other guides are places to edit. Open [the file](../../../tests/unit/test_alerts.py).
2. `observability/prometheus/alerts_test.yml:69` (`SlotWalHeldIdle`): the promtool test of the rule, failure cases first (what must not fire), then the case that fires. Open [the file](../../../observability/prometheus/alerts_test.yml).
3. `observability/prometheus/alerts.yml:37` (`SlotWalHeldIdle`): the rule itself, with `expr`, `labels` and the two annotations. Open [the file](../../../observability/prometheus/alerts.yml).
4. `docs/runbooks/slot-wal-growth.md:1` (`SlotWalHeldIdle`): the runbook. One runbook can serve several alerts, as this one does. Open [the file](../../../docs/runbooks/slot-wal-growth.md).
5. `OPERATIONS.md:704` (`Expression`): the row of the alert table, and the count in the sentence above it, `OPERATIONS.md:683` (`13 alerts`). Open [the file](../../../OPERATIONS.md).
6. `OPERATIONS.md:907` (`Runbook`): the row that lists the runbook, with its full path. A test reads this table. Open [the file](../../../OPERATIONS.md).
7. The places that quote the number of rules, see step 8 of [Steps](add-alert.md#steps).

## Steps

The label of each step is in [Status](add-alert.md#status) and in the [worked example](add-alert.md#worked-example).

1. Check that no existing rule covers the symptom: read the [alert reference](../reference/alerts.md) and `OPERATIONS.md:704` (`Expression`). Decide which runbook the alert uses. If a runbook for the same symptom exists, extend it with the new alert, as `610694d` did. Check: the runbook table at `OPERATIONS.md:907` (`Runbook`) lists the file.
2. Change the number in `tests/unit/test_alerts.py:53` (`test_sixteen_rules`) to the new count, rename the test with it, and see the test fail. Check: `uv run pytest tests/unit/test_alerts.py -q` fails on that one test. Not proven: that test came after both samples (`78b3754`, 2026-11-21), so no commit shows the number going up with a rule. Check on a copy: add a rule with its runbook, run the test, read the failure, then change the number.
3. Write the promtool test in `observability/prometheus/alerts_test.yml` first. Put the cases that must not fire before the case that fires; the file says so in its first line (`observability/prometheus/alerts_test.yml:1` (`failure cases`)). The case that fires lists `exp_labels` and `exp_annotations` exactly as the rule will have them, as at `observability/prometheus/alerts_test.yml:77` (`exp_labels`). Check: `make alerts-test` fails, because the rule does not exist yet.
4. Add the rule to `observability/prometheus/alerts.yml`, after the rule it is related to, with a comment that says why the threshold is what it is. The shape is `observability/prometheus/alerts.yml:37` (`SlotWalHeldIdle`). Four things are checked by tests:
    - The annotations are exactly `summary` and `runbook_url`, both non-empty (`tests/unit/test_alerts.py:58` (`test_annotations_have_summary_and_runbook_only`)).
    - A template may hold only `{{ $labels.<name> }}`, never `$value` (`tests/unit/test_alerts.py:65` (`test_templates_are_label_references_only`)).
    - `runbook_url` is a path from the repository root that starts with `docs/runbooks/` and the file exists. The file must name the alert, and the path must stand in the Runbooks table of OPERATIONS (`tests/unit/test_alerts.py:73` (`test_runbook_exists_names_the_alert_and_is_listed`)).
    - The expression does not contain the compose project name `lakehouse-` (`tests/unit/test_alerts.py:83` (`test_rule_expr_has_no_project_name`)); match on the service, not on a container name with the prefix.

    The `severity` label of the existing rules is `page` or `warn` (`observability/prometheus/alerts.yml:44` (`severity`)); a second expression of the same alert carries a `cause` label (`observability/prometheus/alerts.yml:56` (`cause`)). `OPERATIONS.md` and `observability/README.md` give no rule for choosing between them: 5 of the 16 rules carry `page` (`observability/prometheus/alerts.yml:14` (`page`)) and 11 carry `warn`. Agree the choice with the owner of the data platform. Check: `make alerts-test`, which prints `SUCCESS: <n> rules found` for the rule file ([evidence, Alerts](../../../docs/evidence.md#alerts-and-time-to-fire)) and then `SUCCESS` for the cases (Not proven: no public record has that last line), and `uv run pytest tests/unit/test_alerts.py -q`, last line `<n> passed in <t>s`.

5. Write the runbook, or add the alert to an existing one. The runbook is a procedure for the operator: the symptom, how to confirm it, what to do, what not to do, see `docs/runbooks/slot-wal-growth.md:1` (`SlotWalHeldIdle`). Do not copy the rule or OPERATIONS into it. Its first line names the alerts it serves, and its text must contain the alert name. Check: `uv run pytest tests/unit/test_alerts.py -q`. A new file is the case of `78b3754`, which added `docs/runbooks/airflow-dag-failed.md`, `containers.md` and `dq-checks.md` with the test and the Runbooks rows (earlier: `72bb8d2`, `freshness.md` and `slot-wal-growth.md`; `e66531b`, `disk-full.md`). Not proven: a new rule and a new runbook file in one change. Check on a copy: create `docs/runbooks/<name>.md` that names the alert, point `runbook_url` at it, run the test and read the failure about the Runbooks table until step 6 is done.
6. Add the alert to the table of OPERATIONS (`OPERATIONS.md:704` (`Expression`)) with the expression, the `for` and why the threshold is what it is, and the runbook to the Runbooks table (`OPERATIONS.md:907` (`Runbook`)) with the full path `docs/runbooks/<name>.md`. If the alert joins an existing runbook, add its name to the `Alert` column of that row: the test checks only the path, so the table goes stale silently. Update the count in `OPERATIONS.md:683` (`13 alerts`): a rule with a new name raises both numbers (13 alerts in 16 rules), a second expression of an existing alert raises only the rules, and the list of names with two expressions in the same sentence changes (`OPERATIONS.md:684` (`have two each`)). Check: `uv run pytest tests/unit/test_alerts.py -q`.
7. First check whether `dq_checks` already computes the value. The task `report` prints `dq <name>=<value>` lines (`airflow/dags/dq_checks.py:436` (`quarantined_last_hour`)), but not all of them go to Prometheus (`OPERATIONS.md:570` (`except`)). A series that the document leaves unsent as the owner's decision (`OPERATIONS.md:655` (`decision`)) is sent only with that approval. A value over a window is computed by the SQL of the task, as `lakehouse_dq_lsn_repeats_last_hour` (`observability/README.md:35` (`lakehouse_dq_lsn_repeats_last_hour`)), and the rule compares the last value of the gauge with a threshold. The series of `dq_checks` come every 15 minutes and disappear after 45 minutes (`OPERATIONS.md:652` (`TTL`)). If the alert reads a new metric, check that Prometheus scrapes it: the targets and series are in [OPERATIONS, Observability](../../../OPERATIONS.md#observability). A new series from `dq_checks` is the sample `c2d711c`: it added the gauge `lakehouse_dq_gold_not_compared_runs` in `airflow/dags/dq_checks.py`, and the StatsD mapping already turns every `lakehouse.dq.*` name into a `lakehouse_dq_*` series (`observability/statsd/mapping.yml:26` (`lakehouse.dq.*`)). Not proven: a series from a new scrape target. Check on a copy: query the metric in the Prometheus UI before the rule goes live.
8. Update the places that quote the number of rules. Find them with `git grep -nE '16 (alert )?rules|13 (named )?alerts|16 правил|13 алертов|13 имён' -- README.md ARCHITECTURE.md OPERATIONS.md observability docs ':!docs/planning' handbook ':!*.svg'`, with the old count in the pattern; `docs/planning` holds history and is left out. Today they are `README.md:25` (`16 rules`), `ARCHITECTURE.md:54` (`EX`), `ARCHITECTURE.md:115` (`16 alert rules`), `observability/README.md:10` (`16 rules`), `observability/README.md:11` (`16 rules`), `docs/evidence.md:31` (`16 rules`), `docs/evidence.md:297` (`16 rules`), `docs/interview-notes.md:433` (`16 rules`), and on the site `handbook/docs/diagrams/d01-context/model.d2:58` (`16 alert rules`), `handbook/docs/diagrams/d02-containers/model.d2:104` (`16 alert rules`), their `facts.md` files and `handbook/docs/architecture/quality.md:41` (`13 alerts`), `handbook/docs/operations/on-call.md:46` (`16 rules`) and `handbook/docs/operations/index.md:5` (`13 alerts`). Two more places are not found by the pattern: `docs/img/architecture.svg` is drawn from `ARCHITECTURE.md` and rebuilt by the command named at `ARCHITECTURE.md:65` (`architecture.svg`), and `handbook/tests/test_gen_reference.py:305` (`count_alert_rules`) asserts the count, so a new rule makes `./build.sh --check` fail until the number there changes. The list is what a search finds today, nothing holds it complete. The numbers in `docs/evidence.md` carry a date and a run: change them only after `make alerts-test` printed the new count, and keep the old count in the sentence, as `docs/evidence.md:298` (`it was 15 rules`) does. Sample: `c2d711c` changed `README.md`, `ARCHITECTURE.md` (two lines), `docs/evidence.md` and `OPERATIONS.md`. The same search also lists `handbook/docs/engineering/tests.md:19` (`16 rules`), the `facts.md` files and the prototype diagrams under `handbook/docs/diagrams/`, which quote the count too. Check: after the edits the same `git grep` with the old count finds only the dated sentences (`docs/evidence.md:298` (`16 rules found`), `docs/interview-notes.md:433` (`16 rules found`)) and the lines of this guide, and `./build.sh --check` in `handbook/` passes. Not proven: the site part, no commit changes the count after the site exists.
9. Run the checks: `make alerts-test`, `make check`. See [Checks](add-alert.md#checks).
10. Apply the rules to the running Prometheus. The directory is mounted read-only into the container and the rules are read again on a signal, not on a file change: `docker exec lakehouse-prometheus-1 kill -HUP 1`, never `docker kill -s HUP` ([OPERATIONS, Alerts](../../../OPERATIONS.md#alerts), `docker/compose.yaml:616` (`SIGHUP`)). This changes the running stand; see [What writes data and who approves](add-alert.md#what-writes-data-and-who-approves). Check: the rule is loaded and healthy: `curl -s '127.0.0.1:9090/api/v1/rules?type=alert'` lists the alert name with `health` `ok`, and the `/alerts` page of the Prometheus UI shows it, also when it is not firing. The endpoint `/api/v1/alerts` lists only active alerts, so a loaded rule that does not fire is absent from it. Not proven: no commit records the reload of a new rule. Check on a copy: reload and read the two.

## Checks

| Command | Expected last line | What it proves |
|---|---|---|
| `make alerts-test` `Makefile:150` (`alerts-test`) | `SUCCESS` from `promtool test rules`, after `SUCCESS: <n> rules found` from `promtool check rules` ([evidence](../../../docs/evidence.md#alerts-and-time-to-fire)) | the rule file is valid and the promtool cases in `alerts_test.yml` pass; needs Docker for the pinned Prometheus image, not the stack |
| `uv run pytest tests/unit/test_alerts.py -q` | `<n> passed in <t>s` | the count, the annotations, the templates, the runbook (exists, names the alert, is listed) and the expression of every rule |
| `make check` `Makefile:157` (`check`) | exit 0 | `make lint` and all unit tests |

`make alerts-test` is a separate CI job (`.github/workflows/ci.yml:103` (`alerts-test`)): neither `make check` nor another job runs promtool, so run it yourself before a commit. The tests of `tests/unit/test_alerts.py` read the files; they do not run the rules.

## What writes data and who approves

- Steps 1 to 9 change files, with one catch: the rules directory is mounted into the live Prometheus (`docker/compose.yaml:618` (`observability/prometheus`)), so a restart of the stand before step 10, after a host sleep or a Docker restart ([observability notes](../../../observability/README.md#notes)), loads the edited file, a half-written rule included. Edit on a branch you do not leave half-done. `make alerts-test` runs `promtool` in a container with the rules directory mounted read-only (`Makefile:151` (`promtool`)); it writes nothing.
- Step 10 changes the running stand: the Prometheus container starts to evaluate a rule it did not have. It writes no data, but it changes what the stand reports, and a wrong expression can fire on every evaluation or hide a failure. The owner of the data platform approves the reload.
- The reload is `kill -HUP 1` inside the container, never `docker kill -s HUP` (the reason is in the observability notes linked above).
- The owner of the data platform also approves a threshold or an expression that changes when a page fires. A runbook that tells the operator to run a command that writes to a store, to drop a slot or to restart a service is approved by the same owner; this guide does not add such steps.

## Rollback

1. `git revert` the commit that changed `alerts.yml`, `alerts_test.yml`, the runbook, the two tables of OPERATIONS, the count in `tests/unit/test_alerts.py` and the places of step 8.
2. Reload Prometheus again with `docker exec lakehouse-prometheus-1 kill -HUP 1`, with the approval above.
3. The alert goes away from `/alerts` at the reload. Not proven: no revert of an alert is recorded. Check on a copy.

## Worked example

`610694d` added two alerts, `SlotWalHeldIdle` and `SparkRestartLoop`, to rules and runbooks that already existed. `git show --stat 610694d`:

| File | Change | Guide step |
|---|---|---|
| `observability/prometheus/alerts.yml` | 23 lines: the two rules with their comments | 4 |
| `observability/prometheus/alerts_test.yml` | 157 new lines: the cases for both rules | 3 |
| `docs/runbooks/slot-wal-growth.md` | 10 lines: the symptom and the first steps for the new alert | 5 |
| `docs/runbooks/spark-stalled.md` | 9 lines | 5 |
| `OPERATIONS.md` | 32 lines: the count sentence, two rows of the alert table and the limits; the Runbooks table is not touched | 6 |

`c2d711c` added `SilverGoldNotCompared`. `git show --stat c2d711c`: 21 lines in `alerts.yml`, 102 in `alerts_test.yml`, 13 in `OPERATIONS.md`, and the count in `README.md` (2 lines) and `docs/evidence.md` (6 lines), which proves step 8: the count went from 14 to 15 rules with the date of the run. The commit also changed `airflow/dags/dq_checks.py` and `tests/unit/test_dags.py`, because the alert reads a new gauge, `lakehouse_dq_gold_not_compared_runs`, that the DAG sends for the first time (`git grep gold_not_compared c2d711c^` finds nothing). That part proves step 7 for a series of `dq_checks`, and the DAG side belongs to [Add a DAG or a task](add-dag.md). `c2d711c` also changed `ARCHITECTURE.md` (two lines), which proves that place of step 8.

Together they prove steps 3, 4, 5, the alert table and the count of step 6, and step 8, for a rule that uses an existing runbook. They do not prove:

- `tests/unit/test_alerts.py` (step 2 and the four checks of step 4): the file was added later, in `78b3754`. Both samples ran before it, so the rules about annotations, templates and the runbook table were not enforced when they were made. The test covers them now. Verified by the test, not by the samples.
- a new runbook file (step 5) and a new row of the Runbooks table (step 6): these two commits edit a runbook that existed and leave the table alone. `78b3754` (three new runbook files, the Runbooks rows and `tests/unit/test_alerts.py`), `72bb8d2` and `e66531b` are the samples for the new file. A new rule together with a new runbook file in one change is `Not proven`.
- the reload of Prometheus (step 10) and the rollback: `Not proven`.
- the site places of step 8: no commit changes the count after the site exists. `Not proven`.

## Status

| Part | Label |
|---|---|
| Files and line anchors | Implemented: the code exists |
| Steps 3, 4, 5 and the four checks of `tests/unit/test_alerts.py` | Verified: promtool and the unit tests hold them; `610694d`, `c2d711c` and, for a new runbook file, `78b3754` are the samples |
| Step 6 (the alert table, the count sentence, the Runbooks path) and step 8 | Implemented: `610694d` and `c2d711c` are the samples; only the runbook path is held by a test (`tests/unit/test_alerts.py:73` (`test_runbook_exists_names_the_alert_and_is_listed`)), the table and the counts in documents are not |
| `make alerts-test` | Measured: `SUCCESS: 16 rules found`, 2026-11-06 ([evidence](../../../docs/evidence.md#alerts-and-time-to-fire)); not run for this guide |
| Step 2 (the count flow), a new rule with a new runbook file in one change, the site places of step 8, a new scrape target, step 10 and the rollback | Not proven: no sample, the check is given in the step |

The guide is Implemented and Verified for a new rule that uses an existing runbook, and Not proven for the reload of the live Prometheus. Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels).
