"""Read-only host checks for a running Compose deployment; writes aggregate evidence."""
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PREFIX = ["wsl", "-d", "Ubuntu-24.04", "-u", "root", "--"] if os.name == "nt" else []
COMPOSE = PREFIX + ["docker", "compose"]

def command(*args):
    result = subprocess.run(COMPOSE + list(args), cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=300)
    if result.returncode:
        raise RuntimeError(f"Compose check failed: {args[0]}. Inspect private container logs.")
    return result.stdout

def main():
    command("config", "--quiet")
    checks = []
    def passed(name):
        checks.append({"test": name, "result": "pass"})
    passed("compose configuration")
    states = [json.loads(row) for row in command("ps", "--format", "json").splitlines() if row]
    services = {row["Service"]: row for row in states}
    for name in ("postgres", "airflow", "dashboard"):
        if services[name]["State"] != "running" or services[name].get("Health") != "healthy":
            raise ValueError(f"{name} is not healthy")
        passed(name + " healthy")
    dashboard = services["dashboard"]
    env = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line:
            name, value = line.split("=", 1)
            env[name] = value
    for port, path in ((env.get("DASHBOARD_PORT", "8502"), "/_stcore/health"),
                       (env.get("AIRFLOW_PORT", "8081"), "/api/v2/monitor/health")):
        with urllib.request.urlopen(f"http://localhost:{port}{path}", timeout=15) as response:
            if response.status != 200:
                raise ValueError("HTTP health check failed")
            data = response.read()
        if "monitor" in path:
            health = json.loads(data)
            for component in ("metadatabase", "scheduler", "dag_processor"):
                if health.get(component, {}).get("status") != "healthy":
                    raise ValueError("Airflow component unhealthy: " + component)
        passed(path)
    output = command("exec", "-T", "dashboard", "python", "-c",
                     "import sys;sys.path.insert(0,'app');from data import load;meta,tables=load();print(len(tables['warehouse_checks']))")
    if output.strip() != "27":
        raise ValueError("Dashboard aggregate quality gate failed")
    passed("dashboard hash, publication and privacy gates")
    output = command("exec", "-T", "dashboard", "python", "-c",
                     "import os;from pathlib import Path;assert not Path('raw').exists();assert not os.getenv('STRESS_DSN');assert not (Path('.runtime/phase5')/Path('.runtime/phase5/CURRENT').read_text().strip()).exists();print('aggregate-only')")
    if output.strip() != "aggregate-only":
        raise ValueError("Dashboard isolation failed")
    passed("dashboard has no raw survey mount, warehouse rows or database credentials")
    output = command("exec", "-T", "airflow", "/home/airflow/.local/bin/airflow",
                     "dags", "list-import-errors", "--output", "json")
    if not output.strip().endswith("[]"):
        raise ValueError("DAG import errors; inspect Airflow privately")
    passed("Airflow DAG import")
    folder = ROOT / "docker/evidence"
    folder.mkdir(exist_ok=True)
    report = {"utc": dt.datetime.now(dt.UTC).isoformat(), "checks": checks,
              "deployment": "Ubuntu-24.04 WSL Docker Engine; independent Compose volumes"}
    (folder / "health.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: {len(checks)} Compose health and isolation checks.")

if __name__ == "__main__":
    main()
