# Architecture Decision Record

This document captures **why** platform standards exist, not just what they are. When a future project questions a choice, start here.

## ADR-001: Install root `/opt/<app>/`

**Status:** Accepted  
**Date:** 2026-06-20  
**Context:** CVG apps used mixed paths (`/srv/www/...`, project-relative static). OS-Pariah-Portal uses `/opt/os_pariah/`.  
**Decision:** All WSGI apps install application code under `/opt/<app>/`.  
**Rationale:**

- Predictable layout across products and distros.
- Matches FHS expectations for optional/third-party software.
- Simplifies RPM `%files`, systemd `WorkingDirectory`, and nginx `alias` paths.
- Easier documentation: one pattern for admins.

**Consequences:** Existing deployments must relocate app trees and update nginx/systemd paths once.

**Sources:** OS-Pariah-Portal `packaging/os-pariah.spec`; team preference during 2026-06 platform alignment.

---

## ADR-002: Raw SQL migrations with `migrate.py`

**Status:** Accepted  
**Date:** 2026-06-20  
**Context:** CVGReimbursement used Flask-Migrate/Alembic; CVGBudget used manual `mysql < file.sql`; OS-Pariah-Portal uses numbered SQL + `schema_versions`.  
**Decision:** Use `migrations/NNN_description.sql` applied by `scripts/migrate.py`, tracked in `schema_versions`. Run via systemd `ExecStartPre`.  
**Rationale:**

- Same operational model across all apps (including Pariah).
- No Alembic/Python migration code in production startup path.
- SQL files are reviewable by DBAs and diff cleanly in PRs.
- Idempotent re-runs prevented by `schema_versions`, not by ORM magic.

**Consequences:** SQLAlchemy apps keep ORM for runtime but schema changes are hand-authored SQL. Alembic autogenerate is not used.

**Sources:** OS-Pariah-Portal `scripts/migrate.py`; preference to remove `flask db upgrade` from pre-start.

See also **ADR-012** for bootstrap admin creation in `migrate.py`.

---

## ADR-003: Single stylesheet `app/static/css/base.css`

**Status:** Accepted  
**Date:** 2026-06-20  
**Context:** Apps used `central.css`, `style.css`, or inline template styles.  
**Decision:** One primary stylesheet at `app/static/css/base.css`. Manual pages may add `manual.css` for tab chrome only.  
**Rationale:**

- Re-branding requires editing tokens in one file.
- Minimal inline `style=` attributes in templates.
- Nginx serves static files directly from `/opt/<app>/app/static/`.

**Sources:** OS-Pariah-Portal CSS variable pattern; team preference for `base.css` name.

---

## ADR-004: CONvergence branding tokens

**Status:** Accepted  
**Date:** 2026-06-20  
**Context:** Apps used ad hoc purples (#4a148c) and blues inconsistent with org identity.  
**Decision:** CSS custom properties derived from the [CONvergence Branding Guide (2016)](https://www.convergenceevents.org/wp-origin/uploads/2015/02/ConvergenceBrandingGuide_2016.pdf):

| Token | Value | Guide reference |
|-------|-------|-----------------|
| `--brand-purple` | `#92278f` | Purple (Pantone 368C) |
| `--brand-green` | `#8dc63f` | Green |
| `--primary` | `var(--brand-purple)` | Primary actions, headers |
| `--accent` | `var(--brand-green)` | Highlights, success accents |
| Body font | Arial, Myriad Pro fallbacks | Text section |

**Rationale:** Consistent public-facing identity; token-based CSS enables fast theme updates without template edits.

**Consequences:** Non-CVG apps may override `:root` tokens but should keep the same variable *names*.

---

## ADR-005: Tabbed `manual.html` for end-user documentation

**Status:** Accepted (amended 2026-07-26)  
**Date:** 2026-06-20  
**Context:** CVGBudget has an excellent tabbed manual. CVGReimbursement used DB-backed `/guides/`. OS-Pariah-Portal uses DB policies for grid legal content. Originally the file lived at the repo root and Flask served it via `send_from_directory`, which needlessly occupied a Gunicorn worker for static HTML.  
**Decision:**

- **End-user manuals:** static tabbed `app/static/manual.html`, public URL **`/manual.html`**.
- **Production:** Nginx `location = /manual.html` with `alias` to that file (same cache headers as other static assets). Do not proxy the manual through Gunicorn.
- **Local dev:** optional thin Flask route serving the same static file when Nginx is absent; `/static/manual.html` also works via Flask’s static handler.
- **Developer/ops docs:** markdown in repo (`README`, `CHANGELOG`, `SECURITY`, `docs/DEPLOYMENT.md`) — Pariah depth.
- **Policy/legal/grid content:** remains product-specific (Pariah policies table; not part of platform standard).

**Rationale:** Manuals are versioned with code, printable, and don’t require DB seeding for basic help. Tab UX is proven in Budget. Serving via Nginx matches how CSS/JS/error pages are delivered and keeps workers free for application requests.

**Sources:** CVGBudget `manual.html`; discussion 2026-06-20; static-serving amendment 2026-07-26 (CVGReimbursement).

---

## ADR-006: Integration-first pytest

**Status:** Accepted  
**Date:** 2026-06-20  
**Context:** OS-Pariah-Portal mocks DB pools heavily. CVGReimbursement uses real SQLAlchemy + in-memory SQLite and minimal mocking.  
**Decision:** Default test style exercises routes and DB through Flask `test_client()`. Mock only external I/O (SMTP/email). Use `TestConfig` with in-memory SQLite for SQLAlchemy apps; targeted config subclasses per module when needed.  
**Rationale:** Tests catch real integration bugs; avoids false confidence from over-mocked units.

**Sources:** CVGReimbursement `tests/conftest.py` and suite.

---

## ADR-007: RPM packaging for openSUSE

**Status:** Accepted  
**Date:** 2026-06-20  
**Context:** Manual git pulls on servers are error-prone; Pariah already ships `os-pariah.spec`.  
**Decision:** Production CVG apps include `packaging/<app>.spec` targeting **openSUSE Leap 16** (adjust Python `Requires` per distro). RPM installs code, env template, systemd units, nginx snippets.  
**Rationale:** Repeatable installs, `%post` venv setup, aligned with Pariah operations without requiring containers.

**Sources:** OS-Pariah-Portal `packaging/os-pariah.spec`.

See also **ADR-014** for automated RPM build/release via GitHub Actions.

---

## ADR-008: Cloudflare with HTTPS origin (last-mile TLS)

**Status:** Accepted  
**Date:** 2026-06-20  
**Updated:** 2026-07-19  
**Context:** Some configs terminated TLS only at Cloudflare (origin HTTP). User requires **encrypted Cloudflare-to-origin**. Visitor IP must be restored from `CF-Connecting-IP` for rate limits, bans, and audit.  
**Decision:**

- Cloudflare SSL mode: **Full (strict)** with valid origin certificate.
- Origin nginx listens on **443** with TLS; port 80 redirects to HTTPS.
- Own the real-IP snippet as `/etc/nginx/conf.d/<app>-cloudflare-ip.conf` (`CF-Connecting-IP`, `set_real_ip_from` ranges). Prefer an app-prefixed name so the package owns the file lifecycle (avoid a generic `cloudflare-real-ip.conf` shared with unrelated tooling). On openSUSE, rely on the distro `include conf.d/*.conf;` — do not include the file a second time from the vhost.
- Ship `scripts/update_cloudflare_real_ip.py` plus root oneshot `<app>-cloudflare-ip.service` and daily `<app>-cloudflare-ip.timer` to refresh Cloudflare published ranges (`ips-v4` / `ips-v6`), test with `nginx -t`, and reload. Soft-order with `After=nginx.service` (no hard require). Pull the timer in via the master unit’s `Before=` / `Requires=` (ADR-009) — do not rely on separately enabling the timer.
- Set `$forwarded_proto` from `$http_x_forwarded_proto` with fallback to `$scheme`.
- Gunicorn: `--forwarded-allow-ips="127.0.0.1"`; Flask `ProxyFix` in production.

**Rationale:** TLS on the last mile; correct secure cookies and CSRF behind proxies; accurate client IPs for security controls.

**Sources:** CVG nginx snippets; user requirement 2026-06-20; OS-Pariah-Portal `pariah-cloudflare-ip.*` + `update_cloudflare_real_ip.py` (2026-07-19).

---

## ADR-009: systemd + Gunicorn conventions

**Status:** Accepted  
**Date:** 2026-06-20  
**Updated:** 2026-07-19  
**Decision:**

| Setting | Value |
|---------|--------|
| Socket | `unix:/run/<app>/<app>.sock` |
| User | `<app>` dedicated user |
| Group | `nginx` (socket readability) |
| `RuntimeDirectory` | `<app>` |
| Pre-start | `sync_requirements.py`, `check_mariadb.py`, `migrate.py` |
| WSGI target | `wsgi:app` |
| umask | `007` |
| Restart | `always` |
| After | `network.target mariadb.service` |

Workers: systemd oneshot + timer (not Celery) for scheduled jobs.

**Packaged timers/services:** Any timer or oneshot that ships with the RPM and is part of normal operation must be listed on the master `<app>.service` in both `Before=` and `Requires=`. Worker/timer units set `Requires=<app>.service`. Operators enable only the master unit (`systemctl enable --now <app>`); do not document separate `enable` for each package timer. Example: `<app>-cloudflare-ip.timer` alongside log/calendar workers.

**Sources:** OS-Pariah-Portal `packaging/pariah.service`; CVGReimbursement timer pattern; packaged-timer wiring lesson 2026-07-19.

---

## ADR-010: Environment file layout

**Status:** Accepted  
**Date:** 2026-06-20  
**Decision:**

- Production: `/etc/<app>/<app>.conf` (KEY=value dotenv, not INI sections).
- Production secrets: `/etc/<app>/secrets` (auto-generated `SECRET_KEY`; see **ADR-013**).
- Development: project-root `.env` and `.secrets` fallback.
- Load order: existing process env → system conf → secrets file → project `.env` (`setdefault`, never override).
- Shared helpers: `scripts/<app>_env.py`, `scripts/ensure_secrets.py` used by wsgi, migrate, workers, CLI.

**Sources:** OS-Pariah-Portal `scripts/pariah_env.py`, `.env.example`; CVGReimbursement/CVGBudget `ensure_secrets.py` (2026-06).

---

## ADR-011: No business-logic changes during platform alignment

**Status:** Accepted  
**Date:** 2026-06-20  
**Decision:** Infrastructure, packaging, docs presentation, CSS, and migration tooling may change; approval workflows, API contracts, and domain rules must not.  
**Rationale:** Single production instances; reduce regression risk during standardization.

---

## ADR-012: Bootstrap admin via `migrate.py`

**Status:** Accepted  
**Date:** 2026-06-21  
**Context:** Fresh installs required a separate `flask seed-admin` step after SQL migrations. CVGBudget embedded a hard-coded password hash in SQL (`cfo` / `changeme`), which is brittle when Werkzeug hash algorithms change and cannot read `ADMIN_PASSWORD` from `/etc/<app>/<app>.conf`.  
**Decision:** After applying SQL migrations, `scripts/migrate.py` runs **`ensure_bootstrap_admin()`**: if no user exists for `ADMIN_USERNAME` (default `admin`), insert the user and admin role link using `generate_password_hash()` on `ADMIN_PASSWORD` from the environment, or `changeme` when unset. Skip silently when the user already exists (does not reset passwords on restart).  
**Rationale:**

- **Self-healing:** Missing bootstrap admin is recreated on the next service start without manual intervention.
- **Single install path:** Edit config → start service. No separate CLI step required for first login.
- **Env-driven production password:** systemd loads `EnvironmentFile` before `ExecStartPre`, so production uses `ADMIN_PASSWORD` from conf automatically.
- **No brittle SQL hashes:** Password hashing stays in Python with the same Werkzeug version as the app.
- **Idempotent:** Existing admins are untouched; safe to run on every restart.

**Consequences:**

- Apps must seed the `admin` role in the initial SQL migration (or equivalent) before bootstrap runs.
- Default dev password is `changeme` when `ADMIN_PASSWORD` is unset — document and change in production.
- Optional `flask seed-admin` (or similar) remains for **password reset** from config, not first-time bootstrap.
- Apps without RBAC/users tables adapt or omit `ensure_bootstrap_admin()`.

**Sources:** CVGReimbursement `scripts/migrate.py` (2026-06); team preference during migration simplification.

---

## ADR-013: Auto-generated secrets file

**Status:** Accepted  
**Date:** 2026-06-21  
**Context:** Requiring admins to paste `SECRET_KEY` into `/etc/<app>/<app>.conf` led to weak values, omitted keys, and secrets baked into config templates/container images. Storing signing keys in the database was rejected (ADR-012 discussion); hard-coded SQL hashes were rejected for bootstrap passwords.  
**Decision:**

- Keep `SECRET_KEY` out of the main config file and database.
- `scripts/migrate.py` calls **`ensure_secret_key()`** on every run: if `SECRET_KEY` is not in the process environment and `/etc/<app>/secrets` does not exist, generate a 256-bit hex key, write `SECRET_KEY=…` atomically (mode `0600`), owned by the app user.
- Dev fallback: project-root `.secrets` when `/etc/<app>/` is absent.
- Load secrets in `<app>_env.py` and `wsgi` bootstrap **before** `create_app()`, plus optional `EnvironmentFile=-/etc/<app>/secrets` in systemd.
- Process environment override always wins (supports future orchestrator/Vault/K8s secret injection without code changes).

**Rationale:**

- Strong per-installation keys without admin action.
- Config file safe to ship in RPM/images; secrets file is runtime-only.
- **Rotation:** delete secrets file and restart — new key, all sessions invalidated, workers reload.
- Signing material stays separate from DB (preserves option for field-level encryption keys later).
- Same self-healing/idempotent pattern as ADR-012 bootstrap admin.

**Consequences:**

- Ops backups must include the secrets file **separately** from MariaDB dumps.
- HA: all app nodes must share one key (shared mount, sync, or env inject) — document in deployment guides.
- Do not ship `secrets` in RPM `%files`; `%post` ensures `/etc/<app>/` exists with `0750` app ownership.

**Sources:** CVGReimbursement and CVGBudget `scripts/ensure_secrets.py` (2026-06).

---

## ADR-014: GitHub Actions CI and release workflows

**Status:** Accepted  
**Date:** 2026-06-21  
**Context:** Platform standards required pytest and RPM specs but did not define how to run tests on every PR or build native openSUSE packages. OS-Pariah-Portal already had `ci-tests.yml` and `release-rpm.yml`; CVGBudget had CI only; CVGReimbursement had neither.  
**Decision:**

- **Required:** `.github/workflows/ci-tests.yml` on every aligned repo — Ubuntu runner, `pytest -v tests/`, least-privilege `permissions` (`contents: read`, `actions: write` for pip cache), triggers on `main`/`develop` push and PRs to `main`.
- **Optional:** `.github/workflows/release-rpm.yml` for apps that publish RPMs to GitHub Releases — build inside `opensuse/leap` container, version from release tag `vX.Y.Z`, attach artifact to release; GPG signing via repo secrets when distributing publicly.
- Templates in `templates/.github/workflows/`; full guide in `docs/CI.md`.

**Rationale:**

- Catches regressions before merge without requiring MariaDB in CI (tests use SQLite/mocks per app).
- Native openSUSE container matches production RPM target (ADR-007); avoids “built on Ubuntu, fails on Leap” surprises.
- Release workflow automates what Pariah already proved manually.
- Explicit permissions reduce token exposure vs default `GITHUB_TOKEN` write-all.

**Consequences:**

- New repos copy workflows from PlatformStandards templates during bootstrap.
- Python version in CI must match `Requires` in the RPM spec.
- GPG secrets are optional; unsigned RPM step can be removed for internal-only grids.
- MariaDB-in-CI remains optional and out of scope for mandatory alignment.

**Sources:** OS-Pariah-Portal `.github/workflows/`; CVGBudget `ci-tests.yml` (2026-06).

---

## ADR-015: Ruff for linting and formatting

**Status:** Accepted  
**Date:** 2026-07-16  
**Context:** No platform-wide code-style standard existed. CVGBudget, CVGReimbursement, and OS-Pariah-Portal each relied on manual style with no linter or formatter config, so contributions drifted and reviews spent effort on formatting. The Python ecosystem now has multiple options: the legacy `flake8` + `black` + `isort` stack, `pylint`, and **Ruff** (a single Rust-based tool that both lints and formats).  
**Decision:** Use **Ruff** for both linting and formatting across all platform apps.

- Config in `pyproject.toml` under `[tool.ruff]` (copy from `templates/pyproject.toml`).
- Line length **88**; formatter (`ruff format`, Black-compatible) owns wrapping, so the linter ignores `E501`.
- Baseline rule set: `E`, `F`, `W`, `I`, `UP`, `B`, `SIM`, `C4`. Opinionated groups (naming `N`, docstrings `D`, security `S`) are opt-in per repo to keep the contribution barrier low.
- Enforced in **both** a pre-commit hook and a CI `lint` job; the Ruff version is pinned identically in `.pre-commit-config.yaml`, `requirements-dev.txt`, and CI.
- `migrations/` and virtualenvs are excluded.
- Static type checking (mypy) is **deferred** — codebases are largely unannotated, so enforcing types now would add noise without proportional benefit. Revisit as an advisory (non-blocking) check later.

**Rationale:**

- **One tool, one config:** replaces flake8, isort, pyupgrade, bugbear, and a separate formatter — less to install, learn, and keep in sync.
- **Speed:** Ruff is 10–100x faster than the legacy stack, so pre-commit and CI stay fast.
- **Low contribution barrier:** a contributor fixing one issue runs `ruff format .` and `ruff check --fix .` and is done; CI runs the identical commands.
- **Autofix:** most findings (imports, many `UP`/`SIM`/`C4`) fix automatically.

**Consequences:**

- Each repo adds `pyproject.toml` `[tool.ruff]`, `.pre-commit-config.yaml`, a pinned `ruff` dev dependency, and a CI `lint` job.
- Adopting on an existing repo produces a large one-time mechanical format diff; commit it separately from behavioral changes.
- `target-version` must match the app's Python (`py313` default; `py312` for OS-Pariah until it bumps).

**Sources:** Platform linting decision 2026-07-16; Ruff adopted as CVG/OS-Pariah standard.

---

## ADR-016: Branded error pages and three-layer handling

**Status:** Accepted  
**Date:** 2026-07-26  
**Context:** Oversized uploads and other common failures often hit Nginx before the app (`client_max_body_size`, upstream down, `deny`). Users then saw stock Nginx/openSUSE or Werkzeug pages outside the product chrome. CVGReimbursement implemented client-side upload checks, Flask `@app.errorhandler` templates, and Nginx `error_page` → `/static/errors/*.html`.  
**Decision:** Every platform app ships **branded** HTTP error UX using three complementary layers:

1. **Client-side prevention** where practical (especially multipart upload size vs the configured max).
2. **Application handlers** — Jinja pages extending `base.html` for 401, 403, 404, 413, and 500.
3. **Nginx static pages** under `app/static/errors/` for 401, 403, 404, 413, and a shared **50x** page for 500/502/503/504 that Nginx generates (e.g. Gunicorn down).

Do not turn on `proxy_intercept_errors` by default; Flask’s themed responses should pass through for proxied requests. Keep 404 copy generic for magic-link/token misses (no existence oracle). Keep Nginx `client_max_body_size` aligned with the app upload limit.

**Rationale:**

- Recoverable mistakes (too-large file, wrong URL, missing role) deserve the same brand and navigation as the rest of the product.
- When the app is unreachable, only static files Nginx can serve still work — hence branded `50x.html` on disk, not a Flask template alone.
- Client checks avoid most 413s entirely; Flask and Nginx cover the rest.

**Consequences:**

- New apps copy `templates/app/static/errors/` and wire `error_page` in the nginx vhost template.
- Apps register handlers (see [docs/ERROR_PAGES.md](docs/ERROR_PAGES.md)); tests assert themed status pages.
- Deployments must ship `app/static/errors/` and reload Nginx after vhost changes.

**Sources:** CVGReimbursement 2026-07-26 error-page work; team preference to adopt as platform standard.

---

## Rejected alternatives

| Alternative | Why rejected |
|-------------|--------------|
| Flask-Migrate in production | Inconsistent with Pariah; user preference for SQL runner |
| HTTP-only origin behind CF | Loses last-mile TLS |
| `/srv/www/` install root | Less consistent than `/opt/` across platforms |
| DB-backed user guides | Budget manual UX preferred; version with code |
| Docker-first deployment | User preference for RPM on openSUSE without mandatory containers |
| Hard-coded password hash in SQL | Werkzeug algorithm changes break login; cannot use `ADMIN_PASSWORD` from conf |
| Required `seed-admin` CLI on install | Extra manual step; not self-healing if admin row is missing |
| Manual `SECRET_KEY` in config file | Weak values; secrets in baked images; DB-stored signing key rejected |
| DB-stored `SECRET_KEY` | DB backup compromise enables session forgery; bootstrap ordering complexity |
| CI only on release tags | Regressions merge to main undetected; Pariah/CVG preference for PR gates |
| RPM built on Ubuntu runner | Missing Leap macros/libs; native container matches deploy OS |
| flake8 + black + isort stack | More tools to install/sync; slower; Ruff covers all three in one binary |
| pylint as primary linter | Slow, noisy defaults; Ruff's bugbear/simplify rules cover the high-value checks |
| Enforcing mypy now | Codebases largely unannotated; upfront cost without proportional benefit (revisit later) |
| Line length 120 / 100 | 88 is the Ruff/Black zero-config default; avoids a project-specific override |
| Stock Nginx / openSUSE `50x.html` for user-facing errors | Off-brand; leaves users without product navigation when uploads fail or Gunicorn is down |
| `proxy_intercept_errors on` for all upstream 4xx/5xx | Hides Flask’s themed responses; harder to debug; unnecessary if static pages cover Nginx-generated errors only |
