# Continuous integration and release

GitHub Actions workflows for platform WSGI apps. Templates live in [templates/.github/workflows/](../templates/.github/workflows/).

**Reference implementation:** OS-Pariah-Portal `.github/workflows/` (2026-06).

---

## Required: `ci-tests.yml`

Every aligned repository **must** include `.github/workflows/ci-tests.yml` copied from [ci-tests.yml](../templates/.github/workflows/ci-tests.yml). It runs two jobs: `lint` and `test`.

| Behavior | Standard |
|----------|----------|
| Triggers | Push to `main` and `develop`; pull requests targeting `main` |
| Runner | `ubuntu-latest` |
| Python | Match `Requires` in `packaging/<app>.spec` (default **3.13**) |
| Lint command | `ruff check` + `ruff format --check` |
| Test command | `pytest -v tests/` |
| Permissions | `contents: read`, `actions: write` (pip cache only) |

Tests run without MariaDB by default (in-memory SQLite or mocked DB pools). An optional MariaDB service job is **not** required for platform alignment.

### Lint job

The `lint` job installs Ruff and runs `ruff check --output-format=github .` (annotates
findings inline on PRs) and `ruff format --check .` (fails without modifying files when code
is unformatted). Pin the Ruff version to match `.pre-commit-config.yaml` and
`requirements-dev.txt`. See [LINTING.md](LINTING.md) and **ADR-015**.

### Dependencies

Prefer listing `pytest` (and `pytest-flask` when needed) in `requirements.txt` or a `requirements-dev.txt` installed in CI. The template includes a commented fallback `pip install` line.

### Badges (optional)

Add to `README.md`:

```markdown
[![Automated Tests](https://github.com/ORG/REPO/actions/workflows/ci-tests.yml/badge.svg)](https://github.com/ORG/REPO/actions/workflows/ci-tests.yml)
```

---

## Optional: `release-rpm.yml`

Apps that ship **openSUSE RPMs** via GitHub Releases should add [release-rpm.yml](../templates/.github/workflows/release-rpm.yml).

| Behavior | Standard |
|----------|----------|
| Trigger | GitHub Release **published** (not draft) |
| Build environment | Native openSUSE container (`opensuse/leap:16` — adjust to match deploy target) |
| Version | Release tag `vX.Y.Z` → RPM `Version: X.Y.Z` |
| Build number | `github.run_number` passed as `%build_number` to spec |
| Artifact | `.rpm` attached to the same release |

### Before enabling

1. Replace template placeholders: `APP_SLUG`, spec path, tarball name.
2. Confirm `Source0` / `%setup` in `packaging/<app>.spec` match the tarball name the workflow produces.
3. Optional: uncomment runtime version stamping (see Pariah `app/version.py` pattern).

### GPG signing (recommended for public releases)

Configure repository secrets:

| Secret | Purpose |
|--------|---------|
| `GPG_PRIVATE_KEY` | ASCII-armored private key |
| `GPG_PASSPHRASE` | Key unlock for loopback pinentry in CI |

Remove the **Sign RPM** step if you distribute unsigned packages internally only.

### Release process

1. Merge changes to `main`.
2. Create a GitHub Release with tag `vX.Y.Z` and publish it.
3. Workflow builds, optionally signs, and uploads the RPM.
4. Install on servers: `sudo zypper install ./APP_SLUG-X.Y.Z-….rpm`

---

## What CI does not enforce

- Integration vs mocked tests (authoring standard in [TESTING.md](TESTING.md), not workflow gates).
- Migration SQL against live MariaDB (optional future job).
- Business logic or approval workflow coverage thresholds.

Platform alignment tasks should **not** rewrite application tests solely to satisfy CI unless tests are broken.

---

## Related decisions

See [ARCHITECTURE-DECISIONS.md](../ARCHITECTURE-DECISIONS.md) **ADR-014** (CI on every PR) and **ADR-007** (RPM packaging).
