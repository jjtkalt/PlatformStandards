"""Apply numbered SQL migrations tracked in schema_versions.

Copy to scripts/migrate.py and replace:
  - import from your scripts/<app>_env module
  - LOCK_NAME and the banner print string
  - ensure_bootstrap_admin() table/column names if your schema differs

MariaDB commits DDL implicitly, so a migration file is NOT atomic: if statement 3 of 5
fails, statements 1-2 stay applied and the file is not recorded. Keep each file to one
logical change and prefer re-runnable statements (CREATE TABLE IF NOT EXISTS,
ADD COLUMN IF NOT EXISTS) so a fixed file can be re-run. Follow expand/contract
(profile §4) so the previous release keeps working against the new schema.
"""

import glob
import hashlib
import os
import sys

from werkzeug.security import generate_password_hash

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_SCRIPT_DIR)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from app_env import get_app_db_connection  # noqa: E402  # rename module per app
from ensure_secrets import ensure_secret_key  # noqa: E402

LOCK_NAME = "APP_SLUG_migrate"  # replace APP_SLUG; unique per database server
LOCK_TIMEOUT_SECONDS = 300
DEFAULT_DEV_PASSWORD = "changeme"


class MigrationError(Exception):
    """Raised for conditions that must stop the service from starting."""


def is_production():
    return os.environ.get("FLASK_ENV", "production").strip().lower() == "production"


def file_checksum(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def acquire_lock(conn):
    """Serialize migrations across app nodes sharing one database."""
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT GET_LOCK(%s, %s) AS acquired", (LOCK_NAME, LOCK_TIMEOUT_SECONDS)
        )
        row = cursor.fetchone()
    if not row or row["acquired"] != 1:
        raise MigrationError(
            f"Could not acquire migration lock {LOCK_NAME!r} within "
            f"{LOCK_TIMEOUT_SECONDS}s (another node is migrating?)."
        )


def release_lock(conn):
    with conn.cursor() as cursor:
        cursor.execute("SELECT RELEASE_LOCK(%s)", (LOCK_NAME,))


def init_migration_table(conn):
    with conn.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_versions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                version VARCHAR(255) NOT NULL UNIQUE,
                checksum CHAR(64) NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Upgrade trackers created before checksums were standard.
        cursor.execute(
            "ALTER TABLE schema_versions "
            "ADD COLUMN IF NOT EXISTS checksum CHAR(64) NULL AFTER version"
        )
    conn.commit()


def get_applied_migrations(conn):
    with conn.cursor() as cursor:
        cursor.execute("SELECT version, checksum FROM schema_versions")
        return {row["version"]: row["checksum"] for row in cursor.fetchall()}


def verify_checksum(conn, filename, recorded, current):
    """Fail when an already-applied file was edited (write a new migration instead)."""
    if recorded is None:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE schema_versions SET checksum = %s WHERE version = %s",
                (current, filename),
            )
        conn.commit()
        print(f"Recorded baseline checksum for {filename}.")
        return
    if recorded != current:
        raise MigrationError(
            f"{filename} changed after it was applied (checksum {recorded[:12]}… != "
            f"{current[:12]}…). Revert the edit and add a new migration file."
        )


def ensure_bootstrap_admin(conn):
    """Create the bootstrap admin user when missing (reads ADMIN_* from env)."""
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD") or ""

    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            print(f"Bootstrap admin {username!r} already exists; skipping.")
            return

        if not password or password == DEFAULT_DEV_PASSWORD:
            if is_production():
                raise MigrationError(
                    "ADMIN_PASSWORD is unset or the default in production. Set a strong "
                    "ADMIN_PASSWORD in /etc/APP_SLUG/APP_SLUG.conf and restart."
                )
            password = DEFAULT_DEV_PASSWORD
            print(f"WARNING: using development default password for {username!r}.")

        cursor.execute("SELECT id FROM roles WHERE name = %s", ("admin",))
        role_row = cursor.fetchone()
        if role_row is None:
            print("WARNING: admin role missing; cannot create bootstrap user.")
            return

        cursor.execute(
            """
            INSERT INTO users (username, full_name, password_hash, is_active, created_at)
            VALUES (%s, %s, %s, 1, UTC_TIMESTAMP())
            """,
            (username, f"Bootstrap {username}", generate_password_hash(password)),
        )
        cursor.execute(
            "INSERT INTO user_roles (user_id, role_id) VALUES (%s, %s)",
            (conn.insert_id(), role_row["id"]),
        )
    conn.commit()
    print(f"Bootstrap admin user {username!r} created.")


def apply_file(conn, file_path, filename, checksum):
    with open(file_path, encoding="utf-8") as handle:
        sql_script = handle.read()

    with conn.cursor() as cursor:
        cursor.execute(sql_script)
        # Drain every result set so an error in a later statement surfaces here.
        while cursor.nextset():
            pass
        cursor.execute(
            "INSERT INTO schema_versions (version, checksum) VALUES (%s, %s)",
            (filename, checksum),
        )
    conn.commit()


def apply_migrations():
    os.chdir(_PROJECT_ROOT)
    ensure_secret_key()
    conn = get_app_db_connection(multi_statements=True)
    locked = False
    try:
        acquire_lock(conn)
        locked = True
        init_migration_table(conn)
        applied = get_applied_migrations(conn)
        migration_files = sorted(glob.glob(os.path.join("migrations", "*.sql")))

        if not migration_files:
            print("No migration files found in the migrations/ directory.")
            return

        for file_path in migration_files:
            filename = os.path.basename(file_path)
            checksum = file_checksum(file_path)
            if filename in applied:
                verify_checksum(conn, filename, applied[filename], checksum)
                print(f"Skipping {filename} (already applied).")
                continue

            print(f"Applying migration: {filename}...")
            apply_file(conn, file_path, filename, checksum)
            print(f"Successfully applied {filename}.")

        ensure_bootstrap_admin(conn)
        print("Database is fully up to date!")
    except Exception as exc:
        print(f"CRITICAL ERROR: Migration failed: {exc}", file=sys.stderr)
        conn.rollback()
        raise SystemExit(1) from exc
    finally:
        if locked:
            release_lock(conn)
        conn.close()


if __name__ == "__main__":
    print("--- Application Database Migration Engine ---")
    apply_migrations()
