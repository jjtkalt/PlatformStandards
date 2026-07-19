# Platform Standards Checklist

Use this document when creating or aligning a WSGI application. Every item should be satisfied before production deployment.

**Sources:** Decisions recorded in [ARCHITECTURE-DECISIONS.md](../ARCHITECTURE-DECISIONS.md). Reference implementations: CVGBudget, CVGReimbursement (2026-06 `PlatformStandards` branch).

---

## 1. Repository layout

```
<repo>/
├── app/
│   ├── __init__.py          # create_app(), blueprints, /manual.html route
│   ├── config.py            # Config / Development / Production / Test
│   ├── static/css/base.css
│   ├── static/css/manual.css   # optional tab chrome for manual.html
│   └── templates/
├── migrations/              # NNN_description.sql only
├── packaging/               # systemd, nginx, RPM, cloudflare
├── scripts/                 # env loader, ensure_secrets, migrate, check_mariadb, sync_requirements, update_cloudflare_real_ip
├── .github/workflows/       # ci-tests.yml (required); release-rpm.yml (optional)
├── tests/                   # pytest integration suite
├── manual.html              # tabbed end-user manual
├── wsgi.py                  # exposes `app`
├── .env.example
├── .pre-commit-config.yaml  # Ruff lint/format hooks
├── pyproject.toml           # [tool.ruff] lint/format config (may also hold pytest config)
├── LICENSE
├── README.md
├── CHANGELOG.md
├── SECURITY.md
├── pytest.ini
├── requirements.txt
└── requirements-dev.txt     # dev tooling (ruff, pytest); optional if kept in requirements.txt
```

---

## 2. Install paths

| Resource | Path |
|----------|------|
| Application | `/opt/<app>/` |
| Virtualenv | `/opt/<app>/venv/` |
| Config | `/etc/<app>/<app>.conf` |
| Secrets | `/etc/<app>/secrets` (auto-generated; not shipped in RPM) |
| Logs | `/var/log/<app>/` (when file logging used) |
| Runtime socket | `/run/<app>/<app>.sock` |
| Uploads/instance | `/var/lib/<app>/` (if needed) |

Replace `<app>` with a short slug (`cvgbudget`, `reimbursement`, `os_pariah`).

---

## 3. Environment and secrets

- Format: `KEY=value` dotenv (not INI `[sections]`).
- **Config file** `/etc/<app>/<app>.conf`: non-secret settings (`DB_*`, `FLASK_ENV`, `ADMIN_PASSWORD`, SMTP host, etc.). Shipped as `%config(noreplace)` in RPM.
- **Secrets file** `/etc/<app>/secrets`: `SECRET_KEY` only (mode `0600`). **Not** shipped in RPM; created by `scripts/migrate.py` via [templates/scripts/ensure_secrets.py](../templates/scripts/ensure_secrets.py).
- **Dev fallback:** project-root `.secrets` when `/etc/<app>/` does not exist.
- Load order: process env → `/etc/<app>/<app>.conf` → secrets file → project `.env` (all `setdefault`; process env always wins).
- Also load secrets in `wsgi.py` / `env_bootstrap` before `create_app()` (systemd may not re-read files created during the same `ExecStartPre`).
- Implement `scripts/<app>_env.py` with `load_*_dotenv()` and `get_*_db_connection()`.
- Gitignore: `.env`, `.secrets`. Never commit secrets.

**`migrate.py` startup:** call `ensure_secret_key()` before DB work.

**Rotation:** stop service → delete secrets file → start service (invalidates all sessions).

**Backups:** include secrets file in ops backups **separately** from MariaDB dumps.

**HA / containers:** every node needs the same `SECRET_KEY` (shared mount, config management, or inject via process environment / orchestrator secret — env override skips auto-generation).

Standard DB keys: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASS`.

---

## 4. Database migrations

- **No Flask-Migrate / Alembic in production.**
- Files: `migrations/001_*.sql` for fresh installs (schema + baseline seed data in one file when wiping legacy systems).
- Tracker table: `schema_versions(version VARCHAR UNIQUE, applied_at)`.
- Runner: `scripts/migrate.py` (see [templates/scripts/migrate.py](../templates/scripts/migrate.py)).
- **First step:** `ensure_secret_key()` creates `/etc/<app>/secrets` when missing.
- After SQL migrations, `migrate.py` calls **`ensure_bootstrap_admin()`**: create-if-missing admin user from `ADMIN_USERNAME` / `ADMIN_PASSWORD` in config (default password `changeme` when unset). Idempotent on every service start — self-healing if the admin row is missing.
- systemd `EnvironmentFile` must load **before** `ExecStartPre` migrate so bootstrap reads production credentials.
- Optional Flask CLI `seed-admin` (or equivalent) for **password reset** only — not a required install step.
- systemd `ExecStartPre=/opt/<app>/venv/bin/python /opt/<app>/scripts/migrate.py`.

Fresh dev DB: optional `scripts/bootstrap_dev_db.sql` with `CREATE DATABASE` for local use only.

Config keys: `ADMIN_USERNAME` (default `admin`), `ADMIN_PASSWORD` (strong value in production).

---

## 5. systemd service

See [templates/packaging/app.service](../templates/packaging/app.service).

Required:

- `After=network.target mariadb.service`
- `User=<app>`, `Group=nginx`
- `WorkingDirectory=/opt/<app>/`
- `EnvironmentFile=/etc/<app>/<app>.conf`
- `EnvironmentFile=-/etc/<app>/secrets`
- `RuntimeDirectory=<app>`
- Three `ExecStartPre` scripts
- Gunicorn: `--bind unix:/run/<app>/<app>.sock`, `--forwarded-allow-ips="127.0.0.1"`, `-m 007`, `wsgi:app`
- `Restart=always`

### Packaged workers and timers

Scheduled jobs: oneshot `.service` + `.timer` units (not Celery).

Package-owned workers/timers **must** be pulled in by the master app unit — do **not** document or rely on separately `systemctl enable` for each timer:

- On the master `<app>.service`: list each package timer (and any oneshot services that must start with the app) in `Before=` and `Requires=`.
- On each worker/timer unit: `Requires=<app>.service` (and usually `After=…`) so the group starts and stops together.
- Enabling `systemctl enable --now <app>` is enough to activate the timers.

Example (Cloudflare real-IP refresh): `Requires=… <app>-cloudflare-ip.timer` on the master unit — see [ADR-009](../ARCHITECTURE-DECISIONS.md#adr-009-systemd--gunicorn-conventions).

---

## 6. Nginx + Cloudflare + HTTPS origin

See [templates/packaging/nginx-app.conf](../templates/packaging/nginx-app.conf).

**Cloudflare SSL mode:** Full (strict) — valid certificate on origin.

- Port 80 → redirect to HTTPS.
- Port 443 with TLS 1.2+ on origin.
- Own the real-IP snippet as `/etc/nginx/conf.d/<app>-cloudflare-ip.conf` (not a generic shared name) and `include` it from the vhost.
- `$forwarded_proto` from `$http_x_forwarded_proto` with `$scheme` fallback.
- Static: `alias /opt/<app>/app/static/;`
- Proxy to unix socket with `X-Forwarded-Proto`, `X-Real-IP`, `X-Forwarded-For`.

### Cloudflare real-IP refresh (required behind Cloudflare)

Ship and run a root oneshot that keeps proxy ranges current so `$remote_addr` / bans / rate limits see the visitor, not a Cloudflare edge IP:

| Piece | Path / unit |
|-------|-------------|
| Seed conf | `packaging/<app>-cloudflare-ip.conf` → `/etc/nginx/conf.d/` |
| Updater | `scripts/update_cloudflare_real_ip.py` |
| Oneshot | `<app>-cloudflare-ip.service` (`After=network-online.target nginx.service`; no hard `Requires=nginx` so non-nginx dev hosts still start) |
| Timer | `<app>-cloudflare-ip.timer` (daily); pulled in via master `Before=` / `Requires=` |

Templates: [APP_SLUG-cloudflare-ip.conf](../templates/packaging/APP_SLUG-cloudflare-ip.conf), [update_cloudflare_real_ip.py](../templates/scripts/update_cloudflare_real_ip.py), [APP_SLUG-cloudflare-ip.service](../templates/packaging/APP_SLUG-cloudflare-ip.service), [APP_SLUG-cloudflare-ip.timer](../templates/packaging/APP_SLUG-cloudflare-ip.timer).

Updater behavior: fetch Cloudflare `ips-v4` / `ips-v6`, rewrite conf if directives changed, `nginx -t`, reload on success, restore `.bak` on failure. Runs as root (system nginx conf); do not invoke from an unprivileged worker via broad sudo.

Production: Flask `ProxyFix` when behind reverse proxy.

---

## 7. CSS and branding

- Primary file: `app/static/css/base.css`.
- Use CSS custom properties; see [BRANDING.md](BRANDING.md).
- Avoid inline `style=` in templates except rare unavoidable cases.
- Manual tabs: `manual.css` using same tokens.

---

## 8. Documentation split

| Audience | Location |
|----------|----------|
| Developers / admins | `README.md`, `CHANGELOG.md`, `SECURITY.md`, `docs/DEPLOYMENT.md`, `docs/OPERATIONS.md` |
| End users | `manual.html` (tabbed, `/manual.html`) |

Do not store versioned user help in the database unless product-specific policy content requires it.

---

## 9. Testing

See [TESTING.md](TESTING.md).

- pytest with `tests/conftest.py` providing `app` and `client`.
- SQLAlchemy apps: `TestConfig` + in-memory SQLite + seed helpers.
- PyMySQL apps: mock connection or test MariaDB fixture.
- Mock SMTP/email only at import boundaries.
- **CI (required):** `.github/workflows/ci-tests.yml` — see [CI.md](CI.md) and [templates/.github/workflows/ci-tests.yml](../templates/.github/workflows/ci-tests.yml).

---

## 10. RPM packaging (openSUSE)

See [templates/packaging/app.spec](../templates/packaging/app.spec).

- `%pre`: create system user.
- `%install`: copy to `/opt/<app>/`, config template to `/etc/<app>/`, systemd (including `<app>-cloudflare-ip.service` / `.timer`), nginx (`<app>-cloudflare-ip.conf`).
- `%post`: create venv, `pip install -r requirements.txt`, `chown`, `daemon-reload`; remove leftover generic `cloudflare-real-ip.conf` on upgrade if present.
- `%post`: create venv, `pip install -r requirements.txt`, `chown`, `daemon-reload`.
- Target: openSUSE Leap 16 (adjust Python `Requires`).
- **Release CI (optional):** `.github/workflows/release-rpm.yml` when publishing RPMs via GitHub Releases — see [CI.md](CI.md).

---

## 11. Continuous integration

See [CI.md](CI.md).

| Workflow | Required | Purpose |
|----------|----------|---------|
| `ci-tests.yml` | **Yes** | `pytest -v tests/` on push/PR |
| `release-rpm.yml` | No | Build/sign/attach RPM on published release |

---

## 12. Linting and formatting

See [LINTING.md](LINTING.md).

- Tool: **Ruff** for both linting and formatting (single config, single toolchain).
- Config lives in `pyproject.toml` under `[tool.ruff]` — copy from [templates/pyproject.toml](../templates/pyproject.toml).
- Line length **88**; formatter (`ruff format`) owns wrapping, so `E501` is ignored by the linter.
- Rule set: `E`, `F`, `W`, `I`, `UP`, `B`, `SIM`, `C4`. (Naming `N`, docstrings `D`, and security `S` are opt-in per repo, not part of the shared baseline.)
- Pin the same Ruff version in `.pre-commit-config.yaml`, `requirements-dev.txt`, and CI.
- **Enforcement (both required):**
  - Pre-commit hook — copy [templates/.pre-commit-config.yaml](../templates/.pre-commit-config.yaml); run `pre-commit install`.
  - CI `lint` job in `ci-tests.yml` running `ruff check` + `ruff format --check` (see [CI.md](CI.md)).
- Static type checking (mypy) is **not** required yet — deferred until codebases are annotated (ADR-015).
- `migrations/` and virtualenvs are excluded from Ruff.

Commit the tooling config and the initial mechanical format pass **separately** from any behavioral change.

---

## 13. License

CONvergence/CVG applications: **GNU GPL v3** (`LICENSE` file at repo root).

---

## Alignment prompt (for AI assistants)

> Align this repository to PlatformStandards: `/opt/<app>/`, raw SQL migrations, HTTPS Cloudflare origin, `base.css` tokens, tabbed `manual.html`, integration pytest, Ruff lint/format (`pyproject.toml` + pre-commit + CI `lint` job), `ci-tests.yml`, RPM spec. No business logic changes.
