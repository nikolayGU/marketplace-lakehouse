# Upgrade a component version

## When to use

You raise the version of one pinned piece: a registry image in compose, the base image of a Dockerfile, a Spark jar, a pip package or a GitHub Action. Moving to another tool is a different task: that is a decision, written as an ADR in [DECISIONS](../../../DECISIONS.md), not an upgrade.

The repository has the mechanics of pinning, the tests that guard it and the checks per layer, but no single upgrade procedure ([OPERATIONS, Pinned images and actions](../../../OPERATIONS.md#pinned-images-and-actions), [supply chain](../../../docs/supply-chain.md)). This guide puts one together from those pieces. No version of a registry image was raised by a commit and then run on the stand, so every step that has no sample says `Not proven` and gives the check to run on a copy.

## Level and prerequisites

Level: advanced. You read compose, Dockerfiles and the output of `docker image inspect`. A check "on a copy" below means a copy of the stand, see [Change process, Where to check](change-process.md#where-to-check-a-copy-of-the-stand).

Read first:

- [Change process](change-process.md) for the order of checks and when a decision record is needed.
- [Supply chain](../../../docs/supply-chain.md) for what the pinning tests refuse and how to read a digest.
- [Deployment](../architecture/deployment.md) for the profiles, because the container to recreate depends on the profile.
- [Make commands](../engineering/make-commands.md) for `make start` and `make up`.

## Files in edit order

1. `tests/unit/test_pinning.py:77` (`test_every_compose_image_is_pinned_by_digest`): the test that goes red on a tag without a digest. Its neighbours cover the `FROM` lines (`tests/unit/test_pinning.py:128` (`test_every_dockerfile_base_is_pinned_by_digest`)), pip packages (`tests/unit/test_pinning.py:161` (`test_every_pip_package_in_a_dockerfile_is_pinned_by_version`)) and actions (`tests/unit/test_pinning.py:194` (`test_every_action_is_pinned_to_a_commit_with_its_version_in_a_comment`)). Run it first. Open [the file](../../../tests/unit/test_pinning.py).
2. `docker/compose.yaml:460` (`trinodb/trino`): a registry image as `name:tag@sha256:<digest>`. Other registry images: `docker/compose.yaml:87` (`apache/kafka`), `docker/compose.yaml:612` (`prom/prometheus`), `docker/compose.yaml:634` (`grafana/grafana`), `docker/compose.yaml:869` (`kafbat/kafka-ui`), and the exporters `docker/compose.yaml:666` (`kafka-exporter`), `docker/compose.yaml:688` (`postgres-exporter`), `docker/compose.yaml:713` (`statsd-exporter`). The Prometheus image is pinned a second time at `Makefile:149` (`PROMETHEUS_IMAGE`) and Postgres at `.github/workflows/ci.yml:27` (`postgres:17`). Open [the file](../../../docker/compose.yaml).
3. `streaming/Dockerfile:1` (`apache/spark`): the base of an image that compose builds. The same pattern is in `airflow/Dockerfile:3` (`apache/airflow`), `docker/connect/Dockerfile:1` (`debezium/connect`), `docker/superset/Dockerfile:7` (`apache/superset`), `oltp/Dockerfile:1` (`python`) and `observability/container-exporter/Dockerfile:1` (`python`).
4. `streaming/Dockerfile:15` (`iceberg-spark-runtime-3`): the Spark jars. The names carry Spark `3.5`, Scala `_2.12` and the Spark version again at `streaming/Dockerfile:16` (`spark-sql-kafka-0-10_2`). The check of each jar against Maven Central is `streaming/Dockerfile:25` (`sha1sum`). pip packages are at `streaming/Dockerfile:28` (`pip`).
5. `airflow/Dockerfile:7` (`--constraint`): `apache-airflow==` and three packages that the constraints file of the base image fixes. The dbt venv is at `airflow/Dockerfile:15` (`dbt-trino`). The Airflow version is also written in `docker/airflow/airflow.env:1` (`3.3.2`).
6. `docker/superset/Dockerfile:12` (`fastmcp`) and `docker/superset/constraints.txt:1` (`Versions`): pip on top of the Superset base, with a constraints file next to it.
7. `pyproject.toml:17` (`dbt-trino`) and `uv.lock`: the host side of dbt. The same package is pinned a second time in `airflow/Dockerfile:15` (`dbt-trino`). Open [pyproject.toml](../../../pyproject.toml).
8. `.github/workflows/smoke.yml:22` (`checkout`): an action as `owner/repo@<commit> # vX.Y.Z`. One action must be one commit in every workflow (`tests/unit/test_pinning.py:205` (`test_one_action_has_one_commit_in_every_workflow`)). Open [the workflow](../../../.github/workflows/smoke.yml).
9. Documents that repeat a version: `README.md:69` (`3.5.9`), `README.md:70` (`1.11.0`), `README.md:68` (`4.3.1`), `ARCHITECTURE.md:178` (`0.13.6`), `OPERATIONS.md:353` (`v0.13.6`), `OPERATIONS.md:303` (`483`), `streaming/README.md:5` (`3.5.9`). The list is what a search finds today, nothing holds it complete: search for the old version with `git grep`.

## Steps

The label of each step is in [Status](upgrade-component.md#status) and in the [worked example](upgrade-component.md#worked-example).

1. Decide what changes and read what binds it to other components (step 5). Check: the old version is found by `git grep -n '<old version>' -- ':!docs/planning'`, and you know every hit. Implemented: the files are in the list above.
2. Run the pinning test before the edit: `uv run pytest tests/unit/test_pinning.py -q`. It must pass. Then change the tag only, without the digest, and run it again: it must fail on that line (`tests/unit/test_pinning.py:77` (`test_every_compose_image_is_pinned_by_digest`)). This is the test of the guide, not a place to edit. Verified: the test file has 14 test functions and refuses a tag alone ([supply chain](../../../docs/supply-chain.md#pinned-images-and-actions)). Not proven: the red run on a bumped tag, no commit shows it. Check on a copy: edit one tag, run the test, read the failure.
3. Get the digest of the new image. Of an image already pulled: `docker image inspect --format '{{json .RepoDigests}}' <image>:<tag>`; otherwise the `Digest:` line at the top of `docker buildx imagetools inspect <image>:<tag>` (`docs/supply-chain.md:19` (`Changing`)). For an action: `gh api repos/<owner>/<repo>/git/ref/tags/<tag>`, and `git/tags/<sha>` when the tag is annotated; the comment after the SHA names the tag. Not proven: the commands were not run for this guide. Check on a copy: run them for the image you upgrade and compare the digest with the registry page.
4. Edit the tag and the digest together, in one place and one commit (`docs/supply-chain.md:19` (`Changing`)). Do not let the tag move and the digest stay: the digest is what runs, the tag is for the reader. Check: the digest in the file equals the `Digest:` line that `docker buildx imagetools inspect <image>:<new tag>` prints, and `uv run pytest tests/unit/test_pinning.py -q` passes. The test checks the form only: a new tag with the old digest passes it (`tests/unit/test_pinning.py:15` (`DIGEST`)). Sample for an action: `a21020a` (see the worked example). Not proven for a registry image: no commit only raises a tag.
5. Change what is bound to the version, in the same commit:
    - Spark, Scala and Iceberg runtime: the base `streaming/Dockerfile:1` (`apache/spark`) and the jar names carry `3.5`, `_2.12` and `3.5.9`; the host pins `pyspark==3.5.9` at `pyproject.toml:18` (`pyspark`); a new Spark minor or Scala changes every name (`DECISIONS.md:105` (`ADR-006`)). `kafka-clients` is 3.4.1 because the Kafka and pool jars follow the pom of `spark-sql-kafka` 3.5.9 (`streaming/Dockerfile:6` (`pom`)).
    - Kafka: the broker image is `docker/compose.yaml:87` (`apache/kafka`). Three things are tied to its version: the client jar `kafka-clients` 3.4.1 in the Spark image (`streaming/Dockerfile:18` (`kafka-clients`)), the Kafka 4.2.0 inside the Debezium Connect image (`docker/connect/Dockerfile:1` (`debezium/connect`); the number is the REST answer shown at `handbook/docs/learn/04-kafka.md:153` (`4.2.0`)) and the flag `--kafka.version` of `kafka-exporter` (`docker/compose.yaml:669` (`--kafka.version`)).
        - A patch inside the same minor: tag and digest only, and `git revert` to go back.
        - A new minor: check that the clients and the exporter flag still fit the broker. Apache Kafka then has one more step, `kafka-features.sh upgrade --release-version <x.y>` (the form for the stand is in [What writes data and who approves](upgrade-component.md#what-writes-data-and-who-approves)), run after the brokers run the new version and you have checked their behaviour. The Apache Kafka upgrade page says that a downgrade of the cluster metadata is not supported once the versions between have metadata changes ([Apache Kafka, upgrade](https://kafka.apache.org/documentation/#upgrade)). Treat that command as the point of no return and run it last.
        - What to expect while the broker is down: [failure scenario 8](../../../docs/failure-scenarios.md#8-kafka-down-for-6-minutes): Connect retries, `spark-bronze` restarts about every 20 seconds (15 restarts during the 6 minute stop), and `ContainerRestarting` and `ConnectorNotRunning` fire (`docs/failure-scenarios.md:400` (`ContainerRestarting`)). That scenario is a stop of the broker, not a recreate. Run the upgrade with no replay running (`docs/failure-scenarios.md:389` (`chaos-kafka-down`)).
        - Not proven: no commit raises a Kafka tag. Check on a copy.
    - Lakekeeper: two services use one image, `docker/compose.yaml:227` (`catalog`) for `lakekeeper-migrate` and `docker/compose.yaml:249` (`catalog`) for `lakekeeper`. Both lines must carry the same digest.
    - dbt-trino: pinned in `pyproject.toml:17` (`dbt-trino`) and in `airflow/Dockerfile:15` (`dbt-trino`). Compatibility with Trino 483 is not written in the repository.
    - Airflow: the base tag, `apache-airflow==` at `airflow/Dockerfile:7` (`--constraint`) and the version in `docker/airflow/airflow.env:1` (`3.3.2`). The packages that the constraints file carries change with the base ([supply chain](../../../docs/supply-chain.md#pinned-images-and-actions): "pip stops the build if they disagree").
    - Superset: pip with `docker/superset/constraints.txt:1` (`Versions`) on the new base.
    - Prometheus: compose and `Makefile:149` (`PROMETHEUS_IMAGE`) carry one digest, and `tests/unit/test_pinning.py:216` (`test_promtool_runs_from_the_prometheus_image_compose_runs`) fails otherwise.
    - Documents: the list in step 9 of [Files in edit order](upgrade-component.md#files-in-edit-order).

    Check: `git grep` for the old version finds only dated history. Not proven: a joint change of two linked components, no commit shows one.

6. Run the checks of the layer you changed, see [Checks](upgrade-component.md#checks). Start with `make check`. `make test-spark` and `make dags-check` build nothing: they run the image that already exists (`Makefile:163` (`SPARK_IMAGE`), `Makefile:173` (`AIRFLOW_IMAGE`)), so without a build they test the old version. Build the new image under a tag of its own, as CI does (`.github/workflows/ci.yml:127` (`lakehouse/spark:ci`), `.github/workflows/ci.yml:144` (`lakehouse/airflow:ci`)), on a copy of the stand or in CI: `docker buildx build --build-context contracts=contracts -t lakehouse/spark:upgrade --load streaming`, then `make test-spark SPARK_IMAGE=lakehouse/spark:upgrade`; for Airflow `docker build -t lakehouse/airflow:upgrade airflow`, then `make dags-check AIRFLOW_IMAGE=lakehouse/airflow:upgrade`. These commands are the CI build written by hand and were not run for this guide. Do not build `lakehouse/spark:dev` on the host of the stand before step 8: it replaces the image that the next merge of `silver_upsert` takes (`docs/supply-chain.md:39` (`silver_upsert`)). That changes the running stand: pause the DAG and agree it with the owner of the data platform. Check: each command ends without a failure.
7. Let CI run: it validates compose (`.github/workflows/ci.yml:72` (`compose config`)), lints every Dockerfile with hadolint (`.github/workflows/ci.yml:84` (`dockerfile`)), builds four images, Spark, Airflow, MinIO and mc (`.github/workflows/ci.yml:127` (`lakehouse/spark:ci`)), runs the Spark tests (`.github/workflows/ci.yml:131` (`test-spark`)) and the DAG import check (`.github/workflows/ci.yml:155` (`dags-check`)). The smoke workflow builds cold, runs `make bootstrap` and two rounds of replay and `make verify` (`.github/workflows/smoke.yml:48` (`bootstrap`)), by hand or by cron (`.github/workflows/smoke.yml:10` (`cron`)). The Superset, Connect, replayer and container-exporter images are not built by `ci.yml`: smoke builds Connect, and no workflow builds Superset, so build it yourself on the copy (`docker compose --env-file .env -f docker/compose.yaml --profile bi build superset`, not run for this guide). Start smoke for the branch before the stand is touched. Not proven: no smoke run is recorded for an upgrade.
8. Recreate the container on the stand. `make start` builds and starts `spark-bronze`, `kafka-connect` and `trino` with `--build` (`Makefile:37` (`spark-bronze`)); `kafka` is not in that list, but `kafka-connect` and `spark-bronze` depend on it (`docker/compose.yaml:130` (`kafka`), `docker/compose.yaml:313` (`kafka`)), so a changed Kafka image is recreated as their dependency (Docker Compose behaviour, not run on the stand; check on a copy); profiles other than core go through `make up PROFILE=<profile>` (`Makefile:39` (`up`)). A command that creates containers reads the compose file of the working tree and recreates a container whose image changed ([supply chain](../../../docs/supply-chain.md#minio-and-mc-images)). This changes the running stand: see [What writes data and who approves](upgrade-component.md#what-writes-data-and-who-approves). Not proven: no commit records a recreate after a tag change. Check on a copy: bump the tag on a copy of the stand, run the command, read `docker image ls --tree` and `docker inspect -f '{{json .ImageManifestDescriptor}}'` ([OPERATIONS, Pinned images and actions](../../../OPERATIONS.md#pinned-images-and-actions)), because under the containerd image store the `.Image` of a container is not a reliable witness (`OPERATIONS.md:881` (`containerd`)).
9. Verify the data after the recreate: `make verify-fast` (reads only, `Makefile:65` (`verify-fast`)) ends with `verify ok`. `make verify` differs from it by the silver merge (`Makefile:65` (`merge`)), which is a write. Check: the last line is `verify ok`. Not proven after an upgrade: no run after a version change is recorded.

### Special cases

- Lakekeeper: an image cannot be rolled back after it migrated the schema (`DECISIONS.md:86` (`rolled back`)). Check the new version on a copy before the stand.
- MinIO and mc are built from source, not pulled: the tag, the commit and the constants of the test change together ([ADR-026](../../../DECISIONS.md#adr-026-minio-and-mc-built-from-the-pinned-source), [supply chain](../../../docs/supply-chain.md#minio-and-mc-images)).
- `postgres:17`: the registry may serve another digest under the same tag today, so the pinned digest is the one that ran (`docs/supply-chain.md:22` (`postgres:17`)). Do not "fix" it by taking the digest the registry shows now without a reason to upgrade.

## Checks

| Command | Expected last line | What it proves |
|---|---|---|
| `uv run pytest tests/unit/test_pinning.py -q` | `<n> passed in <t>s` | every image, `FROM`, pip package and action is pinned; promtool runs from the Prometheus image of compose |
| `make check` | exit 0 | `make lint` and all unit tests. Target: `Makefile:157` (`check`) |
| `make test-spark` | exit 0, no skip | the Spark unit tests inside the Spark image; use after a change of Spark, a jar or `streaming/` pip, with `SPARK_IMAGE=<new image>` of step 6. Target: `Makefile:167` (`test-spark`) |
| `make dags-check` | exit 0 | every DAG imports in the Airflow image; use after a change of `airflow/Dockerfile`, with `AIRFLOW_IMAGE=<new image>` of step 6. Target: `Makefile:175` (`dags-check`) |
| `make dbt-parse` | exit 0 | dbt parses without a warehouse; use after a change of dbt or dbt-trino. Target: `Makefile:205` (`dbt-parse`) |
| `make alerts-test` | `SUCCESS` | the alert rules pass promtool of the pinned Prometheus image. Target: `Makefile:150` (`alerts-test`) |
| `make verify-fast` | `verify ok` | after the recreate: bronze, offsets and reconcile read clean; needs the running stand. Target: `Makefile:65` (`verify-fast`) |

None of these commands was run for this guide. `make verify-fast` needs the stand and is the only one that proves the data side.

## What writes data and who approves

- Steps 1 to 7 change files and read registries, and CI builds images. They write nothing to the stand.
- Step 8 changes the running stand: a container is recreated from a new image. A recreate of `kafka`, `spark-bronze`, `kafka-connect`, Lakekeeper or the Postgres services interrupts the flow, and a Lakekeeper image that migrated the schema cannot be rolled back. The owner of the data platform approves it.
- Step 9 with `make verify` runs the silver merge, a write to silver: it needs its own approval from the owner of the data platform. `make verify-fast` writes nothing.
- The command `kafka-features.sh upgrade --release-version` of step 5 writes the metadata version of the Kafka cluster and cannot be undone. Run it only after the brokers run the new version and you have checked them, and only with the approval of the owner of the data platform. In the form of the stand: `docker compose --env-file .env -f docker/compose.yaml exec kafka /opt/kafka/bin/kafka-features.sh --bootstrap-server localhost:9092 upgrade --release-version <x.y>` (path and address as in `Makefile:90` (`kafka-topics`)); not run on the stand.
- A change of a Postgres image, of Kafka or of the Debezium image touches the stores that hold the source of truth for replay. Agree it with the owner of the data platform before the copy is done, not after.

## Rollback

1. `git revert` the commit: tag, digest and everything bound to it return together.
2. Recreate the container again with `make start` or `make up PROFILE=<profile>`, with the approval above.
3. Where it does not work: a Lakekeeper image after a schema migration (`DECISIONS.md:86` (`rolled back`)). For MinIO the rollback is the whole compose block of both services from git (`DECISIONS.md:479` (`Rollback`)). A Kafka patch goes back with `git revert`. After the finalize command of a new Kafka minor (step 5) the cluster metadata cannot be downgraded: that is the point of no return, and `git revert` of the image does not undo it. A change in the format of data written by a newer Spark or Iceberg has no recorded rollback. Not proven: no revert of an upgrade is recorded. Check on a copy.

## Worked example

No commit only raises the tag of a registry image: `git log -S"catalog:v0.13.6" --oneline -- docker/compose.yaml` returns `5cf0fec`, which introduced the line. The nearest samples each prove a part:

- `a21020a` (2026-11-18) raised GitHub Actions to new versions with new commits (`actions/checkout` from v4.4.0 to v5.1.0, `astral-sh/setup-uv` from v6.8.0 to v7.6.0, `gitleaks/gitleaks-action` from v2.3.9 to v3.0.0). `git show --stat a21020a`: 5 files, `.github/workflows/ci.yml` (46 lines), `.github/workflows/smoke.yml` (10), `OPERATIONS.md` (13), `tests/unit/test_makefile.py` (26) and `tests/unit/test_workflows.py` (115). This proves the action part of steps 3 and 4 and the check by test.
- `8fafdbb` (2026-10-30) pinned every registry image by digest with the tag left as it was, and added `tests/unit/test_pinning.py` (228 lines). `git show --stat 8fafdbb`: 12 files. This proves the form `tag@sha256` and the test of step 2.
- `6e114af` (2026-10-27) replaced the source of the MinIO and mc images (ADR-026), 10 files. It is a change of where the image comes from, not a version raise, and it proves the MinIO special case.

The samples do not prove:

- a raise of a registry image tag with a new digest (steps 3 and 4 for an image): `Not proven`.
- a jar or a pip version raise in a Dockerfile: `Not proven`.
- the change of two linked components in one commit (step 5): `Not proven`.
- the recreate of a container after a tag change and the check after it (steps 8 and 9): `Not proven`.
- the rollback: `Not proven`.

## Status

| Part | Label |
|---|---|
| Files and line anchors | Implemented: the code exists |
| The pinning test and its 14 test functions (step 2, the green run) | Verified: `tests/unit/test_pinning.py` holds them; not run for this guide |
| Actions, tag and commit together (steps 3 and 4) | Implemented: `a21020a` is the sample, the test holds the form |
| Registry image tag and digest (steps 3 and 4), bound versions (step 5), CI and smoke after an upgrade (step 7) | Not proven: no sample, the check is given in the step |
| Recreate on the stand, `make verify-fast` after it, the rollback (steps 8, 9 and Rollback) | Not proven: no commit and no run record, the check is given in the step |

The guide is Implemented for the files and the pinning test, Verified for the form of a pin, and Not proven for every real upgrade of an image. Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels).
