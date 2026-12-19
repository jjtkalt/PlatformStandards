"""Health endpoint for uptime monitors and post-deploy checks (core OPERATIONS.md).

Copy to app/health.py and register in create_app():

    from app.health import bp as health_bp
    app.register_blueprint(health_bp)

Replace get_db_connection with the app's own connection helper. Exempt the route from
login requirements and CSRF; keep it cheap (one trivial query, no writes).
"""

from flask import Blueprint, jsonify

from app.version import __version__

bp = Blueprint("health", __name__)


def get_db_connection():  # replace with the app's DB helper
    raise NotImplementedError


@bp.get("/healthz")
def healthz():
    try:
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        finally:
            conn.close()
    except Exception:
        # Do not leak exception details on a public endpoint; they are in the logs.
        return jsonify(status="error", db="unavailable", version=__version__), 503
    return jsonify(status="ok", db="ok", version=__version__), 200
