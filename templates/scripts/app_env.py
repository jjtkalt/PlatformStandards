"""
Shared environment loading for CLI scripts.

Rename this file to scripts/<app>_env.py and set:
  _SYSTEM_CONF = "/etc/<app>/<app>.conf"
"""

import os
import sys

import pymysql
from dotenv import load_dotenv

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_SCRIPT_DIR)
_SYSTEM_CONF = "/etc/APP_SLUG/APP_SLUG.conf"  # replace APP_SLUG
_PROJECT_ENV = os.path.join(_PROJECT_ROOT, ".env")


def load_app_dotenv():
    """System config, secrets file, then project .env (setdefault; process env wins)."""
    from ensure_secrets import load_secrets_file, resolve_secrets_path  # noqa: PLC0415

    if os.path.exists(_SYSTEM_CONF):
        load_dotenv(_SYSTEM_CONF)
    load_secrets_file(resolve_secrets_path())
    load_dotenv(_PROJECT_ENV)


def get_app_db_connection(*, multi_statements=False):
    load_app_dotenv()
    kwargs = {
        "host": os.environ.get("DB_HOST", "127.0.0.1"),
        "user": os.environ.get("DB_USER", "appuser"),
        "password": os.environ.get("DB_PASS", ""),
        "database": os.environ.get("DB_NAME", "appdb"),
        "port": int(os.environ.get("DB_PORT", "3306")),
        "charset": "utf8mb4",
        "cursorclass": pymysql.cursors.DictCursor,
    }
    if multi_statements:
        from pymysql.constants import CLIENT

        kwargs["client_flag"] = CLIENT.MULTI_STATEMENTS
    return pymysql.connect(**kwargs)


def ensure_project_root_on_path():
    if _PROJECT_ROOT not in sys.path:
        sys.path.insert(0, _PROJECT_ROOT)
