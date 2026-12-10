"""Migrate and test against a separate *_test database, never the development database."""
import os
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import make_url

root = Path(__file__).resolve().parents[1]
env = os.environ.copy()
url = env.get("TEST_DATABASE_URL")
if not url:
    development = dotenv_values(root / "backend/.env").get("DATABASE_URL")
    if not development:
        raise SystemExit("Set TEST_DATABASE_URL, or start scripts/local_postgres.py first.")
    parsed = make_url(development)
    url = parsed.set(database=f"{parsed.database}_test").render_as_string(hide_password=False)
if not make_url(url).database.endswith("_test"):
    raise SystemExit("Refusing to run destructive test fixtures: database name must end with _test.")
env["DATABASE_URL"] = env["TEST_DATABASE_URL"] = url
subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=root / "backend", env=env, check=True)
subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=root / "backend", env=env, check=True)
