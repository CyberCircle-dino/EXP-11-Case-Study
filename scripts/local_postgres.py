"""Optional Windows development PostgreSQL, isolated in .runtime (no Docker required).

Run with backend's Python environment. Production/deployed use is out of scope.
"""
import argparse
import json
import os
import secrets
import subprocess
from pathlib import Path

import psycopg
from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".runtime"
BIN = RUNTIME / "node_modules/@embedded-postgres/windows-x64/native/bin"
DATA = RUNTIME / "pgdata"
STATE = RUNTIME / "local-db.json"


def run(args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, creationflags=subprocess.CREATE_NO_WINDOW, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "stop"])
    args = parser.parse_args()
    if os.name != "nt":
        raise SystemExit("This helper is for Windows. Use compose.yaml on other platforms.")
    RUNTIME.mkdir(exist_ok=True)
    if args.action == "stop":
        if (DATA / "postmaster.pid").exists():
            run([BIN / "pg_ctl.exe", "-D", DATA, "-m", "fast", "-w", "stop"])
        return
    if not (BIN / "initdb.exe").exists():
        run(["npm.cmd", "install", "--prefix", RUNTIME, "--no-save", "@embedded-postgres/windows-x64@17.7.0-beta.16"])
    if STATE.exists():
        config = json.loads(STATE.read_text())
    else:
        if (ROOT / "backend/.env").exists():
            raise SystemExit("backend/.env already exists. Use your configured database or move it before first local setup.")
        config = {"password": secrets.token_urlsafe(32), "port": 55432, "encryption_key": Fernet.generate_key().decode()}
        STATE.write_text(json.dumps(config))
    if not (DATA / "PG_VERSION").exists():
        pwfile = RUNTIME / "pg-password.tmp"
        pwfile.write_text(config["password"])
        try:
            run([BIN / "initdb.exe", "-D", DATA, "-U", "oliver", "--auth=scram-sha-256", f"--pwfile={pwfile}", "--encoding=UTF8", "--locale=C"])
        finally:
            pwfile.unlink(missing_ok=True)
    if not (DATA / "postmaster.pid").exists():
        run([BIN / "pg_ctl.exe", "-D", DATA, "-l", RUNTIME / "postgres.log", "-o", f'-p {config["port"]} -h 127.0.0.1', "-w", "start"])
    with psycopg.connect(host="127.0.0.1", port=config["port"], user="oliver", password=config["password"], dbname="postgres", autocommit=True) as conn:
        for name in ("oliver", "oliver_test"):
            if not conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone():
                conn.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name)))
    env_path = ROOT / "backend/.env"
    if not env_path.exists():
        env_path.write_text(f'DATABASE_URL=postgresql+psycopg://oliver:{config["password"]}@127.0.0.1:{config["port"]}/oliver\nAPI_CONFIG_ENCRYPTION_KEY={config["encryption_key"]}\n', encoding="utf-8")
    print(f'Local PostgreSQL ready on 127.0.0.1:{config["port"]}; credentials stored only in ignored local files.')


if __name__ == "__main__":
    main()
