# Bootstrap a new app (Platform Standards)

Use this prompt when starting a new Flask/Python WSGI project (python-wsgi-opensuse
profile). For another stack, start from `docs/core/CORE.md` and propose a profile first.

---

Bootstrap a new WSGI web application following **PlatformStandards** at
`https://github.com/jjtkalt/PlatformStandards` (version v1.0).

Read first:
- `docs/STANDARDS.md`, `docs/core/CORE.md`, `docs/profiles/python-wsgi-opensuse.md`
- `ARCHITECTURE-DECISIONS.md`
- `docs/CI.md`, `docs/LINTING.md`, `docs/TESTING.md`, `docs/core/GITHUB.md`
- Copy templates from `templates/` (including `templates/.github/` and `templates/docs/`)

Requirements:
- Install root `/opt/<app-slug>/` (root-owned), config `/etc/<app-slug>/<app-slug>.conf`
- `requirements.in` / `requirements-dev.in` compiled to hash-locked `requirements*.txt` (`make lock`)
- Raw SQL migrations + `scripts/migrate.py` (advisory lock, checksums) + `schema_versions` (no Flask-Migrate); `ensure_secret_key()` and `ensure_bootstrap_admin()` (when app has RBAC)
- systemd unit from the template (hardening, start limits, `ExecStartPre=+` dependency sync) + Gunicorn unix socket
- Nginx with HTTPS origin, Cloudflare Full (strict), origin lockdown, `<app>-security-headers.conf` include, `limit_req` on `location /`, `/healthz` location
- `<app>-cloudflare-ip.*` and `<app>-backup.*` timers pulled in by the master unit's `Before=` / `Requires=`
- `GET /healthz` (from `templates/app/health.py`)
- `app/static/css/base.css` with CONvergence tokens (#92278f, #8dc63f) unless non-CVG app
- Branded HTTP errors (ADR-016): client checks + Flask handlers (401/403/404/413/500) + Nginx `app/static/errors/`
- Tabbed `app/static/manual.html` at `/manual.html` (served by Nginx)
- Docs: README with `Aligned to PlatformStandards v1.0`, CHANGELOG, SECURITY, `docs/DEPLOYMENT.md`, `docs/OPERATIONS.md`
- Integration pytest with coverage (mock email only)
- Ruff 0.17.8 (`pyproject.toml`, `.pre-commit-config.yaml` with pre-push `check_local.py`, `requirements-dev.in`)
- `.github/`: `ci-tests.yml`, `codeql.yml`, `conformance.yml`, optional `release-rpm.yml`, `dependabot.yml`, `CODEOWNERS`, `pull_request_template.md`; rulesets from `templates/.github/rulesets/`
- RPM spec for openSUSE Leap 16 (noarch)
- GPL-3 LICENSE for CVG/CONvergence apps
- `scripts/check_conformance.py` from PlatformStandards passes

App details:
- **Name:** [YOUR APP NAME]
- **Slug:** [app-slug]
- **Hostname:** [app.example.org]
- **Purpose:** [one paragraph]

Do not add business logic beyond the health route and a placeholder manual until specified.

---

## Shorter alignment prompt (existing repo)

> Align this repository to PlatformStandards v1.0 on branch `platform-standards-v1`: run
> `scripts/check_conformance.py` from PlatformStandards and fix every finding (or record a
> deviation with a reason in `.platform-deviations`). HTTPS Cloudflare-to-origin. No
> business logic changes. Commit tooling/format changes separately from other changes.
