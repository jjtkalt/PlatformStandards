# Platform Standards — Agent Index

When working on a WSGI app that follows this platform, read these files **in order**:

1. [docs/STANDARDS.md](docs/STANDARDS.md) — mandatory checklist
2. [ARCHITECTURE-DECISIONS.md](ARCHITECTURE-DECISIONS.md) — rationale
3. [docs/CI.md](docs/CI.md) — GitHub Actions workflows
4. [templates/](templates/) — copy-paste starters

## Non-negotiables

| Area | Rule |
|------|------|
| Install root | `/opt/<app>/` |
| Config | `/etc/<app>/<app>.conf` + `/etc/<app>/secrets` + project `.env` for dev |
| Migrations | `migrations/*.sql` + `scripts/migrate.py` + `ensure_secret_key()` + `ensure_bootstrap_admin()` |
| Pre-start | `sync_requirements.py`, `check_mariadb.py`, `migrate.py` |
| WSGI | `wsgi:app` on unix socket `/run/<app>/<app>.sock` |
| CSS | `app/static/css/base.css` with shared tokens |
| User manual | Tabbed `manual.html` at `/manual.html` |
| Dev docs | `README`, `CHANGELOG`, `SECURITY`, `docs/DEPLOYMENT.md` |
| Tests | Integration-first; mock email/SMTP only |
| Lint/format | **Ruff** (lint + format), config in `pyproject.toml`; pre-commit + CI `lint` job — see [docs/LINTING.md](docs/LINTING.md) |
| CI | **Required** `.github/workflows/ci-tests.yml` (`lint` + `test` jobs); optional `release-rpm.yml` — see [docs/CI.md](docs/CI.md) |
| TLS | HTTPS on origin; Cloudflare Full (strict); `<app>-cloudflare-ip.conf` + daily updater timer pulled in by master unit |
| Package | RPM spec for openSUSE when deploying to CVG infrastructure |
| Packaged timers | List on master `<app>.service` `Before=` / `Requires=`; do not separately enable each timer |

## Explicit exclusions

- Do **not** change business logic during platform-only tasks.
- Do **not** use Flask-Migrate in production startup paths.
- Do **not** terminate TLS only at Cloudflare with HTTP origin.

## Reference implementations (2026-06)

- **CVGBudget** — PyMySQL app, manual, RPM, migrations
- **CVGReimbursement** — SQLAlchemy app, integration tests, workers/timers
- **OS-Pariah-Portal** — dev doc depth, GitHub CI + release RPM workflows (do not change without request)

## Prompt for new projects

See [prompts/bootstrap-new-app.md](prompts/bootstrap-new-app.md).
