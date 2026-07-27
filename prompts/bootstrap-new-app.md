# Bootstrap a new WSGI app (Platform Standards)

Use this prompt when starting a new Flask/Python WSGI project:

---

Bootstrap a new WSGI web application following **PlatformStandards** at `https:/github.com/jjtkalt/PlatformStandards`.

Read first:
- `docs/STANDARDS.md`
- `ARCHITECTURE-DECISIONS.md`
- `docs/CI.md`
- `docs/LINTING.md`
- Copy templates from `templates/`

Requirements:
- Install root `/opt/<app-slug>/`, config `/etc/<app-slug>/<app-slug>.conf`
- Raw SQL migrations + `scripts/migrate.py` + `schema_versions` (no Flask-Migrate)
- `migrate.py` must include `ensure_secret_key()` and `ensure_bootstrap_admin()` (when app has RBAC)
- systemd + Gunicorn unix socket + nginx with **HTTPS origin** and Cloudflare Full (strict)
- Nginx `limit_req` on proxied `location /` (default 5r/s, burst 20, status 429); `map`/`limit_req_zone` in http context; Cloudflare real-IP required for fair per-visitor limits
- `<app>-cloudflare-ip.conf` + `scripts/update_cloudflare_real_ip.py` + `<app>-cloudflare-ip.timer` pulled in by master `Before=` / `Requires=` (do not separately enable package timers)
- `app/static/css/base.css` with CONvergence tokens (#92278f, #8dc63f) unless non-CVG app
- Branded HTTP errors (ADR-016): client checks + Flask handlers (401/403/404/413/500) + Nginx `app/static/errors/` (`401`/`403`/`404`/`413`/`50x`); see `docs/ERROR_PAGES.md`
- Tabbed `app/static/manual.html` at `/manual.html` for end-user docs (Nginx serves it; do not proxy through Gunicorn)
- Dev docs: README, CHANGELOG, SECURITY, docs/DEPLOYMENT.md
- Integration pytest (mock email only)
- Ruff lint + format: `pyproject.toml` `[tool.ruff]` (line length 88; rules `E,F,W,I,UP,B,SIM,C4`), `.pre-commit-config.yaml`, pinned `ruff` dev dep
- `.github/workflows/ci-tests.yml` (required; `lint` + `test` jobs); optional `release-rpm.yml` for GitHub Release RPMs
- RPM spec for openSUSE Leap 16
- GPL-3 LICENSE for CVG/CONvergence apps

App details:
- **Name:** [YOUR APP NAME]
- **Slug:** [app-slug]
- **Hostname:** [app.example.org]
- **Purpose:** [one paragraph]

Do not add business logic beyond a health route and placeholder manual until specified.

---

## Shorter alignment prompt (existing repo)

> Align this repository to PlatformStandards on branch `PlatformStandards`. HTTPS Cloudflare-to-origin. No business logic changes. Commit when done.
