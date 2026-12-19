"""Nightly MariaDB dump with retention (core OPERATIONS.md).

Run by APP_SLUG-backup.service. Writes BACKUP_DIR/APP_SLUG-YYYYmmddTHHMMSSZ.sql.gz and
deletes dumps older than BACKUP_RETENTION_DAYS. Credentials go to mariadb-dump through a
temporary defaults file (never on the command line, where `ps` would show them).

The secrets file (/etc/APP_SLUG/secrets) is backed up separately by ops tooling, not
alongside the dumps (profile §3). Copy dumps off-host; a backup on the same disk is not a
backup.
"""

import gzip
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from app_env import load_app_dotenv  # noqa: E402  # rename module per app

APP_SLUG = "APP_SLUG"  # replace


def main():
    load_app_dotenv()
    backup_dir = Path(os.environ.get("BACKUP_DIR", f"/var/backups/{APP_SLUG}"))
    retention_days = int(os.environ.get("BACKUP_RETENTION_DAYS", "14"))
    backup_dir.mkdir(mode=0o750, parents=True, exist_ok=True)

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = backup_dir / f"{APP_SLUG}-{stamp}.sql.gz"
    partial = target.with_suffix(".gz.partial")

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as defaults:
        os.chmod(defaults.name, 0o600)
        defaults.write(
            "[client]\n"
            f"host={os.environ.get('DB_HOST', '127.0.0.1')}\n"
            f"port={os.environ.get('DB_PORT', '3306')}\n"
            f"user={os.environ['DB_USER']}\n"
            f"password={os.environ['DB_PASS']}\n"
        )
    try:
        cmd = [
            "mariadb-dump",
            f"--defaults-extra-file={defaults.name}",
            "--single-transaction",
            "--routines",
            "--triggers",
            "--events",
            "--hex-blob",
            os.environ["DB_NAME"],
        ]
        with (
            subprocess.Popen(cmd, stdout=subprocess.PIPE) as dump,
            gzip.open(partial, "wb") as out,
        ):
            shutil.copyfileobj(dump.stdout, out)
        if dump.returncode != 0:
            partial.unlink(missing_ok=True)
            print(f"mariadb-dump failed (exit {dump.returncode})", file=sys.stderr)
            return dump.returncode
        os.chmod(partial, 0o640)
        partial.rename(target)
    finally:
        os.unlink(defaults.name)

    cutoff = time.time() - retention_days * 86400
    for old in backup_dir.glob(f"{APP_SLUG}-*.sql.gz"):
        if old.stat().st_mtime < cutoff:
            old.unlink()
            print(f"Pruned {old.name}")

    print(f"Backup written: {target} ({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
