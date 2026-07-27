# Platform Standards — Agent Index

When working on a WSGI app that follows this platform, read these files **in order**:

1. [docs/STANDARDS.md](docs/STANDARDS.md) — mandatory checklist
2. [ARCHITECTURE-DECISIONS.md](ARCHITECTURE-DECISIONS.md) — rationale
3. [docs/ERROR_PAGES.md](docs/ERROR_PAGES.md) — branded errors (client + Flask + Nginx)
4. [docs/CI.md](docs/CI.md) — GitHub Actions workflows
5. [templates/](templates/) — copy-paste starters

## Non-negotiables

| Area | Rule |
|------|------|
| Install root | `/opt/<app>/` |
| Config | `/etc/<app>/<app>.conf` + `/etc/<app>/secrets` + project `.env` for dev |
| Migrations | `migrations/*.sql` + `scripts/migrate.py` + `ensure_secret_key()` + `ensure_bootstrap_admin()` |
| Pre-start | `sync_requirements.py`, `check_mariadb.py`, `migrate.py` |
| WSGI | `wsgi:app` on unix socket `/run/<app>/<app>.sock` |
| CSS | `app/static/css/base.css` with shared tokens |
| Errors | Branded pages via **three layers** (client → Flask handlers → Nginx `static/errors/`) — [docs/ERROR_PAGES.md](docs/ERROR_PAGES.md) |
| User manual | `app/static/manual.html` at `/manual.html` (Nginx alias; not Gunicorn) |
| Dev docs | `README`, `CHANGELOG`, `SECURITY`, `docs/DEPLOYMENT.md` |
| Tests | Integration-first; mock email/SMTP only |
| Lint/format | **Ruff** (lint + format), config in `pyproject.toml`; pre-commit + CI `lint` job — see [docs/LINTING.md](docs/LINTING.md) |
| CI | **Required** `.github/workflows/ci-tests.yml` (`lint` + `test` jobs); optional `release-rpm.yml` — see [docs/CI.md](docs/CI.md) |
| TLS | HTTPS on origin; Cloudflare Full (strict); `<app>-cloudflare-ip.conf` + daily updater timer pulled in by master unit |
| Nginx rate limit | `limit_req` on `location /` only (default 5r/s, burst 20); zone in http context; needs real-IP — see STANDARDS §6 |
| Package | RPM spec for openSUSE when deploying to CVG infrastructure |
| Packaged timers | List on master `<app>.service` `Before=` / `Requires=`; do not separately enable each timer |

## Explicit exclusions

- Do **not** change business logic during platform-only tasks.
- Do **not** use Flask-Migrate in production startup paths.
- Do **not** terminate TLS only at Cloudflare with HTTP origin.

## Reference implementations (2026-06)

- **CVGBudget** — PyMySQL app, manual, RPM, migrations
- **CVGReimbursement** — SQLAlchemy app, integration tests, workers/timers, branded error pages (ADR-016)
- **OS-Pariah-Portal** — dev doc depth, GitHub CI + release RPM workflows (do not change without request)

## Prompt for new projects

See [prompts/bootstrap-new-app.md](prompts/bootstrap-new-app.md).
