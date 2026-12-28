"""Fixed container commands. Never print source values or connection strings."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def execute(file):
    result = subprocess.run([sys.executable, "-B", file], cwd=ROOT, check=False,
                            stderr=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError(f"{file} failed with exit code {result.returncode}")

def main(action):
    if action == "refresh":
        execute("etl/run.py")
    if action in ("refresh", "analytics"):
        for file in ("analysis", "workbook", "report", "verify"):
            execute(f"analytics/{file}.py")
    if action == "verify":
        for file in ("database/verify.py", "orchestration/tasks.py"):
            if file.endswith("tasks.py"):
                result = subprocess.run([sys.executable, "-B", file, "verify"], cwd=ROOT)
                if result.returncode:
                    raise RuntimeError("Warehouse checks failed")
            else:
                execute(file)
        execute("analytics/verify.py")
    if action == "replay":
        execute("etl/test_replay.py")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("refresh", "analytics", "verify", "replay"))
    try:
        main(parser.parse_args().action)
    except Exception as error:
        print(f"Container job failed: {type(error).__name__}. See aggregate stage logs.", file=sys.stderr)
        sys.exit(1)
