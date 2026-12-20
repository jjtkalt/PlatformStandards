# Changelog

All notable changes to PlatformStandards. Format:
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning:
[SemVer](https://semver.org/) as defined in [docs/core/GOVERNANCE.md](docs/core/GOVERNANCE.md).

## [Unreleased]

## [1.0.0] - 2026-12-19

First versioned release. Everything before this was unversioned (2026-06 to 2026-07).

### Added

- **Layered standard** (ADR-017): [core](docs/core/CORE.md) (any stack, C1–C13),
  [python-wsgi-opensuse profile](docs/profiles/python-wsgi-opensuse.md) (the previous
  checklist, §1–§13 numbering kept), [CVG overlay](docs/overlays/cvg.md).
  `docs/STANDARDS.md` is now the entry point.
- Core guides: [GITHUB.md](docs/core/GITHUB.md), [SUPPLY-CHAIN.md](docs/core/SUPPLY-CHAIN.md),
  [DELIVERY.md](docs/core/DELIVERY.md), [OPERATIONS.md](docs/core/OPERATIONS.md),
  [GOVERNANCE.md](docs/core/GOVERNANCE.md).
- ADR-017 to ADR-024; amendments to ADR-001, 002, 008, 009, 012, 014.
- Gitflow-style branching with back-merges from `main` into `develop` after every release
  and hotfix ([GITHUB.md](docs/core/GITHUB.md) §1).
- Templates: repository rulesets (`main`, `develop`, `release-tags`, and `-solo` variants
  for single-maintainer repos) with checks pinned to the GitHub Actions app, a CodeQL alert
  gate and signed commits on `main`; `CODEOWNERS`, PR
  template, `dependabot.yml`, `codeql.yml`, `conformance.yml`, nginx security-headers
  include, backup service/timer and `backup_db.py`, `/healthz` blueprint,
  `verify_deploy.sh`, `check_local.py`, `Makefile`, `requirements.in` /
  `requirements-dev.in`, `docs/OPERATIONS.md` runbook.
- Reusable workflows: `python-lint`, `python-test`, `python-audit`, `mariadb-migrate`,
  `conformance`, `rpm-release`.
- `scripts/check_conformance.py` with stable check IDs and `.platform-deviations` support;
  `scripts/render_sample_app.py`; tests; Standards CI (actionlint, shellcheck, Ruff,
  pytest, link check, sample `rpmbuild`).

### Changed (MAJOR — apps must update)

- **CI:** `ci-tests.yml` requires `migrate` (real MariaDB, twice), `audit` (`pip-audit`),
  and `dependency-review`; `codeql.yml` required; PRs to `develop` trigger CI; actions
  pinned to SHAs; `contents: read` only; timeouts and concurrency. New check IDs:
  `GH-CI-JOBS`, `GH-CODEQL`, `GH-ACTIONS-PINNED`, `GH-WORKFLOW-PERMISSIONS`.
- **Dependencies:** hash-locked `requirements*.txt` from `.in` files; `--require-hashes`
  everywhere (`PY-HASH-LOCK`). Ruff pinned to 0.17.8 in one version everywhere
  (`PY-RUFF-PIN`).
- **Release:** `release-rpm.yml` adds `ci-gate`, `release` environment, smoke test,
  `SHA256SUMS`, SBOM, provenance; RPMs are `noarch` (artifact path `RPMS/noarch`).
- **RPM spec:** fixed the missing `packaging/` directory in `%install` (the template did
  not build); openSUSE `%service_*` macros; upgrade-safe venv; root-owned code tree;
  `Recommends: mariadb` instead of `Requires`; no `python313-devel` at runtime; self-signed
  placeholder certificate instead of published dummy keys.
- **systemd:** hardening directives, `ExecStartPre=+` for `sync_requirements.py`, start
  limits, `network-online.target`, packaged backup timer.
- **nginx:** security headers via an include in every `add_header` location (the old
  template dropped HSTS/`nosniff` on static files and error pages); HSTS one year; CSP;
  Mozilla intermediate TLS; `http2 on`; `/healthz` location; `X-Request-ID`; origin
  lockdown required.
- **manual.html:** tab switching moved from inline `onclick`/`<script>` to
  `static/js/manual.js` so the baseline CSP (`script-src 'self'`) does not break it.
  Apps with inline scripts in Jinja templates must move them or loosen the CSP (documented).
- **migrate.py:** advisory lock, per-file checksums, result-set draining, production
  refusal of the default admin password (fails closed when `FLASK_ENV` is unset).

### Migration from the unversioned standard

1. Run `scripts/check_conformance.py` against the app and work through the findings.
2. Create `requirements.in` / `requirements-dev.in`, run `make lock`.
3. Set `FLASK_ENV=development` in dev `.env` files (production is now the default).
4. Replace the vhost, unit, and spec from the templates, keeping app-specific additions.
5. Add the `/healthz` route, backup timer, and `docs/OPERATIONS.md`.
6. Apply the GitHub settings in `docs/core/GITHUB.md`; add `Aligned to PlatformStandards
   v1.0` to the README.

### Fixed

- `STANDARDS.md` duplicated the RPM `%post` line; `os_pariah` slug example corrected to
  `os-pariah`; LINTING no longer claims OS-Pariah targets Python 3.12.
- Template scripts pass the template Ruff config (`UP017` in the Cloudflare updater).
