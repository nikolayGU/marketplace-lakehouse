"""postgres-restart.sh, kafka-down.sh and connect-pause.sh against fake tools: no stack, no replay.

The real scripts and the real lib.sh run in a temporary root. `docker`, `curl`, `make`, `timeout`,
`sleep`, `date +%s` and the replayer are faked, so nothing waits. $CALLS holds every call, so a
test can say what ran and in which order. $CDC_EVENTS is what bronze answers for the events
committed inside the window."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
REAL_DATE = shutil.which("date")
REAL_SLEEP = shutil.which("sleep")

FAKE_DOCKER = r"""#!/usr/bin/env bash
echo "docker $*" >>"$CALLS"
case "$*" in
  *"ps -q airflow-scheduler"*) ;;
  *"ps -q "*) echo abc123 ;;
  inspect*) echo healthy ;;
  *"restart postgres-oltp"*) touch "$STATE/restarted" ;;
  *"stop kafka"*) touch "$STATE/stopped" ;;
  *"start kafka"*) touch "$STATE/started" ;;
  *" exec -T kafka "*) echo "oltp.shop.orders:0:5" ;;
  *" exec -T postgres-oltp "*)
    case "$*" in
      *"active and active_pid"*) echo t ;;
      *"select active from"*)
        if [ -e "$STATE/stopped" ] && [ ! -e "$STATE/started" ]; then echo f; else echo t; fi ;;
      *"pg_current_wal_lsn(), restart_lsn"*) echo 80000000 ;;
      *"pg_current_wal_lsn(), confirmed_flush_lsn"*) echo 100 ;;
      *"coalesce(active_pid"*) echo 11 ;;
      *confirmed_flush_lsn*) echo 0/1 ;;
      *) echo "5 k" ;;
    esac ;;
  *" exec -T trino "*)
    case "$*" in
      *source_ts_ms*) echo "$CDC_EVENTS" ;;
      *"max(kafka_offset) + 1 as varchar"*) echo "oltp.shop.orders:0:5" ;;
      *"having count(*) >"*) echo 0 ;;
      *) echo "5 k" ;;
    esac ;;
esac
"""

# The REST APIs: the replayer is not there, the connector reports RUNNING, the alerts are quiet
# until the fault and firing afterwards. STOP and resume of the connector move the same marks as
# the stop and start of Kafka.
FAKE_CURL = r"""#!/usr/bin/env bash
echo "curl $*" >>"$CALLS"
case "$*" in
  *:8000/health*) exit 7 ;;
  *shop-connector/stop) touch "$STATE/stopped" ;;
  *shop-connector/resume) touch "$STATE/started" ;;
  *connectors/shop-connector/status*)
    echo '{"connector": {"state": "RUNNING"}, "tasks": [{"state": "RUNNING"}]}' ;;
  *api/v1/alerts*)
    if [ -e "$STATE/restarted" ]; then
      echo '{"data": {"alerts": [{"labels": {"alertname": "ContainerRestarting"},' \
        '"state": "firing"}]}}'
    elif [ -e "$STATE/stopped" ]; then
      echo '{"data": {"alerts": [' \
        '{"labels": {"alertname": "ConnectorNotRunning"}, "state": "firing"},' \
        '{"labels": {"alertname": "SlotWalRetainedHigh"}, "state": "firing"}]}}'
    else echo '{"data": {"alerts": []}}'; fi ;;
  *api/v1/query*) echo '{"data": {"result": []}}' ;;
  *) exit 7 ;;
esac
"""

# replay_burst runs `timeout --foreground <seconds> .venv/bin/python ...`: 124 means the burst was
# still playing at its limit. The 120 s burst of kafka-down.sh lives until Kafka is started again.
FAKE_TIMEOUT = r"""#!/usr/bin/env bash
echo "timeout $*" >>"$CALLS"
if [ "$2" = 120 ]; then
  for _ in $(seq 200); do
    [ -e "$STATE/started" ] && break
    "$REAL_SLEEP" 0.05
  done
fi
touch "$STATE/burst-ended"
[ -z "${BURST_FAIL:-}" ] || exit 1
exit 124
"""

# `sleep $KAFKA_DOWN` is the outage, it moves the fake clock.
FAKE_SLEEP = r"""#!/usr/bin/env bash
[ "$1" != "${KAFKA_DOWN:-}" ] || touch "$STATE/outage-over"
"""

# $BASH_ENV of the script: the 15 s steps of the hold in connect-pause.sh pass in no time, as
# only the shell itself can move its SECONDS, and the first one ends the outage.
FAKE_HOLD = r"""sleep() {
  if [ "$1" = 15 ]; then
    SECONDS=$((SECONDS + 15))
    : >"$STATE/outage-over"
  else
    command sleep "$@"
  fi
}
"""

# A clock that moves with the scenario, so a mark taken too early or too late gives another bound:
# 50 before the fault, 100 once it happened, 150 once a burst has played during it, 200 after the
# outage (kafka-down, connect-pause) or the burst (postgres-restart), 300 once Kafka or the
# connector was started again.
FAKE_DATE = r"""#!/usr/bin/env bash
[ "$*" = +%s ] || exec "$REAL_DATE" "$@"
if [ -e "$STATE/started" ]; then echo 300
elif [ -e "$STATE/outage-over" ]; then echo 200
elif [ -e "$STATE/stopped" ]; then
  if [ -e "$STATE/burst-ended" ]; then echo 150; else echo 100; fi
elif [ -e "$STATE/restarted" ]; then
  if [ -e "$STATE/burst-ended" ]; then echo 200; else echo 100; fi
else echo 50; fi
"""


def run_script(
    tmp_path: Path, script: str, cdc_events: str = "7", **env: str
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    root = tmp_path / "root"
    (root / "scripts" / "chaos").mkdir(parents=True)
    for name in (f"chaos/{script}", "chaos/lib.sh", "reconcile_sql.py"):
        shutil.copy(REPO / "scripts" / name, root / "scripts" / name)
    shutil.copytree(REPO / "contracts" / "silver", root / "contracts" / "silver")
    shutil.copytree(
        REPO / "airflow" / "dags" / "lakehouse", root / "airflow" / "dags" / "lakehouse"
    )
    (root / ".env").write_text("OLTP_USER=user\nOLTP_DB=db\n")
    (root / ".venv" / "bin").mkdir(parents=True)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.mkdir()
    for path, body in (
        (bin_dir / "docker", FAKE_DOCKER),
        (bin_dir / "curl", FAKE_CURL),
        (bin_dir / "timeout", FAKE_TIMEOUT),
        (bin_dir / "sleep", FAKE_SLEEP),
        (bin_dir / "date", FAKE_DATE),
        (bin_dir / "make", '#!/usr/bin/env bash\necho "make $*" >>"$CALLS"\n'),
        (root / ".venv" / "bin" / "python", "#!/usr/bin/env bash\n"),
    ):
        path.write_text(body)
        path.chmod(0o755)
    (tmp_path / "hold.sh").write_text(FAKE_HOLD)
    calls = tmp_path / "calls"
    calls.touch()
    scratch = tmp_path / "tmp"
    scratch.mkdir()
    assert REAL_DATE and REAL_SLEEP
    result = subprocess.run(
        ["bash", str(root / "scripts" / "chaos" / script)],
        capture_output=True,
        text=True,
        timeout=60,
        env={
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "CALLS": str(calls),
            "STATE": str(state),
            "TMPDIR": str(scratch),
            "REAL_DATE": REAL_DATE,
            "REAL_SLEEP": REAL_SLEEP,
            "CDC_EVENTS": cdc_events,
            "KAFKA_DOWN": "7",
            "CDC_WAIT": "0",
            "HOLD": "60",
            "BASH_ENV": str(tmp_path / "hold.sh"),
            **env,
        },
    )
    return result, calls.read_text().splitlines()


def position(calls: list[str], text: str) -> int:
    return next(i for i, call in enumerate(calls) if text in call)


def merged(calls: list[str]) -> bool:
    return any(call.startswith("make ") and call.endswith(" silver") for call in calls)


SCRIPTS = ["postgres-restart.sh", "kafka-down.sh", "connect-pause.sh"]


@pytest.mark.parametrize("script", SCRIPTS)
def test_no_event_through_cdc_is_inconclusive_before_silver(tmp_path: Path, script: str) -> None:
    result, calls = run_script(tmp_path, script, cdc_events="0")

    assert result.returncode == 1, result.stderr
    assert "inconclusive: " in result.stderr
    assert not any(line.startswith("ok:") for line in result.stdout.splitlines())
    assert not merged(calls)


@pytest.mark.parametrize("script", SCRIPTS)
def test_events_through_cdc_end_ok(tmp_path: Path, script: str) -> None:
    result, calls = run_script(tmp_path, script)

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[-1].startswith("ok:")
    assert merged(calls)
    query = position(calls, "source_ts_ms")
    assert query < next(i for i, c in enumerate(calls) if c.endswith(" silver"))
    # The window: from the restart to the end of the burst, or the time of the outage.
    assert "source_ts_ms >= 100000" in "\n".join(calls[query : query + 3])
    assert "source_ts_ms < 200000" in "\n".join(calls[query : query + 3])


def test_kafka_down_window_is_queried_after_kafka_is_back(tmp_path: Path) -> None:
    result, calls = run_script(tmp_path, "kafka-down.sh")

    assert result.returncode == 0, result.stderr
    assert "CDC events committed while Kafka was down: 7" in result.stdout
    assert position(calls, "stop kafka") < position(calls, "start kafka")
    assert position(calls, "start kafka") < position(calls, "source_ts_ms")


def test_a_failed_burst_is_not_ok_and_kafka_is_started(tmp_path: Path) -> None:
    result, calls = run_script(tmp_path, "kafka-down.sh", BURST_FAIL="1")

    assert result.returncode == 1, result.stderr
    assert "FAIL: the replay burst failed" in result.stderr
    assert not any(line.startswith("ok:") for line in result.stdout.splitlines())
    assert any("start kafka" in call for call in calls)
    assert not merged(calls)


def test_the_connector_is_resumed_before_an_empty_window_fails(tmp_path: Path) -> None:
    result, calls = run_script(tmp_path, "connect-pause.sh", cdc_events="0")

    assert result.returncode == 1, result.stderr
    assert "no CDC event committed while the connector was stopped" in result.stderr
    assert position(calls, "shop-connector/resume") < position(calls, "source_ts_ms")


def test_the_backlog_is_waited_for_before_bronze_is_compared_with_kafka(tmp_path: Path) -> None:
    # Right after a resume Connect may not have produced the backlog yet: bronze would equal the
    # old ends of Kafka and the window would still be empty.
    result, calls = run_script(tmp_path, "connect-pause.sh")

    assert result.returncode == 0, result.stderr
    resume = position(calls, "shop-connector/resume")
    ends = next(i for i in range(resume, len(calls)) if "kafka-get-offsets" in calls[i])
    assert resume < position(calls, "source_ts_ms") < ends
