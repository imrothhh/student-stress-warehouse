"""Student stress Phase 6. Airflow imports no project or survey code during parsing."""

import os
import subprocess
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.sdk import DAG, Param, get_current_context, task
from airflow.timetables.interval import CronDataIntervalTimetable

ROOT = Path(os.environ.get("STRESS_PROJECT_ROOT", "/mnt/d/student-stress-warehouse"))
PYTHON = Path(os.environ.get("STRESS_PYTHON", str(ROOT / ".runtime/stress-p3/bin/python")))
ZONE = "Asia/Phnom_Penh"
START = pendulum.datetime(2026, 1, 1, tz=ZONE)
DEFAULTS = {
    "owner": "student-stress",
    "retries": 1,
    "retry_delay": timedelta(seconds=30),
    "execution_timeout": timedelta(minutes=12),
}


def invoke(action):
    # Only fixed arguments go to subprocess. Don't pass the Airflow environment
    # or log arbitrary errors, source answers or database connection strings.
    env = {
        "HOME": os.environ["HOME"],
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "PYTHONNOUSERSITE": "1",
        "PYTHONUNBUFFERED": "1",
    }
    for name in ("STRESS_DSN", "CLICKHOUSE_BINARY", "STRESS_DASHBOARD_MARKER_DIR"):
        if name in os.environ:
            env[name] = os.environ[name]
    command = [str(PYTHON), "-B"]
    if action == "production":
        command += ["etl/run.py"]
    elif action == "analytics":
        command += ["docker/manage.py", "analytics"]
    else:
        command += ["orchestration/tasks.py", action]
    print(f"Starting {action}", flush=True)
    result = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"{action} stopped with exit code {result.returncode}. Inspect task and aggregate run logs."
        )


@task(do_xcom_push=False)
def validate_sources():
    invoke("preflight")


@task(do_xcom_push=False)
def load_and_publish():
    # Keep the advisory lock, PostgreSQL transaction and publication protocol in one process.
    invoke("production")


@task(do_xcom_push=False)
def reconcile_warehouse():
    invoke("verify")


@task(do_xcom_push=False)
def refresh_analytics():
    invoke("analytics")


@task(do_xcom_push=False, retries=1, retry_delay=timedelta(seconds=15))
def validation_drill():
    context = get_current_context()
    scenario = context["params"]["scenario"]
    attempt = context["ti"].try_number
    if scenario == "reject" or (scenario == "recover" and attempt == 1):
        print("Training drill: validating an intentionally altered copy in WSL RAM.")
        invoke("invalid_copy")
    else:
        invoke("preflight")


@task(do_xcom_push=False)
def replay_history():
    invoke("replay")


with DAG(
    dag_id="student_stress_daily",
    schedule=CronDataIntervalTimetable("0 7 * * *", timezone=ZONE),
    start_date=START,
    catchup=False,
    is_paused_upon_creation=True,
    max_active_runs=1,
    dagrun_timeout=timedelta(minutes=45),
    default_args=DEFAULTS,
    tags=["student-stress", "phase6", "production"],
    description="Daily 07:00 Cambodia time. Validate pinned releases, run Phase 5 and verify the active ClickHouse warehouse.",
    doc_md="""### Student academic stress
One run checks the complete approved release set. Only missing batches are inserted.
Inspect **load_and_publish** for inserted counts and **reconcile_warehouse** for the
independent quality gate. The project is on drive D. Run the manual replay DAG
for failure drills. All production tasks must succeed.""",
) as daily:
    verified = reconcile_warehouse()
    validate_sources() >> load_and_publish() >> verified
    if os.environ.get("STRESS_REFRESH_ANALYTICS") == "1":
        verified >> refresh_analytics()


with DAG(
    dag_id="student_stress_replay",
    schedule=None,
    start_date=START,
    catchup=False,
    is_paused_upon_creation=True,
    max_active_runs=1,
    dagrun_timeout=timedelta(minutes=40),
    default_args=DEFAULTS,
    params={
        "scenario": Param(
            "recover",
            type="string",
            enum=["recover", "reject", "clean"],
            description="recover fails once then retries. reject fails both checks. clean skips fault injection.",
        )
    },
    tags=["student-stress", "phase6", "isolated-test"],
    description="Manual historical replay and validation drill in a temporary warehouse.",
) as replay:
    validation_drill() >> replay_history()
