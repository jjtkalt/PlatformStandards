# Architecture Decision Record

This document captures **why** platform standards exist, not just what they are. When a future project questions a choice, start here.

## ADR-001: Install root `/opt/<app>/`

**Status:** Accepted  
**Date:** 2026-06-20  
**Context:** CVG apps used mixed paths (`/srv/www/...`, project-relative static). OS-Pariah-Portal uses `/opt/os-pariah/`.  
**Decision:** All WSGI apps install application code under `/opt/<app>/`.  
**Rationale:**

- Predictable layout across products and distros.
- Matches FHS expectations for optional/third-party software.
- Simplifies RPM `%files`, systemd `WorkingDirectory`, and nginx `alias` paths.
- Easier documentation: one pattern for admins.

**Consequences:** Existing deployments must relocate app trees and update nginx/systemd paths once.

**Amendment (2026-12-19):** Slugs are lowercase and hyphenated (`os-pariah`, not `os_pariah`); underscores appear only where hyphens are not allowed (database names such as `os_pariah`). The tree under `/opt/<app>/` is root-owned and read-only to the service account (ADR-009 amendment).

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

**Amendment (2026-12-19):** The runner takes a MariaDB advisory lock (`GET_LOCK`) so concurrent nodes cannot migrate at once, stores a SHA-256 checksum per applied file and refuses to start if an applied file was edited, and drains every result set so errors are attributed to the right file. Because MariaDB commits DDL implicitly, files are documented as non-atomic and migrations follow expand/contract (ADR-022). A required CI job applies all migrations twice against real MariaDB (ADR-014 amendment).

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

**Amendment (2026-12-19):**

- **Origin lockdown is required.** Full (strict) protects the Cloudflare → origin hop but not an attacker who connects to the origin IP directly, bypassing WAF and rate limits. The origin accepts 80/443 only from Cloudflare via a firewalld allow-list and/or Authenticated Origin Pulls (ADR-021).
- **TLS settings** follow the Mozilla "intermediate" profile; `http2 on`.
- **Security headers** move to an app-owned include file (`/etc/nginx/<app>-security-headers.conf`) that is included at server level and in every `location` declaring its own `add_header`, because nginx discards inherited `add_header` directives in such blocks — the previous template silently dropped HSTS and `nosniff` from `/static/`, `/manual.html`, and the error pages. Baseline adds a Content-Security-Policy, `X-Frame-Options`, and `Permissions-Policy`; HSTS rises to one year.
- The RPM no longer relies on published dummy certificates; it generates a short-lived self-signed placeholder so nginx starts until the real origin certificate is installed.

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

**Amendment (2026-12-19):**

- **Sandboxing is required:** `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`, `PrivateDevices`, kernel/cgroup protections, `RestrictAddressFamilies`, and explicit `ReadWritePaths` (at minimum `/etc/<app>` for the secrets file). Relaxations are documented per app.
- The code tree and venv are root-owned and read-only to the service user (OS-Pariah pattern); `sync_requirements.py` runs with the `ExecStartPre=+` prefix.
- `RestartSec=5` with `StartLimitIntervalSec=300` / `StartLimitBurst=5` so a failing pre-start step does not restart-loop indefinitely.
- `After=network-online.target` (with `Wants=`) instead of `network.target`.
- A nightly `<app>-backup.timer` joins the packaged timers (ADR-023). Oneshots whose failure must not stop the app use `Wants=` rather than `Requires=` (OS-Pariah IAR worker pattern).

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

**Amendment (2026-12-19):** The `changeme` fallback applies **only outside production**. When `FLASK_ENV` is `production` (the default when unset) and `ADMIN_PASSWORD` is unset or `changeme`, bootstrap aborts and the service does not start (core C3: fail closed on default credentials).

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
- MariaDB-in-CI remains optional and out of scope for mandatory alignment. *(Superseded by the amendment below.)*

**Sources:** OS-Pariah-Portal `.github/workflows/`; CVGBudget `ci-tests.yml` (2026-06).

**Amendment (2026-12-19):** OS-Pariah proved several practices that are now required (back-ported):

- `ci-tests.yml` jobs: `lint`, `test` (with coverage), **`migrate`** (MariaDB service container; migrations applied twice), **`audit`** (`pip-audit`), and **`dependency-review`** on PRs. Plus a required `codeql.yml` (ADR-021). All are required status checks (ADR-020).
- Triggers include PRs to `develop` as well as `main`.
- Permissions drop to `contents: read` (the pip cache does not need `actions: write`); jobs set `timeout-minutes`; `concurrency` cancels superseded PR runs; checkout uses `persist-credentials: false`.
- Third-party actions are pinned to commit SHAs; Ruff is pinned to one version in pre-commit, `requirements-dev.in`, and CI.
- Installs use hash-locked requirements (ADR-018).
- `release-rpm.yml` gains the `ci-gate`, artifact smoke test, checksums, SBOM, and provenance (ADR-019).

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

## ADR-017: Layered standard — core, profiles, overlays

**Status:** Accepted  
**Date:** 2026-12-19  
**Context:** The standard was written for one stack (Flask + MariaDB + RPM on openSUSE + Cloudflare) and one organization (CVG branding, GPL). Pushing it onto projects with a different stack would force them either to break rules that do not apply or to ignore the standard entirely. Stack-neutral expectations (CI gates, secrets handling, GitHub configuration, releases, operations) were mixed in with stack-specific mechanics.  
**Decision:** Split the standard into three layers:

- **Core** (`docs/core/`) — requirements for every application, stated as outcomes (C1–C13).
- **Profile** (`docs/profiles/<name>.md`) — how one technology stack meets each core item. The existing rules become `python-wsgi-opensuse`, keeping their §1–§13 numbering.
- **Overlay** (`docs/overlays/<org>.md`) — organization-specific additions (CVG: branding tokens, GPL v3, hosting).

`docs/STANDARDS.md` stays as the entry point so existing links keep working. A profile may add requirements but may not weaken a core MUST.

**Rationale:** New stacks adopt the core immediately and contribute a profile, instead of forking the standard. Reviewers can tell which rules are principles and which are mechanics.

**Consequences:** References to "STANDARDS §N" now mean "profile §N". New profiles need templates and an ADR.

---

## ADR-018: Hash-locked dependencies

**Status:** Accepted  
**Date:** 2026-12-19  
**Context:** Templates installed unpinned `requirements.txt` at RPM install and at every service start, so two installs of the same release could get different packages, and a compromised or yanked upstream release would flow straight to production. OS-Pariah moved to `pip-compile --generate-hashes` with `--require-hashes` everywhere.  
**Decision:** Humans edit `requirements.in` / `requirements-dev.in`; `make lock` compiles hash-locked `requirements.txt` / `requirements-dev.txt` (dev constrained by runtime). Every install — CI, RPM `%post`, `sync_requirements.py`, `make sync` — uses `--require-hashes`. Dependabot proposes updates; `pip-audit` gates them.  
**Rationale:** Reproducible installs, tamper detection on download, and reviewable dependency diffs.  
**Consequences:** Adding a dependency requires re-locking. `sync_requirements.py` still contacts the index at start; `SYNC_REQUIREMENTS_OFFLINE=1` skips it on hosts without index access.

**Sources:** OS-Pariah-Portal `requirements.in`, `Makefile`, `scripts/sync_requirements.py` (2026).

---

## ADR-019: Release gate and artifact pipeline

**Status:** Accepted  
**Date:** 2026-12-19  
**Context:** The release template built whatever commit a release pointed at, so a release could ship an RPM that never passed CI, from a branch other than `main`. OS-Pariah added a `ci-gate` job; it also added checksums and pinned the release action.  
**Decision:** `release-rpm.yml` runs `ci-gate` (valid `vX.Y.Z` tag, commit on `main`, `ci-tests.yml` succeeded for the SHA) → `build-rpm` in a Leap container under the `release` environment (approval + GPG secrets) → `smoke-test` (install on a clean Leap container) → `publish` (SHA256SUMS, SPDX SBOM, build provenance attestation, release assets). RPMs are `noarch`.  
**Rationale:** Policy enforced by the pipeline rather than by convention; signing keys reachable only after human approval; every artifact verifiable after download.  
**Consequences:** Repos must configure the `release` environment and allow the extra actions. Releases take a few minutes longer.

**Sources:** OS-Pariah-Portal `.github/workflows/release-rpm.yml`.

---

## ADR-020: GitHub repository configuration as code

**Status:** Accepted  
**Date:** 2026-12-19  
**Context:** CI is only a gate if merges require it. Branch protection, reviews, environments, and security features were unspecified, so each repo depended on someone remembering to click the right settings.  
**Decision:** Repository rulesets imported from JSON templates (`main`, `develop`, `release-tags`, plus `-solo` variants) with required reviews, code-owner review, required status checks pinned to the GitHub Actions app, a CodeQL `code_scanning` alert gate, signed commits on `main`, no force-push/deletion, and immutable `vX.Y.Z` tags. Branching is Gitflow-style: features squash into `develop`; `develop` → `main` and hotfixes use merge commits; `main` is merged back into `develop` after every release. `develop` therefore allows merge commits, and `main` does not require PR branches to be up to date. `CODEOWNERS`, a PR template, read-only default workflow token, Actions allow-list, environment-scoped secrets, secret scanning with push protection, Dependabot alerts, and private vulnerability reporting. Settings are applied with documented `gh api` commands. See `docs/core/GITHUB.md`.  
**Rationale:** Reproducible, reviewable configuration; least privilege; no silent bypass.  
**Consequences:** Single-maintainer repos cannot self-approve; they use the `-solo` rulesets (no required approvals or code-owner review, but the same checks, CodeQL gate and signing, and no admin bypass) and record a deviation. Rulesets need a public repo or a paid plan. Private repos without GitHub Advanced Security fall back to `pip-audit` and Dependabot alerts.

---

## ADR-021: Supply-chain and security scanning

**Status:** Accepted  
**Date:** 2026-12-19  
**Context:** The standard had no vulnerability scanning, no static security analysis, no artifact provenance, and pinned no actions; Ruff's `S` rules were explicitly excluded. Cloudflare Full (strict) left the origin reachable directly.  
**Decision:** Required: `pip-audit` and `dependency-review` in CI, CodeQL (`python` + `actions`, `security-extended`) on push/PR/weekly, SHA-pinned actions, secret scanning with push protection, signed RPMs with published key fingerprint, `SHA256SUMS`, SPDX SBOM, and build provenance attestations. Ruff `S` is recommended. The origin is locked to Cloudflare (firewalld allow-list and/or Authenticated Origin Pulls). See `docs/core/SUPPLY-CHAIN.md`.  
**Rationale:** These checks are cheap in CI and catch the classes of issue most likely to hit small teams: vulnerable dependencies, leaked secrets, injection bugs, tampered artifacts, and WAF bypass.  
**Consequences:** Occasional advisory triage; time-boxed ignores must carry an issue link and expiry.

---

## ADR-022: Continuous delivery, staging, and rollback

**Status:** Accepted  
**Date:** 2026-12-19  
**Context:** The standard stopped at "attach an RPM to a GitHub release"; installs were manual downloads, there was no staging step, no automated post-deploy check, and no rollback story. Forward-only migrations made RPM downgrades unsafe unless schema changes were backward compatible.  
**Decision:** Build once and promote the same signed artifact; publish to a zypper repository (OBS or a signed `createrepo_c` repo) that retains previous releases; deploy to staging before production; verify every deploy with `scripts/verify_deploy.sh` (service active, `/healthz` 200 with the expected version, no migration errors); roll back with `zypper install --oldpackage`. Migrations follow **expand/contract** so release N-1 runs against release N's schema; database restore is the last resort. See `docs/core/DELIVERY.md`.  
**Rationale:** Makes deploys boring and reversible without database surgery.  
**Consequences:** Schema changes that rename or drop take two or three releases. Apps without staging record a deviation.

---

## ADR-023: Operations baseline

**Status:** Accepted  
**Date:** 2026-12-19  
**Context:** Only the secrets-file backup was specified. Logging retention, health checks, monitoring, alert routing, and restore testing were left to each app, which means they were mostly absent.  
**Decision:** Journald with explicit retention; request IDs from Nginx; `GET /healthz` (DB check, version, no auth, not rate-limited); external uptime and certificate monitoring; `OnFailure=` alerts for units and timers; nightly `<app>-backup.timer` with off-host copies and a dead-man's-switch; RPO/RTO stated per app; restore drill every six months; a per-app `docs/OPERATIONS.md` runbook from the template. See `docs/core/OPERATIONS.md`.  
**Rationale:** Someone other than the author must be able to detect, diagnose, and recover from failure.  
**Consequences:** Each app maintains a runbook and a backup timer; hosts need an alert path (MTA or webhook).

**Sources:** OS-Pariah-Portal `os-pariah-backup.timer` and `docs/OPERATIONS.md`.

---

## ADR-024: Versioning and conformance of the standard

**Status:** Accepted  
**Date:** 2026-12-19  
**Context:** Apps copied templates once and drifted; the reference implementation (OS-Pariah) moved ahead of the standard with no mechanism to notice either direction of drift. There was no way to say which version of the standard an app followed.  
**Decision:** PlatformStandards is versioned with SemVer tags and a CHANGELOG (MAJOR = a new MUST that existing apps fail; MINOR = new SHOULD/templates; PATCH = fixes and clarifications). Apps declare `Aligned to PlatformStandards vX.Y`. Shared CI logic ships as **reusable workflows** called at a pinned tag. `scripts/check_conformance.py` (also a reusable workflow) checks an app repository for required files and invariants. PlatformStandards runs its own CI (actionlint, shellcheck, Ruff, link check, conformance self-test). See `docs/core/GOVERNANCE.md`.  
**Rationale:** Drift becomes visible in CI; upgrades are explicit and reviewable.  
**Consequences:** Reusable workflows require the repository to be public or shared with the org. Breaking changes need a migration note in the CHANGELOG.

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
| One monolithic standard for every stack | Forces non-matching stacks to break or ignore rules; core/profile split instead (ADR-017) |
| Unpinned `requirements.txt` / `pip freeze` without hashes | Non-reproducible installs; no tamper detection (ADR-018) |
| Poetry / uv lock files | Extra toolchain on servers; pip-tools output installs with plain pip, which the RPM already has (revisit if a profile adopts uv) |
| Releases from any branch, trusting convention | A release could ship untested code; enforced by `ci-gate` (ADR-019) |
| Legacy branch protection rules | Not exportable as JSON; rulesets are importable, layered, and cover tags (ADR-020) |
| Actions pinned by tag (`@v4`) | Tags are mutable; a compromised action could change under us (ADR-021) |
| Relying on Cloudflare Full (strict) alone | Origin still reachable directly, bypassing WAF and rate limits (ADR-021) |
| Downloading RPMs by hand from release pages as the normal install path | No `zypper up`, no easy rollback to prior versions (ADR-022) |
| Down-migrations / automatic schema rollback | Hard to test, risky with data loss; expand/contract keeps the previous release compatible (ADR-022) |
| Dumping secrets alongside DB backups | A single stolen backup would allow session forgery (ADR-013, ADR-023) |
| Copy-only templates with no conformance check | Silent drift in both directions (ADR-024) |
