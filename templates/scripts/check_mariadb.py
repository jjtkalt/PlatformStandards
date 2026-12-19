"""Wait for MariaDB before Gunicorn starts. Uses scripts/<app>_env.py DB connection."""

import sys
import time

from app_env import get_app_db_connection  # rename import per app


def check_connection():
    conn = None
    try:
        conn = get_app_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SHOW DATABASES;")
            cursor.fetchall()
        print("MariaDB connection and query successful.")
        return True
    except Exception as exc:
        print(f"Waiting for MariaDB... ({exc})")
        return False
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    for _ in range(10):
        if check_connection():
            sys.exit(0)
        time.sleep(2)
    sys.exit(1)
