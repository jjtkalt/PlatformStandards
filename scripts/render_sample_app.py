#!/usr/bin/env python3
"""Render the python-wsgi-opensuse templates into a minimal sample app repository.

Used by PlatformStandards' own CI and tests to prove the templates fit together: the
rendered tree must pass scripts/check_conformance.py and build with rpmbuild.

Usage:
    python3 scripts/render_sample_app.py OUTPUT_DIR [--slug demo] [--version 1.0.0]
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"

FAKE_HASH = "--hash=sha256:" + "0" * 64

# Template path (relative to templates/) -> output path; APP_SLUG is substituted after.
RENAMES = {
    "packaging/app.service": "packaging/APP_SLUG.service",
    "packaging/app.spec": "packaging/APP_SLUG.spec",
    "packaging/nginx-app.conf": "packaging/APP_SLUG.conf",
}

STUBS = {
    "README.md": (
        "# Demo\n\nSample app rendered from PlatformStandards templates.\n\n"
        "Aligned to PlatformStandards v1.0\n"
    ),
    "CHANGELOG.md": "# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-12-19\n\n- Initial.\n",
    "SECURITY.md": "# Security\n\nReport vulnerabilities via GitHub private reporting.\n",
    "LICENSE": "GNU GENERAL PUBLIC LICENSE Version 3 (placeholder for the sample)\n",
    ".env.example": (
        "FLASK_ENV=production\nDB_HOST=127.0.0.1\nDB_PORT=3306\nDB_NAME=demo\n"
        "DB_USER=demo\nDB_PASS=\nADMIN_USERNAME=admin\nADMIN_PASSWORD=\n"
    ),
    "wsgi.py": "from app import create_app\n\napp = create_app()\n",
    "app/__init__.py": (
        "from flask import Flask\n\n\ndef create_app():\n"
        "    app = Flask(__name__)\n"
        "    from app.health import bp as health_bp\n\n"
        "    app.register_blueprint(health_bp)\n"
        "    return app\n"
    ),
    "app/version.py": '__version__ = "0.0.0"\n',
    "migrations/001_initial.sql": (
        "CREATE TABLE IF NOT EXISTS roles (id INT AUTO_INCREMENT PRIMARY KEY,\n"
        "  name VARCHAR(64) NOT NULL UNIQUE);\n"
    ),
    "tests/test_smoke.py": "def test_placeholder():\n    assert True\n",
    "requirements.txt": f"flask==3.1.0 \\\n    {FAKE_HASH}\n",
    "requirements-dev.txt": f"ruff==0.17.8 \\\n    {FAKE_HASH}\n",
}


def render(output: Path, slug: str) -> None:
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)

    for src in sorted(TEMPLATES.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(TEMPLATES).as_posix()
        rel = RENAMES.get(rel, rel).replace("APP_SLUG", slug)
        dest = output / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            text = src.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            shutil.copy2(src, dest)
            continue
        text = (
            text.replace("APP_SLUG", slug)
            .replace("APP_NAME", slug.title())
            .replace("APP_HOSTNAME", f"{slug}.example.org")
        )
        dest.write_text(text, encoding="utf-8")
        dest.chmod(src.stat().st_mode)

    for rel, content in STUBS.items():
        dest = output / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")

    shutil.copy2(ROOT / "docs" / "DEPLOYMENT.md", output / "docs" / "DEPLOYMENT.md")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output", type=Path)
    parser.add_argument("--slug", default="demo")
    args = parser.parse_args(argv)
    render(args.output, args.slug)
    print(f"Rendered sample app '{args.slug}' to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
