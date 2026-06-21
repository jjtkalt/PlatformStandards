"""Apply numbered SQL migrations tracked in schema_versions.

Copy to scripts/migrate.py and replace:
  - import from your scripts/<app>_env module
  - banner print string
  - ensure_bootstrap_admin() table/column names if your schema differs
"""
import glob
import os
import sys

from werkzeug.security import generate_password_hash

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_SCRIPT_DIR)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from app_env import get_app_db_connection  # noqa: E402  # rename module per app
from ensure_secrets import ensure_secret_key  # noqa: E402


def init_migration_table(conn):
    with conn.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_versions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                version VARCHAR(255) NOT NULL UNIQUE,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    conn.commit()


def get_applied_migrations(conn):
    with conn.cursor() as cursor:
        cursor.execute("SELECT version FROM schema_versions")
        return {row["version"] for row in cursor.fetchall()}


def ensure_bootstrap_admin(conn):
    """Create the bootstrap admin user when missing (reads ADMIN_* from env)."""
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD") or "changeme"

    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            print(f"Bootstrap admin {username!r} already exists; skipping.")
            return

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


def apply_migrations():
    os.chdir(_PROJECT_ROOT)
    ensure_secret_key()
    conn = get_app_db_connection(multi_statements=True)
    try:
        init_migration_table(conn)
        applied = get_applied_migrations(conn)
        migration_files = sorted(glob.glob(os.path.join("migrations", "*.sql")))

        if not migration_files:
            print("No migration files found in the migrations/ directory.")
            return

        for file_path in migration_files:
            filename = os.path.basename(file_path)
            if filename in applied:
                print(f"Skipping {filename} (already applied).")
                continue

            print(f"Applying migration: {filename}...")
            with open(file_path, encoding="utf-8") as handle:
                sql_script = handle.read()

            with conn.cursor() as cursor:
                cursor.execute(sql_script)
                cursor.execute(
                    "INSERT INTO schema_versions (version) VALUES (%s)", (filename,)
                )
            conn.commit()
            print(f"Successfully applied {filename}.")

        ensure_bootstrap_admin(conn)
        print("Database is fully up to date!")
    except Exception as exc:
        print(f"CRITICAL ERROR: Migration failed: {exc}")
        conn.rollback()
        raise SystemExit(1) from exc
    finally:
        conn.close()


if __name__ == "__main__":
    print("--- Application Database Migration Engine ---")
    apply_migrations()
