"""Generate local Compose credentials without printing them or modifying existing files."""
from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
path = root / ".env"
if path.exists():
    raise SystemExit(".env already exists; kept unchanged.")
values = {name: secrets.token_hex(24) for name in (
    "POSTGRES_PASSWORD", "STRESS_DB_PASSWORD", "AIRFLOW_DB_PASSWORD", "AIRFLOW_JWT_SECRET"
)}
values.update(DASHBOARD_PORT="8502", AIRFLOW_PORT="8081")
with path.open("x", encoding="utf-8", newline="\n") as stream:
    for name, value in values.items():
        stream.write(f"{name}={value}\n")
path.chmod(0o600)
print("Created private .env. Keep it out of Git. Dashboard: 8502; Airflow: 8081.")
