# Platform Standards — Agent Index

When working on an application that follows this platform, read these **in order**:

1. [docs/STANDARDS.md](docs/STANDARDS.md) — entry point (core + profile + overlay)
2. [docs/core/CORE.md](docs/core/CORE.md) — any-stack requirements (C1–C13)
3. [docs/profiles/python-wsgi-opensuse.md](docs/profiles/python-wsgi-opensuse.md) — Flask/RPM/openSUSE profile (§1–§13)
4. [ARCHITECTURE-DECISIONS.md](ARCHITECTURE-DECISIONS.md) — rationale (ADR-001 … ADR-024)
5. Topic guides: [GITHUB](docs/core/GITHUB.md), [SUPPLY-CHAIN](docs/core/SUPPLY-CHAIN.md), [DELIVERY](docs/core/DELIVERY.md), [OPERATIONS](docs/core/OPERATIONS.md), [GOVERNANCE](docs/core/GOVERNANCE.md), [CI](docs/CI.md), [LINTING](docs/LINTING.md), [TESTING](docs/TESTING.md), [ERROR_PAGES](docs/ERROR_PAGES.md)
6. [templates/](templates/) — copy-paste starters

Verify an app with `python3 scripts/check_conformance.py <app-path>`.

## Non-negotiables (python-wsgi-opensuse profile)

| Area | Rule |
|------|------|
| Install root | `/opt/<app>/` (root-owned, read-only to the app user) |
| Config | `/etc/<app>/<app>.conf` + `/etc/<app>/secrets` + project `.env` for dev |
| Migrations | `migrations/*.sql` + `scripts/migrate.py` (advisory lock, checksums) + `ensure_secret_key()` + `ensure_bootstrap_admin()` (refuses default password in production); expand/contract |
| Dependencies | `requirements.in` → hash-locked `requirements.txt`; `--require-hashes` everywhere |
| Pre-start | `sync_requirements.py` (`ExecStartPre=+`), `check_mariadb.py`, `migrate.py` |
| systemd | Hardening directives, start limits; packaged timers on master `Before=` / `Requires=` |
| WSGI | `wsgi:app` on unix socket `/run/<app>/<app>.sock`; `GET /healthz` |
| CSS | `app/static/css/base.css` with shared tokens |
| Errors | Three layers (client → Flask handlers → Nginx `static/errors/`) — [docs/ERROR_PAGES.md](docs/ERROR_PAGES.md) |
| User manual | `app/static/manual.html` at `/manual.html` (Nginx alias; not Gunicorn) |
| Dev docs | `README` (with `Aligned to PlatformStandards vX.Y`), `CHANGELOG`, `SECURITY`, `docs/DEPLOYMENT.md`, `docs/OPERATIONS.md` |
| Tests | Integration-first with coverage; mock email/SMTP only |
| Lint/format | **Ruff** 0.17.8, one pinned version in pre-commit, `requirements-dev.in`, CI |
| CI | `ci-tests.yml` (`lint`, `test`, `migrate`, `audit`, `dependency-review`) + `codeql.yml` + `conformance.yml`; SHA-pinned actions — [docs/CI.md](docs/CI.md) |
| GitHub | Rulesets, CODEOWNERS, PR template, Dependabot, `release` environment, secret scanning — [docs/core/GITHUB.md](docs/core/GITHUB.md) |
| TLS | HTTPS origin; Cloudflare Full (strict); **origin locked to Cloudflare**; security-headers include in every `add_header` location |
| Nginx rate limit | `limit_req` on `location /` only (default 5r/s, burst 20); zone in http context; needs real-IP — profile §6 |
| Release | `release-rpm.yml`: ci-gate → signed noarch RPM → smoke test → SBOM/provenance; zypper repo; staging before production; rollback via previous RPM |
| Operations | Journald retention, uptime/cert monitoring, nightly backup timer, restore drills |

## Explicit exclusions

- Do **not** change business logic during platform-only tasks (ADR-011).
- Do **not** use Flask-Migrate in production startup paths.
- Do **not** terminate TLS only at Cloudflare with HTTP origin.
- Do **not** weaken a core MUST in a profile; record app gaps in `.platform-deviations` with a reason.

## Reference implementations

- **CVGBudget** — PyMySQL app, manual, RPM, migrations
- **CVGReimbursement** — SQLAlchemy app, integration tests, workers/timers, branded error pages (ADR-016)
- **OS-Pariah-Portal** — dev doc depth, GitHub CI + release RPM workflows, hash-locked deps (do not change without request)

## Prompt for new projects

See [prompts/bootstrap-new-app.md](prompts/bootstrap-new-app.md).
