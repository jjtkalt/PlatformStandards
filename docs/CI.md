# Continuous integration and release (python-wsgi-opensuse profile)

GitHub Actions workflows for platform WSGI apps. Templates live in
[templates/.github/workflows/](../templates/.github/workflows/); reusable versions live in
this repository's own [.github/workflows/](../.github/workflows/) (see
[core/GOVERNANCE.md](core/GOVERNANCE.md)). Core requirements: [core/CORE.md](core/CORE.md) C7.

**Reference implementation:** OS-Pariah-Portal `.github/workflows/`.

---

## Required: `ci-tests.yml`

Copy [ci-tests.yml](../templates/.github/workflows/ci-tests.yml) to
`.github/workflows/ci-tests.yml`. Every job is a **required status check** on `main` and
`develop` ([core/GITHUB.md](core/GITHUB.md)).

| Job | What it runs |
|-----|--------------|
| `lint` | `ruff check --output-format=github .` and `ruff format --check .` |
| `test` | `pytest --cov=app` (coverage table in the job summary) |
| `migrate` | MariaDB service container; `scripts/migrate.py` twice; asserts every file is recorded with a checksum |
| `audit` | `pip-audit --strict` on `requirements.txt` and `requirements-dev.txt` |
| `dependency-review` | PRs only; fails on new dependencies with moderate+ advisories |

| Setting | Standard |
|---------|----------|
| Triggers | Push to `main`/`develop`; pull requests targeting `main`/`develop` |
| Runner | `ubuntu-latest` |
| Python | `PYTHON_VERSION` env — match `Requires` in `packaging/<app>.spec` (default **3.13**) |
| Installs | `pip install --require-hashes -r requirements.txt -r requirements-dev.txt` |
| Permissions | `contents: read` only (the pip cache does not need `actions: write`) |
| Actions | Pinned to full commit SHAs with a `# vX.Y.Z` comment; updated by Dependabot |
| Hygiene | `timeout-minutes` on every job; `concurrency` cancels superseded PR runs; `persist-credentials: false` on checkout |

The `migrate` job runs with `FLASK_ENV=production` and a CI-only `ADMIN_PASSWORD`, so it
also proves the bootstrap admin path refuses defaults. Adjust the env var names if the app
uses a prefix (e.g. `OS_PARIAH_DB_*`), and add app-specific assertions after the re-run
(OS-Pariah verifies its setup wizard state and table collation).

### Required: `codeql.yml`

Copy [codeql.yml](../templates/.github/workflows/codeql.yml) for static security analysis of
Python and of the workflows themselves. See [core/SUPPLY-CHAIN.md](core/SUPPLY-CHAIN.md).

### Lint job

Pin `RUFF_VERSION` to match `.pre-commit-config.yaml` `rev` and `requirements-dev.in`. See
[LINTING.md](LINTING.md) and **ADR-015**.

### Badges (optional)

```markdown
[![Automated Tests](https://github.com/ORG/REPO/actions/workflows/ci-tests.yml/badge.svg)](https://github.com/ORG/REPO/actions/workflows/ci-tests.yml)
```

---

## Optional: `release-rpm.yml`

Apps that ship **openSUSE RPMs** add
[release-rpm.yml](../templates/.github/workflows/release-rpm.yml). Rationale: **ADR-019**.

| Job | Runs on | Purpose |
|-----|---------|---------|
| `ci-gate` | host | Tag is `vX.Y.Z`; release commit is on `main`; `ci-tests.yml` succeeded for that SHA |
| `build-rpm` | `opensuse/leap:16.0` container, `release` environment | Stamp `app/version.py`, `rpmbuild` (noarch), GPG-sign, export public key |
| `smoke-test` | fresh Leap container | Verify signature, `zypper install` the RPM, import the app, `nginx -t`, verify units |
| `publish` | host | `SHA256SUMS`, SPDX SBOM, build provenance attestation, attach assets to the release |

| Behavior | Standard |
|----------|----------|
| Trigger | GitHub Release **published** (not draft) |
| Version | Release tag `vX.Y.Z` → RPM `Version: X.Y.Z`; `github.run_number` → `%build_number` |
| Permissions | Workflow default `contents: read`; `publish` adds `contents: write`, `id-token: write`, `attestations: write` |

### Before enabling

1. Replace `APP_SLUG`; confirm `Source0` / `%setup` in the spec match the tarball name.
2. Create the `release` environment with required reviewers and the GPG secrets
   ([core/GITHUB.md](core/GITHUB.md)).
3. Allow `softprops/action-gh-release` and `anchore/sbom-action` in the Actions allow-list.

### GPG signing

| Secret (in the `release` environment) | Purpose |
|--------|---------|
| `GPG_PRIVATE_KEY` | ASCII-armored private key (a dedicated signing subkey, not a personal key) |
| `GPG_PASSPHRASE` | Key unlock for loopback pinentry in CI |

Unsigned internal-only packages are a documented deviation, not the default.

### Release process

See [core/DELIVERY.md](core/DELIVERY.md) for promotion through staging, verification, and
rollback. In short: merge `develop` → `main`, publish release `vX.Y.Z` from `main`, approve
the `release` environment, then deploy the published RPM to staging and production.

---

## What CI does not enforce

- Integration vs mocked test style (authoring standard in [TESTING.md](TESTING.md)).
- Business logic coverage thresholds (repos MAY set `fail_under`; see `pyproject.toml`).

Platform alignment tasks should **not** rewrite application tests solely to satisfy CI
unless tests are broken.

---

## Related decisions

**ADR-014** (CI on every PR), **ADR-007** (RPM packaging), **ADR-018** (hash-locked
dependencies), **ADR-019** (release gate), **ADR-021** (supply chain).
