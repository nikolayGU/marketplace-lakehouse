import csv
import math
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

REPO = Path(__file__).resolve().parents[2]
WORKFLOWS = REPO / ".github" / "workflows"


def _dockerfiles() -> set[str]:
    return {
        str(p.relative_to(REPO))
        for p in REPO.rglob("Dockerfile")
        if ".venv" not in p.parts and "node_modules" not in p.parts
    }


def test_every_dockerfile_is_in_the_hadolint_matrix() -> None:
    ci = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())
    matrix = set(ci["jobs"]["hadolint"]["strategy"]["matrix"]["dockerfile"])

    assert matrix == _dockerfiles()


def test_third_party_actions_are_pinned_to_a_commit() -> None:
    # A tag moves, a commit does not. Every action counts, the old check saw only
    # docker/ and hadolint/. The version comment is checked in test_pinning.py.
    seen = 0
    for workflow in WORKFLOWS.glob("*.yml"):
        for line in workflow.read_text().splitlines():
            match = re.search(r"uses:\s*(?!\./)(\S+)@(\S+)", line)
            if match:
                seen += 1
                assert re.fullmatch(r"[0-9a-f]{40}", match.group(2)), line

    assert seen


def test_workflows_use_no_secret_but_the_github_token() -> None:
    for workflow in WORKFLOWS.glob("*.yml"):
        for name in re.findall(r"secrets\.(\w+)", workflow.read_text()):
            assert name == "GITHUB_TOKEN", f"{workflow.name}: secrets.{name}"


def test_smoke_runs_on_demand_and_weekly_and_checks_verify_ok() -> None:
    # The schedule came back after the first green run (ADR-026).
    text = (WORKFLOWS / "smoke.yml").read_text()
    smoke = yaml.safe_load(text)
    triggers = smoke[True]  # PyYAML reads the key `on` as True

    assert set(triggers) == {"workflow_dispatch", "schedule"}
    assert triggers["schedule"] == [{"cron": "0 3 * * 1"}]
    assert "REPLAY_DATA=sample" in text
    assert "make verify" in text
    assert "grep -qx 'verify ok'" in text
    assert smoke["permissions"] == {"contents": "read"}


def test_smoke_changes_rows_silver_has_merged_and_proves_it() -> None:
    # One short burst gives next to no update and no delete of a row silver already holds, so
    # `when matched` of the MERGE would never run.
    smoke = yaml.safe_load((WORKFLOWS / "smoke.yml").read_text())
    steps = [s for s in smoke["jobs"]["smoke"]["steps"] if "replay-burst" in s.get("run", "")]
    assert len(steps) == 1
    lines = [line.strip() for line in steps[0]["run"].splitlines()]
    commands = [line for line in lines if line and not line.startswith("#")]

    bursts = [i for i, c in enumerate(commands) if c.startswith("make replay-burst ")]
    verifies = [i for i, c in enumerate(commands) if c.startswith("make verify ")]
    oks = [i for i, c in enumerate(commands) if c.endswith("= 'verify ok'")]
    mark = [i for i, c in enumerate(commands) if c.startswith("T=$(date -u ")]
    proof = [i for i, c in enumerate(commands) if "require_merged_keys_changed" in c]
    assert len(bursts) == len(verifies) == len(oks) == 2
    assert len(mark) == len(proof) == 1
    assert bursts[0] < verifies[0] < oks[0] < mark[0] < bursts[1] < verifies[1] < oks[1] < proof[0]
    assert commands[0] == "set -o pipefail"
    assert commands[proof[0]].endswith('_ "$T"')


def _sample(name: str) -> list[dict[str, str]]:
    with (REPO / "data" / "sample" / f"olist_{name}_dataset.csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _cancellations_after_the_cutoff() -> list[tuple[timedelta, timedelta]]:
    """(insert, item delete) of the sample orders that lose their items, as virtual time since the
    start of the replay. TIMELINE and SCHEDULE of oltp/replayer/load.py, for these orders only."""
    orders = _sample("orders")
    bought = sorted(datetime.fromisoformat(o["order_purchase_timestamp"]) for o in orders)
    cutoff = bought[math.ceil(0.8 * len(bought)) - 1]
    with_items = {row["order_id"] for row in _sample("order_items")}
    found = []
    for order in orders:
        t0 = datetime.fromisoformat(order["order_purchase_timestamp"])
        if (
            t0 <= cutoff
            or order["order_status"] != "canceled"
            or order["order_delivered_carrier_date"]
            or order["order_id"] not in with_items
        ):
            continue
        end = t0
        for column in ("order_approved_at", "order_delivered_customer_date"):
            if order[column]:
                end = max(datetime.fromisoformat(order[column]), end + timedelta(seconds=1))
        found.append((t0 - cutoff, end + timedelta(minutes=2) - cutoff))
    return found


def test_smoke_bursts_put_an_item_delete_after_the_first_verify() -> None:
    # The replayer needs up to 5 s to start, so a burst plays between SECONDS - 5 and SECONDS.
    text = (WORKFLOWS / "smoke.yml").read_text()
    bursts = re.findall(r"^ +make replay-burst SECONDS=(\d+)(?: SPEED=(\d+))?$", text, re.M)
    assert len(bursts) == 2
    # Without SPEED, scripts/replay-burst.sh plays at 720.
    (first, first_speed), (second, second_speed) = [
        (int(seconds), int(speed or 720)) for seconds, speed in bursts
    ]
    first_least = timedelta(seconds=(first - 5) * first_speed)
    first_most = timedelta(seconds=first * first_speed)
    second_least = first_least + timedelta(seconds=(second - 5) * second_speed)

    assert any(
        inserted <= first_least and first_most < deleted <= second_least
        for inserted, deleted in _cancellations_after_the_cutoff()
    ), (first_least, first_most, second_least, _cancellations_after_the_cutoff())


def test_ci_runs_the_checks_it_claims() -> None:
    # Dropping a step must turn a test red, not leave CI green with less checked.
    ci = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())
    runs = {
        job: " ".join(step.get("run", "") for step in spec["steps"])
        for job, spec in ci["jobs"].items()
    }

    assert "make test-spark" in runs["spark-tests"]
    assert "make dags-check AIRFLOW_IMAGE=lakehouse/airflow:ci" in runs["airflow-image"]
    assert "scripts/check-minio-images.sh" in runs["minio-images"]
    # promtool is in no other gate; a broken alert rule would reach main unnoticed.
    assert "make alerts-test" in runs["alerts-test"]


def test_the_minio_images_are_built_through_the_layer_cache_in_ci() -> None:
    # Without the cache every push compiles MinIO and mc from scratch.
    ci = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())
    builds = [
        step["with"]
        for step in ci["jobs"]["minio-images"]["steps"]
        if str(step.get("uses", "")).startswith("docker/build-push-action@")
    ]

    assert [(b["target"], b["tags"]) for b in builds] == [
        ("minio", "lakehouse/minio:ci"),
        ("mc", "lakehouse/mc:ci"),
    ]
    assert all(b["context"] == "docker/minio" and b["load"] for b in builds)
    assert all("type=gha" in b["cache-from"] and "type=gha" in b["cache-to"] for b in builds)
    # One scope for both targets would let the second build overwrite the cache of the first.
    assert len({b["cache-to"] for b in builds}) == len(builds)
    for b in builds:
        assert b["cache-from"].split("scope=")[1] == b["cache-to"].split("scope=")[1]


def test_ci_reads_the_repo_and_nothing_more() -> None:
    ci = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())

    assert ci["permissions"] == {"contents": "read", "pull-requests": "read"}


def test_ci_pins_java_17_before_the_first_pytest_step() -> None:
    # ubuntu-latest moved to a newer default JDK (ubuntu-26.04) on which Spark 3.5.9 fails with
    # "getSubject is not supported"; the Spark image runs OpenJDK 17.
    ci = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())
    steps = ci["jobs"]["lint-and-test"]["steps"]
    java = [
        i for i, s in enumerate(steps) if str(s.get("uses", "")).startswith("actions/setup-java@")
    ]
    pytest = [i for i, s in enumerate(steps) if "pytest" in s.get("run", "")]

    assert len(java) == 1
    assert steps[java[0]]["with"] == {"java-version": "17", "distribution": "temurin"}
    assert pytest and java[0] < pytest[0]


def _workflow_jobs() -> list[tuple[str, str, dict[str, Any]]]:
    return [
        (path.name, name, spec)
        for path in sorted(WORKFLOWS.glob("*.yml"))
        for name, spec in yaml.safe_load(path.read_text())["jobs"].items()
    ]


def _steps_using(prefix: str) -> list[dict[str, Any]]:
    return [
        step
        for _, _, spec in _workflow_jobs()
        for step in spec["steps"]
        if str(step.get("uses", "")).startswith(prefix)
    ]


def test_every_job_runs_on_the_pinned_runner_image() -> None:
    # ubuntu-latest moves to a new image with a new default JDK and tool set without a commit.
    jobs = _workflow_jobs()

    assert jobs
    for workflow, name, spec in jobs:
        assert spec["runs-on"] == "ubuntu-24.04", f"{workflow}: {name}"


def test_setup_uv_installs_the_pinned_uv() -> None:
    # Without a version setup-uv takes the latest uv; this is the one that writes uv.lock.
    steps = _steps_using("astral-sh/setup-uv@")

    assert len(steps) == 3
    for step in steps:
        assert step.get("with", {}).get("version") == "0.12.17", step["uses"]


def test_checkout_leaves_no_git_credentials_behind() -> None:
    steps = _steps_using("actions/checkout@")

    assert len(steps) >= 7
    for step in steps:
        assert step.get("with", {}).get("persist-credentials") is False


def test_no_job_widens_the_read_only_permissions() -> None:
    # The workflow level grants read only; a job key could raise it for one job unnoticed.
    # The one exception is the Pages publication job (its rights are also pinned in the
    # handbook tests below).
    for workflow, name, spec in _workflow_jobs():
        if (workflow, name) == ("handbook.yml", "deploy"):
            assert spec["permissions"] == {"pages": "write", "id-token": "write"}
            continue
        assert "permissions" not in spec, f"{workflow}: {name}"


def test_lint_and_test_runs_every_check_it_claims() -> None:
    # Dropping a step must turn a test red, not leave CI green with less checked.
    ci = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())
    steps = ci["jobs"]["lint-and-test"]["steps"]
    runs = [str(step["run"]).strip() for step in steps if "run" in step]

    # A step switched off or allowed to fail still passes the command checks below, so none may
    # carry these keys.
    for step in steps:
        for key in ("if", "continue-on-error"):
            assert key not in step, f"{key} on a lint-and-test step: {step}"

    for command in (
        "uv sync --locked --group dev",
        "uv run ruff check . && uv run ruff format --check .",
        "uv run mypy",
        "uv run sqlfluff lint oltp/migrations",
        "uv run sqlfluff lint models macros tests",
        "make dbt-parse",
        "uv run pytest tests/unit -q",
    ):
        assert command in runs, command
    for command in (
        "for script in $(git ls-files '*.sh'); do bash -n \"$script\" || exit 1; done",
        "uv run shellcheck -x -S warning $(git ls-files '*.sh')",
        "uv run yamllint -c .yamllint docker observability airflow .github",
    ):
        assert command in runs, command
    compose = [step for step in steps if step.get("name") == "compose config"]
    assert len(compose) == 1
    assert str(compose[0].get("run", "")).strip() == (
        "cp .env.example .env && docker compose --env-file .env -f docker/compose.yaml"
        " --profile '*' config -q"
    )
    assert any(str(step.get("uses", "")).startswith("gitleaks/gitleaks-action@") for step in steps)

    # A test file that needs the throwaway Postgres runs in a step that fails on a skip.
    dsn = "RECONCILE_TEST" + "_DSN"
    needing = [
        path.name
        for path in sorted((REPO / "tests" / "unit").glob("test_*.py"))
        if path != Path(__file__).resolve() and dsn in path.read_text()
    ]
    assert needing
    for name in needing:
        covering = [s for s in steps if name in s.get("run", "")]
        assert covering, f"{name} is not run by lint-and-test"
        for step in covering:
            assert step.get("env", {}).get("FAIL_ON_SKIP") == "1", name


def _handbook() -> dict[Any, Any]:
    return dict(yaml.safe_load((WORKFLOWS / "handbook.yml").read_text()))


def test_handbook_builds_on_every_pull_request_and_push_to_main_without_a_path_filter() -> None:
    # Pages cite lines of the root documents, so any file can break the handbook.
    handbook = _handbook()
    triggers = handbook[True]  # PyYAML reads the key `on` as True

    assert handbook["name"] == "handbook"
    assert set(triggers) == {"pull_request", "push"}
    assert triggers["push"] == {"branches": ["main"]}
    for event in ("pull_request", "push"):
        spec = triggers[event] or {}
        assert "paths" not in spec and "paths-ignore" not in spec, event


def test_handbook_is_read_only_and_cancels_superseded_pull_request_runs() -> None:
    handbook = _handbook()
    ci = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())

    assert handbook["permissions"] == {"contents": "read"}
    assert handbook["concurrency"]["group"] == "handbook-${{ github.ref }}"
    assert (
        handbook["concurrency"]["cancel-in-progress"] == (ci["concurrency"]["cancel-in-progress"])
    )


def test_handbook_checks_the_site_with_full_history_and_keeps_it_as_an_artifact() -> None:
    handbook = _handbook()

    assert set(handbook["jobs"]) == {"build-and-check", "deploy"}
    job = handbook["jobs"]["build-and-check"]
    assert job["runs-on"] == "ubuntu-24.04"
    assert isinstance(job["timeout-minutes"], int)
    assert "permissions" not in job  # the workflow level contents: read applies
    for key in ("if", "continue-on-error"):
        assert key not in job, f"{key} on the handbook build job"
    steps = job["steps"]
    for step in steps:
        for key in ("if", "continue-on-error"):
            assert key not in step, f"{key} on a handbook step: {step}"

    checkout = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout@")]
    assert len(checkout) == 1
    # test_guides.py checks sample commits with git cat-file -e.
    assert checkout[0]["with"] == {"fetch-depth": 0, "persist-credentials": False}

    build = [i for i, s in enumerate(steps) if "./build.sh --check" in str(s.get("run", ""))]
    artifact = [
        i
        for i, s in enumerate(steps)
        if str(s.get("uses", "")).startswith("actions/upload-artifact@")
    ]
    pages = [
        i
        for i, s in enumerate(steps)
        if str(s.get("uses", "")).startswith("actions/upload-pages-artifact@")
    ]
    assert len(build) == 1 and len(artifact) == 1 and len(pages) == 1
    assert build[0] < artifact[0] and build[0] < pages[0]
    assert "cd handbook" in steps[build[0]]["run"] or steps[build[0]].get("working-directory") == (
        "handbook"
    )
    assert steps[artifact[0]]["with"] == {
        "name": "handbook-site",
        "path": "handbook/site",
        "if-no-files-found": "error",
    }
    assert steps[pages[0]]["with"] == {"path": "handbook/site"}


def test_handbook_publishes_to_pages_only_from_a_push_to_main() -> None:
    handbook = _handbook()
    deploy = handbook["jobs"]["deploy"]

    assert deploy["needs"] == "build-and-check"
    assert deploy["if"] == "github.event_name == 'push' && github.ref == 'refs/heads/main'"
    assert deploy["runs-on"] == "ubuntu-24.04"
    assert isinstance(deploy["timeout-minutes"], int)
    assert deploy["permissions"] == {"pages": "write", "id-token": "write"}
    assert deploy["environment"] == {
        "name": "github-pages",
        "url": "${{ steps.deployment.outputs.page_url }}",
    }
    assert "continue-on-error" not in deploy
    assert len(deploy["steps"]) == 1
    step = deploy["steps"][0]
    assert step["id"] == "deployment"
    assert re.fullmatch(r"actions/deploy-pages@[0-9a-f]{40}", step["uses"])
    assert "with" not in step and "if" not in step and "continue-on-error" not in step


def test_handbook_only_the_deploy_job_has_more_than_read_access() -> None:
    handbook = _handbook()
    assert handbook["permissions"] == {"contents": "read"}
    for name, job in handbook["jobs"].items():
        if name != "deploy":
            assert job.get("permissions", handbook["permissions"]) == {"contents": "read"}, name


def test_handbook_uses_the_same_action_commits_as_the_other_workflows() -> None:
    def pins(name: str) -> dict[str, str]:
        text = (WORKFLOWS / name).read_text()
        found = re.findall(r"uses:\s*(\S+)@([0-9a-f]{40}) # (v\S+)", text)
        return {action: f"{sha} {version}" for action, sha, version in found}

    handbook = pins("handbook.yml")
    others = {**pins("smoke.yml"), **pins("ci.yml")}

    pages_only = {
        "actions/upload-pages-artifact": "fc324d3547104276b827a68afc52ff2a11cc49c9 v5.0.0",
        "actions/deploy-pages": "368f82528645a54fb793d4d04e342629a3f51346 v5.0.1",
    }
    assert set(handbook) == {
        "actions/checkout",
        "astral-sh/setup-uv",
        "actions/upload-artifact",
        *pages_only,
    }
    for action, pin in handbook.items():
        assert others.get(action, pages_only.get(action)) == pin, action
    steps = _handbook()["jobs"]["build-and-check"]["steps"]
    uv = [s for s in steps if "setup-uv" in str(s.get("uses"))]
    assert uv[0]["with"] == {"python-version": "3.12", "version": "0.12.17"}
