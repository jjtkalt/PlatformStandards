# Profile: Python WSGI on openSUSE (RPM, systemd, Nginx, MariaDB, Cloudflare)

How to meet the [core standard](../core/CORE.md) for Flask/Python WSGI applications
deployed as RPMs on openSUSE behind Nginx and Cloudflare, with MariaDB. Every item should be
satisfied before production deployment. Section numbers (§1–§13) are stable and are what
other documents mean by "profile §N".

**Rationale:** [ARCHITECTURE-DECISIONS.md](../../ARCHITECTURE-DECISIONS.md).
**Templates:** [templates/](../../templates/).

---

## 1. Repository layout

```
<repo>/
├── app/
│   ├── __init__.py          # create_app(), blueprints; /healthz; optional /manual.html fallback
│   ├── error_handlers.py    # themed 401/403/404/413/500 (see ERROR_PAGES.md)
│   ├── config.py            # Config / Development / Production / Test
│   ├── version.py           # __version__ (stamped from the release tag at build time)
│   ├── static/css/base.css
│   ├── static/css/manual.css   # optional tab chrome for manual.html
│   ├── static/manual.html   # tabbed end-user manual (Nginx serves /manual.html)
│   ├── static/errors/       # branded Nginx fallbacks (401/403/404/413/50x)
│   └── templates/
├── migrations/              # NNN_description.sql only
├── packaging/               # systemd, nginx, RPM, cloudflare
├── scripts/                 # env loader, ensure_secrets, migrate, check_mariadb,
│                            # sync_requirements, update_cloudflare_real_ip, check_local
├── .github/
│   ├── workflows/           # ci-tests.yml (required); release-rpm.yml (optional)
│   ├── dependabot.yml
│   ├── CODEOWNERS
│   └── pull_request_template.md
├── tests/                   # pytest integration suite
├── wsgi.py                  # exposes `app`
├── .env.example
├── .pre-commit-config.yaml  # Ruff hooks + pre-push local gate
├── pyproject.toml           # [tool.ruff], pytest/coverage config
├── Makefile                 # lint / fmt / test / check / audit / lock shortcuts
├── requirements.in          # direct runtime deps (human-edited)
├── requirements.txt         # hash-locked, compiled from requirements.in
├── requirements-dev.in      # dev/CI tooling
├── requirements-dev.txt     # hash-locked, constrained by requirements.txt
├── LICENSE
├── README.md
├── CHANGELOG.md
├── SECURITY.md
└── docs/DEPLOYMENT.md, docs/OPERATIONS.md
```

---

## 2. Install paths

| Resource | Path |
|----------|------|
| Application (root-owned, read-only to the app) | `/opt/<app>/` |
| Virtualenv | `/opt/<app>/venv/` |
| Config | `/etc/<app>/<app>.conf` |
| Secrets | `/etc/<app>/secrets` (auto-generated; not shipped in RPM) |
| Logs | journald by default; `/var/log/<app>/` only when file logging is used |
| Runtime socket | `/run/<app>/<app>.sock` |
| Writable state (uploads, caches) | `/var/lib/<app>/` |
| Backups | `/var/backups/<app>/` (or an off-host target — see [OPERATIONS.md](../core/OPERATIONS.md)) |

Replace `<app>` with a short lowercase, hyphenated slug (`cvgbudget`, `reimbursement`,
`os-pariah`). Database names use underscores where hyphens are not allowed (`os_pariah`).

---

## 3. Environment and secrets

- Format: `KEY=value` dotenv (not INI `[sections]`).
- **Config file** `/etc/<app>/<app>.conf`: non-secret settings (`DB_*`, `FLASK_ENV`,
  `ADMIN_PASSWORD`, SMTP host, etc.). Shipped as `%config(noreplace)` in RPM, mode `0640`.
- **Secrets file** `/etc/<app>/secrets`: `SECRET_KEY` only (mode `0600`). **Not** shipped
  in RPM; created by `scripts/migrate.py` via
  [ensure_secrets.py](../../templates/scripts/ensure_secrets.py).
- **Dev fallback:** project-root `.secrets` when `/etc/<app>/` does not exist.
- Load order: process env → `/etc/<app>/<app>.conf` → secrets file → project `.env` (all
  `setdefault`; process env always wins).
- Also load secrets in `wsgi.py` / `env_bootstrap` before `create_app()` (systemd may not
  re-read files created during the same `ExecStartPre`).
- Implement `scripts/<app>_env.py` with `load_*_dotenv()` and `get_*_db_connection()`.
- Gitignore: `.env`, `.secrets`. Never commit secrets.

**Rotation:** stop service → delete secrets file → start service (invalidates all sessions).

**Backups:** include the secrets file in backups **separately** from MariaDB dumps.

**HA / containers:** every node needs the same `SECRET_KEY` (shared mount, config
management, or inject via process environment — env override skips auto-generation).

Standard DB keys: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASS`. Apps with a
product-specific env prefix (e.g. `OS_PARIAH_*`) document the mapping in their README.

---

## 4. Database migrations

- **No Flask-Migrate / Alembic in production.**
- Files: `migrations/NNN_description.sql`, forward-only. `001_*.sql` holds the fresh-install
  schema plus baseline seed data.
- Tracker table: `schema_versions(version VARCHAR UNIQUE, checksum CHAR(64), applied_at)`.
- Runner: `scripts/migrate.py` (see [templates/scripts/migrate.py](../../templates/scripts/migrate.py)):
  - **First step:** `ensure_secret_key()` creates `/etc/<app>/secrets` when missing.
  - Takes a MariaDB advisory lock (`GET_LOCK('<app>_migrate', …)`) so two nodes never
    migrate at the same time.
  - Records a SHA-256 checksum per file and **fails** if an applied file was edited.
  - After SQL migrations, calls **`ensure_bootstrap_admin()`**: create-if-missing admin
    from `ADMIN_USERNAME` / `ADMIN_PASSWORD`. Falls back to `changeme` **only outside
    production**; with `FLASK_ENV=production` an unset or `changeme` password aborts start.
- MariaDB commits DDL implicitly, so a migration file is **not atomic**. Keep each file to
  one logical change, make statements re-runnable where practical (`IF NOT EXISTS`), and
  follow **expand/contract** (add new columns/tables in release N, stop using old ones in
  N+1, drop them in N+2) so the previous release can run against the new schema.
- systemd `EnvironmentFile` loads **before** `ExecStartPre` migrate so bootstrap reads
  production credentials.
- Optional Flask CLI `seed-admin` for **password reset** only — not a required install step.
- CI runs every migration twice against real MariaDB (§11).

Config keys: `ADMIN_USERNAME` (default `admin`), `ADMIN_PASSWORD` (strong value required in
production).

---

## 5. systemd service

See [templates/packaging/app.service](../../templates/packaging/app.service).

Required:

- `After=network-online.target mariadb.service`, `Wants=network-online.target`
- `User=<app>`, `Group=nginx`, `WorkingDirectory=/opt/<app>/`
- `EnvironmentFile=/etc/<app>/<app>.conf` and `EnvironmentFile=-/etc/<app>/secrets`
- `RuntimeDirectory=<app>`, `StateDirectory=<app>` when `/var/lib/<app>` is used
- Three `ExecStartPre` steps; `sync_requirements.py` uses the `+` prefix (runs as root,
  because the code tree and venv are root-owned)
- Gunicorn: `--bind unix:/run/<app>/<app>.sock`, `--forwarded-allow-ips="127.0.0.1"`,
  `-m 007`, `wsgi:app`
- `Restart=always`, `RestartSec=5`, and `StartLimitIntervalSec=300` / `StartLimitBurst=5`
  in `[Unit]` so a failing migration does not restart-loop forever
- **Hardening** (minimum): `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ProtectHome=yes`,
  `PrivateTmp=yes`, `PrivateDevices=yes`, `ProtectKernelTunables=yes`,
  `ProtectKernelModules=yes`, `ProtectControlGroups=yes`, `RestrictSUIDSGID=yes`,
  `LockPersonality=yes`, `RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6`, plus
  `ReadWritePaths=` for exactly the directories the app writes (`/etc/<app>` for the
  secrets file, `/var/lib/<app>`, `/var/log/<app>` when used). Check with
  `systemd-analyze security <app>.service`; document any relaxation.

### Packaged workers and timers

Scheduled jobs: oneshot `.service` + `.timer` units (not Celery).

Package-owned workers/timers **must** be pulled in by the master app unit — do **not**
document or rely on separately `systemctl enable` for each timer:

- On the master `<app>.service`: list each package timer in `Before=` and `Requires=`.
  Oneshots whose failure must not stop the app use `Wants=` instead of `Requires=`.
- On each worker/timer unit: `Requires=<app>.service` (and usually `After=…`).
- `systemctl enable --now <app>` is enough to activate the timers.

Example: `Requires=… <app>-cloudflare-ip.timer` on the master unit — see
[ADR-009](../../ARCHITECTURE-DECISIONS.md#adr-009-systemd--gunicorn-conventions).

---

## 6. Nginx + Cloudflare + HTTPS origin

See [templates/packaging/nginx-app.conf](../../templates/packaging/nginx-app.conf) and
[templates/packaging/APP_SLUG-security-headers.conf](../../templates/packaging/APP_SLUG-security-headers.conf).

**Cloudflare SSL mode:** Full (strict) — valid certificate on origin.

- Port 80 → redirect to HTTPS. Port 443 with `http2`, TLS 1.2+ using the
  [Mozilla "intermediate"](https://ssl-config.mozilla.org/) profile.
- **Origin lockdown (required):** the origin accepts 80/443 only from Cloudflare — firewall
  allow-list of Cloudflare ranges and/or
  [Authenticated Origin Pulls](https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/)
  (`ssl_verify_client` with the Cloudflare origin-pull CA). See
  [SUPPLY-CHAIN.md](../core/SUPPLY-CHAIN.md#origin-lockdown).
- Own the real-IP snippet as `/etc/nginx/conf.d/<app>-cloudflare-ip.conf`. On **openSUSE**,
  `http {}` already includes `conf.d/*.conf` — do **not** `include` it again from the vhost
  (duplicate `set_real_ip_from` fails `nginx -t`). Verify loaded **exactly once**: `nginx -T`.
- `$forwarded_proto` from `$http_x_forwarded_proto` with `$scheme` fallback.
- **Security headers** live in `/etc/nginx/<app>-security-headers.conf` and are `include`d
  at server level **and in every `location` that has its own `add_header`**. Nginx drops
  all inherited `add_header` directives in a block that declares any of its own; forgetting
  this silently removes HSTS and the CSP from static files and error pages.
  Baseline: HSTS (`max-age=31536000`; start lower while validating), `X-Content-Type-Options`,
  `Referrer-Policy`, `Content-Security-Policy` (with `frame-ancestors 'self'`),
  `X-Frame-Options SAMEORIGIN`, `Permissions-Policy`.
- Static: `alias /opt/<app>/app/static/;`
- User manual: `location = /manual.html` → `alias /opt/<app>/app/static/manual.html;` (do
  not proxy through Gunicorn).
- Proxy to unix socket with `X-Forwarded-Proto`, `X-Real-IP`, `X-Forwarded-For`.
- **Rate limit (required):** `limit_req_zone` + `limit_req` on the app `location /` only.

### Request rate limiting

Template defaults: **5 requests/second** per client IP, **burst 20**, `nodelay`, status **429**.

| Piece | Placement / rule |
|-------|------------------|
| `map` + `limit_req_zone` | **http context** (sibling of `server{}`). Never inside `server` / `location`. |
| Zone name | `<app>_limit` (unique on the host) |
| Key | `$binary_remote_addr` via `$limit_key` (after Cloudflare real-IP). `""` in `map` skips limiting for a prefix. |
| Apply | Only on `location /`. **Not** on `/static/` or `/manual.html`. |
| Status | `limit_req_status 429;` |

Depends on Cloudflare real-IP restoration. Tune per product and document overrides in the
app's deployment guide.

### Cloudflare real-IP updater

| Piece | Path / unit |
|-------|-------------|
| Seed conf | `packaging/<app>-cloudflare-ip.conf` → `/etc/nginx/conf.d/` |
| Updater | `scripts/update_cloudflare_real_ip.py` |
| Oneshot | `<app>-cloudflare-ip.service` (`After=network-online.target nginx.service`; no hard `Requires=nginx`) |
| Timer | `<app>-cloudflare-ip.timer` (daily); pulled in via master `Before=` / `Requires=` |

Templates: [conf](../../templates/packaging/APP_SLUG-cloudflare-ip.conf),
[updater](../../templates/scripts/update_cloudflare_real_ip.py),
[service](../../templates/packaging/APP_SLUG-cloudflare-ip.service),
[timer](../../templates/packaging/APP_SLUG-cloudflare-ip.timer).

Updater behavior: fetch Cloudflare `ips-v4` / `ips-v6`, rewrite conf if changed, `nginx -t`,
reload on success, restore `.bak` on failure. Runs as root; never invoked from an
unprivileged worker via broad sudo. If the origin firewall allow-list is managed from the
same ranges, update it in the same run.

Production: Flask `ProxyFix` when behind reverse proxy.

---

## 7. CSS and branding

- Primary file: `app/static/css/base.css` using CSS custom properties.
- Token names are fixed; values come from the org overlay (e.g. [CVG](../overlays/cvg.md)).
- Avoid inline `style=` in templates (also keeps a strict CSP workable).
- Manual tabs: `manual.css` using the same tokens.

---

## 7a. Branded HTTP error pages (required)

See [ERROR_PAGES.md](../ERROR_PAGES.md) and
[ADR-016](../../ARCHITECTURE-DECISIONS.md#adr-016-branded-error-pages-and-three-layer-handling).

1. **Client-side** — prevent common failures early (upload size vs configured max).
2. **Flask** — `@app.errorhandler` Jinja pages for **401**, **403**, **404**, **413**, **500**.
3. **Nginx** — `error_page` → branded static HTML under `app/static/errors/` for **401**,
   **403**, **404**, **413**, and **50x**.

Do not rely on openSUSE `/srv/www/htdocs/50x.html`. Do not enable `proxy_intercept_errors`
by default. Keep `client_max_body_size` aligned with the app upload limit. 404 messages for
magic links/tokens stay generic.

---

## 8. Documentation split

| Audience | Location |
|----------|----------|
| Developers / admins | `README.md`, `CHANGELOG.md`, `SECURITY.md`, `docs/DEPLOYMENT.md`, `docs/OPERATIONS.md` |
| End users | `app/static/manual.html` (tabbed; public URL `/manual.html` via Nginx) |

Templates: [DEPLOYMENT.md](../DEPLOYMENT.md), [OPERATIONS template](../../templates/docs/OPERATIONS.md).
Do not store versioned user help in the database unless product policy content requires it.

---

## 9. Testing

See [TESTING.md](../TESTING.md).

- pytest with `tests/conftest.py` providing `app` and `client`; coverage via `pytest-cov`.
- SQLAlchemy apps: `TestConfig` + in-memory SQLite + seed helpers. PyMySQL apps: mock
  connection or test MariaDB fixture. Either way the `migrate` CI job proves the real
  schema on MariaDB.
- Mock SMTP/email only at import boundaries.
- `/healthz` has a test.
- Packaging invariants (unit files, spec, nginx vhost) SHOULD have tests
  (OS-Pariah `tests/test_packaging_units.py` pattern).

---

## 10. RPM packaging (openSUSE)

See [templates/packaging/app.spec](../../templates/packaging/app.spec).

- `BuildArch: noarch` with `%global debug_package %{nil}` (pure Python; the venv is built
  on the target in `%post`).
- `Requires: /usr/bin/python3.13` (file require), `nginx`. MariaDB **server** is not a
  hard dependency (the DB may be remote); use `Recommends: mariadb`.
- `%pre`: create the system user/group (`%service_add_pre`).
- `%install`: code to `/opt/<app>/`, config template to `/etc/<app>/`, systemd units,
  nginx vhost, security-headers snippet, `<app>-cloudflare-ip.conf`.
- `%post`: create the venv, `pip install --require-hashes -r requirements.txt`,
  `chown -R root:root /opt/<app>` (code not writable by the app user), `%service_add_post`,
  `nginx -t` + reload. On upgrade (`$1 -ge 2`) restart the service so `ExecStartPre`
  migrations run.
- `%preun` / `%postun`: `%service_del_preun` / `%service_del_postun` (stop on erase,
  restart on upgrade).
- Target: openSUSE Leap 16.
- **Release CI (optional):** `release-rpm.yml` — see [CI.md](../CI.md) and
  [DELIVERY.md](../core/DELIVERY.md).

---

## 11. Continuous integration

See [CI.md](../CI.md).

| Workflow / job | Required | Purpose |
|----------------|----------|---------|
| `ci-tests.yml` → `lint` | **Yes** | `ruff check` + `ruff format --check` |
| `ci-tests.yml` → `test` | **Yes** | `pytest` with coverage |
| `ci-tests.yml` → `migrate` | **Yes** | Apply migrations twice against MariaDB |
| `ci-tests.yml` → `audit` | **Yes** | `pip-audit` on both lock files |
| `ci-tests.yml` → `dependency-review` | **Yes** (PRs) | Block vulnerable new deps |
| `codeql.yml` | **Yes** | CodeQL Python + Actions analysis |
| `release-rpm.yml` | No | Gate → build → smoke test → sign → checksum/SBOM/provenance → publish |

All required jobs are configured as required status checks (see [GITHUB.md](../core/GITHUB.md)).

---

## 12. Linting, formatting, and dependencies

See [LINTING.md](../LINTING.md) and [SUPPLY-CHAIN.md](../core/SUPPLY-CHAIN.md).

- **Ruff** for lint and format; config in `pyproject.toml`; line length **88**; rule set
  `E`, `F`, `W`, `I`, `UP`, `B`, `SIM`, `C4` (`S` recommended; `N`, `D` opt-in).
- Pin the same Ruff version in `.pre-commit-config.yaml`, `requirements-dev.in`, and CI.
- Enforcement: pre-commit hook (Ruff on commit, `scripts/check_local.py` on push) and the CI
  `lint` job.
- Dependencies: edit `requirements.in` / `requirements-dev.in`; regenerate hash-locked
  `requirements.txt` / `requirements-dev.txt` with `make lock` (pip-tools
  `--generate-hashes`). Every install uses `--require-hashes`.
- Static type checking (mypy) not required yet (ADR-015).

Commit tooling config and the initial mechanical format pass **separately** from behavior.

---

## 13. License

Set by the org overlay ([CVG](../overlays/cvg.md): GNU GPL v3). Other orgs choose and
document their own.

---

## Alignment prompt (for AI assistants)

> Align this repository to PlatformStandards (core + python-wsgi-opensuse profile):
> `/opt/<app>/`, raw SQL migrations with lock + checksums, hash-locked requirements,
> hardened systemd unit, HTTPS Cloudflare origin with origin lockdown and security-header
> snippet, `base.css` tokens, branded error pages, `/manual.html` via Nginx, `/healthz`,
> integration pytest with coverage, Ruff, `ci-tests.yml` (lint/test/migrate/audit/
> dependency-review), `codeql.yml`, Dependabot, CODEOWNERS, RPM spec. No business logic
> changes.
