"""Shell helpers of scripts/chaos/lib.sh, run in bash with stubs on PATH."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def run_lib(
    tmp_path: Path, body: str, stubs: dict[str, str] | None = None, **env: str
) -> subprocess.CompletedProcess[str]:
    root = tmp_path / "root"
    (root / "scripts" / "chaos").mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / "scripts" / "chaos" / "lib.sh", root / "scripts" / "chaos" / "lib.sh")
    (root / ".env").write_text("OLTP_USER=user\nOLTP_DB=db\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, text in (stubs or {}).items():
        path = bin_dir / name
        path.write_text(f"#!/usr/bin/env bash\n{text}\n")
        path.chmod(0o755)
    script = f'. "{root}/scripts/chaos/lib.sh"\n{body}\n'
    return subprocess.run(
        ["bash", "-c", script],
        capture_output=True,
        text=True,
        env={"PATH": f"{bin_dir}:{os.environ['PATH']}", **env},
    )


def test_run_dag_reports_unknown_state_when_the_cli_fails(tmp_path: Path) -> None:
    body = """airflow_cli() { [ "$1 $2" = "dags trigger" ]; }
run_dag d r"""
    result = run_lib(tmp_path, body, RUN_DAG_WAIT="0")
    assert result.returncode == 1
    assert "d run r still unknown after 0 s" in result.stderr


def test_container_of_prints_the_id_of_the_service(tmp_path: Path) -> None:
    stubs = {"docker": 'echo "args: $*" >&2; echo abc123'}
    result = run_lib(tmp_path, "container_of spark-bronze", stubs)
    assert result.returncode == 0
    assert result.stdout == "abc123\n"
    # Created containers of every profile; a stopped one is not listed.
    assert "--profile * ps -q spark-bronze" in result.stderr


def test_container_of_fails_naming_the_service_on_empty_answer(tmp_path: Path) -> None:
    result = run_lib(tmp_path, "container_of kafka-connect", {"docker": "exit 0"})
    assert result.returncode == 1
    assert "no running container for service kafka-connect" in result.stderr
    assert result.stdout == ""


def test_container_of_fails_naming_the_service_when_docker_fails(tmp_path: Path) -> None:
    result = run_lib(tmp_path, "container_of kafka-connect", {"docker": "exit 1"})
    assert result.returncode == 1
    assert "kafka-connect" in result.stderr


def test_fail_prints_one_line_and_exits_1(tmp_path: Path) -> None:
    result = run_lib(tmp_path, 'fail "it broke" badly; echo unreachable')
    assert result.returncode == 1
    assert result.stderr == "FAIL: it broke badly\n"
    assert result.stdout == ""


def test_airflow_api_get_sends_the_token_to_the_path(tmp_path: Path) -> None:
    curl = r"""
for a in "$@"; do echo "arg: $a" >> "$CURL_LOG"; done
case "$*" in
  */auth/token*) echo '{"access_token": "tok123"}' ;;
  *) echo '{"ok": true}' ;;
esac"""
    log = tmp_path / "curl.log"
    result = run_lib(
        tmp_path,
        "airflow_api_get dags/x/dagRuns",
        {"curl": curl},
        CURL_LOG=str(log),
        BIND_IP="10.0.0.1",
    )
    assert result.returncode == 0
    assert result.stdout.strip() == '{"ok": true}'
    args = log.read_text().splitlines()
    assert "arg: Authorization: Bearer tok123" in args
    assert "arg: http://10.0.0.1:8090/api/v2/dags/x/dagRuns" in args


def test_airflow_api_get_fails_when_there_is_no_token(tmp_path: Path) -> None:
    # Called in a condition, as callers do: errexit is off there, so only the function's own
    # return keeps the request from going out with an empty token.
    curl = r"""
case "$*" in
  */auth/token*) exit 22 ;;
  *) echo "request: $*" >> "$CURL_LOG" ;;
esac"""
    log = tmp_path / "curl.log"
    body = 'if airflow_api_get dags; then echo passed; else echo "failed $?"; fi'
    result = run_lib(tmp_path, body, {"curl": curl}, CURL_LOG=str(log))
    assert result.stdout == "failed 1\n"
    assert not log.exists()


def test_task_log_keeps_the_json_accept_header(tmp_path: Path) -> None:
    curl = r"""
echo "$*" >> "$CURL_LOG"
case "$*" in
  */auth/token*) echo '{"access_token": "t"}' ;;
  *) echo '{"content": [{"event": "line one"}]}' ;;
esac"""
    log = tmp_path / "curl.log"
    result = run_lib(tmp_path, "task_log d r t", {"curl": curl}, CURL_LOG=str(log))
    assert result.returncode == 0
    assert result.stdout == "line one\n"
    assert "Accept: application/json" in log.read_text()


def test_no_script_copies_the_offsets_sql_or_names_a_container() -> None:
    lib = REPO / "scripts" / "chaos" / "lib.sh"
    files = [
        p
        for d in ("scripts", "connect")
        for p in (REPO / d).rglob("*")
        if p.is_file() and p.suffix in {".sh", ".py", ".sql"} and p != lib
    ]
    copies = [str(p) for p in files if "count(distinct kafka_offset)" in p.read_text()]
    assert copies == []
    literal = re.compile(r"lakehouse-[a-z-]+-1")
    named = [
        f"{p}:{n}"
        for p in files
        if p.suffix == ".sh"
        for n, line in enumerate(p.read_text().splitlines(), 1)
        if literal.search(line) and not line.lstrip().startswith("#")
    ]
    assert named == []


# Logs the query of a `trino_value` call, then answers like the count would: $FIRST on the first
# call when set, $ANSWER otherwise. One line of $TRINO_LOG.calls per call.
FAKE_COUNT = r'''echo "$*" >>"$TRINO_LOG"
echo call >>"$TRINO_LOG.calls"
[ -z "${TRINO_FAIL:-}" ] || exit 1
if [ -n "${FIRST:-}" ] && [ "$(wc -l <"$TRINO_LOG.calls")" = 1 ]; then echo "$FIRST"; exit 0; fi
printf "%b\n" "$ANSWER"'''


def run_cdc(
    tmp_path: Path, body: str, answer: str, **env: str
) -> tuple[subprocess.CompletedProcess[str], str]:
    log = tmp_path / "trino.log"
    # The pause between two polls passes in no time.
    stubs = {"docker": FAKE_COUNT, "sleep": "exit 0"}
    result = run_lib(tmp_path, body, stubs, TRINO_LOG=str(log), ANSWER=answer, **env)
    return result, log.read_text()


def trino_calls(tmp_path: Path) -> int:
    return len((tmp_path / "trino.log.calls").read_text().splitlines())


def test_require_cdc_counts_the_events_committed_inside_the_window(tmp_path: Path) -> None:
    result, query = run_cdc(tmp_path, "require_cdc 1000 2000 'while down'; echo passed", "5")

    assert result.returncode == 0, result.stderr
    assert result.stdout == "CDC events committed while down: 5\npassed\n"
    assert "bronze.cdc_events" in query
    assert "op in ('c', 'u', 'd')" in query
    assert "source_ts_ms >= 1000" in query
    assert "source_ts_ms < 2000" in query


@pytest.mark.parametrize("answer", ["0", "", "Query failed"])
def test_require_cdc_is_inconclusive_without_a_positive_count(tmp_path: Path, answer: str) -> None:
    result, _ = run_cdc(
        tmp_path, "require_cdc 1000 2000 'while down'; echo passed", answer, CDC_WAIT="0"
    )

    assert result.returncode == 1
    assert trino_calls(tmp_path) == 1
    assert "inconclusive: " in result.stderr
    assert "while down" in result.stderr
    assert "passed" not in result.stdout


def test_require_cdc_fails_when_the_query_fails(tmp_path: Path) -> None:
    result, _ = run_cdc(tmp_path, "require_cdc 1 2 'while down'; echo passed", "5", TRINO_FAIL="1")

    assert result.returncode == 1
    assert "FAIL: " in result.stderr
    assert "passed" not in result.stdout
    assert trino_calls(tmp_path) == 1


def test_require_cdc_waits_for_the_events_to_reach_bronze(tmp_path: Path) -> None:
    result, _ = run_cdc(tmp_path, "require_cdc 1 2 'while down'; echo passed", "5", FIRST="0")

    assert result.returncode == 0, result.stderr
    assert result.stdout == "CDC events committed while down: 5\npassed\n"
    assert "inconclusive" not in result.stderr
    assert trino_calls(tmp_path) == 2


MERGED = "require_merged_keys_changed '2026-01-02 03:04:05'; echo passed"


def test_require_merged_keys_changed_counts_later_changes_of_earlier_keys(tmp_path: Path) -> None:
    result, query = run_cdc(tmp_path, MERGED, r"12\t1")

    assert result.returncode == 0, result.stderr
    assert "12 updates, 1 deletes" in result.stdout
    assert result.stdout.endswith("passed\n")
    assert "e.ingest_ts >= timestamp '2026-01-02 03:04:05 UTC'" in query
    assert "p.ingest_ts < timestamp '2026-01-02 03:04:05 UTC'" in query
    assert "p.source_table = e.source_table and p.key = e.key" in query


@pytest.mark.parametrize(
    ("answer", "missing"),
    [
        (r"0\t1", "no update"),
        (r"3\t0", "no delete"),
        (r"0\t0", "no update and no delete"),
        ("", "no update and no delete"),
    ],
)
def test_require_merged_keys_changed_names_what_is_missing(
    tmp_path: Path, answer: str, missing: str
) -> None:
    result, _ = run_cdc(tmp_path, MERGED, answer)

    assert result.returncode == 1
    assert f"{missing} of a key silver had merged" in result.stderr
    assert "passed" not in result.stdout


def test_require_merged_keys_changed_fails_when_the_query_fails(tmp_path: Path) -> None:
    result, _ = run_cdc(tmp_path, MERGED, r"12\t1", TRINO_FAIL="1")

    assert result.returncode == 1
    assert "FAIL: " in result.stderr
    assert "passed" not in result.stdout
