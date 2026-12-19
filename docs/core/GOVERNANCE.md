# Governance: versions, reusable workflows, conformance (core C13)

How the standard itself changes, how apps say which version they follow, and how drift is
detected automatically. Rationale: **ADR-024**.

---

## 1. Versioning the standard

PlatformStandards is released with [SemVer](https://semver.org/) tags and a
[CHANGELOG](../../CHANGELOG.md):

| Bump | When | Example |
|------|------|---------|
| **MAJOR** | A new or stricter MUST that existing aligned apps would fail; renamed check IDs; breaking reusable-workflow inputs | Requiring systemd hardening |
| **MINOR** | New SHOULD, new templates, new optional workflow inputs, new profile | Adding a container profile |
| **PATCH** | Fixes and clarifications that do not change what passes | Typo, pinned SHA refresh |

Tags: immutable `vX.Y.Z` plus a moving major tag `vX` (re-pointed on every release in that
major line). Reusable workflows are referenced as `@vX`; the conformance workflow's
`standards-ref` input uses the same value.

Release procedure:

```bash
# after the release PR is merged to main and Standards CI is green
git tag -a v1.0.0 -m "PlatformStandards v1.0.0"
git tag -f -a v1 -m "PlatformStandards v1 (moving major tag)"
git push origin v1.0.0 && git push -f origin v1
```

Every MAJOR entry in the CHANGELOG includes a **migration** note: what apps must change and
which check IDs are new.

## 2. Declaring alignment in an app

- README line: `Aligned to PlatformStandards vX.Y` (checked by `CORE-ALIGNED`).
- README section **Platform deviations**: each accepted gap with a one-line reason.
- Machine-readable twin: `.platform-deviations` at the repo root, one line per check ID:

  ```text
  # CHECK-ID          reason
  APP-HEALTHZ         health is served by the bundled grid monitor; see docs/OPERATIONS.md
  ```

  A deviation without a reason is not accepted.

## 3. Reusable workflows

Shared CI logic lives in this repository's [.github/workflows/](../../.github/workflows/)
and is called from app repos, so fixes reach every app by bumping one ref:

| Workflow | Purpose | Caller status check |
|----------|---------|---------------------|
| `python-lint.yml` | Ruff lint + format check | `lint / ruff` |
| `python-test.yml` | pytest with coverage | `test / pytest` |
| `python-audit.yml` | `pip-audit` on both lock files | `audit / pip-audit` |
| `mariadb-migrate.yml` | Migrations twice on MariaDB | `migrate / mariadb` |
| `conformance.yml` | `check_conformance.py` against the calling repo | `conformance / check` |
| `rpm-release.yml` | Gate → build/sign → smoke test → SBOM/provenance/publish | (release-time) |

Example `ci-tests.yml` using them (job IDs stay `lint`, `test`, `migrate`, `audit` so the
conformance check recognizes them):

```yaml
name: Automated Tests
on:
  push: { branches: [main, develop] }
  pull_request: { branches: [main, develop] }
permissions:
  contents: read
jobs:
  lint:
    uses: jjtkalt/PlatformStandards/.github/workflows/python-lint.yml@v1
    with: { ruff-version: "0.17.8" }
  test:
    uses: jjtkalt/PlatformStandards/.github/workflows/python-test.yml@v1
  migrate:
    uses: jjtkalt/PlatformStandards/.github/workflows/mariadb-migrate.yml@v1
  audit:
    uses: jjtkalt/PlatformStandards/.github/workflows/python-audit.yml@v1
```

Copying the self-contained [template](../../templates/.github/workflows/ci-tests.yml)
instead is also conformant; it trades automatic fixes for full local control. When using
reusable workflows, update the rulesets' required check names to the `caller / called`
form above.

**Access:** GitHub only lets other repositories call these workflows if this repository is
**public**, or is private/internal with *Settings → Actions → Access* granted to the
organization's repositories.

## 4. Conformance checker

[`scripts/check_conformance.py`](../../scripts/check_conformance.py) (standard library
only) checks an app repository:

| Check ID | What |
|----------|------|
| `CORE-FILES`, `CORE-ALIGNED` | Required docs; alignment line in README |
| `GH-DEPENDABOT`, `GH-CODEOWNERS`, `GH-PR-TEMPLATE` | `.github/` essentials |
| `GH-WORKFLOW-PERMISSIONS`, `GH-ACTIONS-PINNED` | Top-level `permissions`; actions pinned to SHAs (platform reusable workflows to tags) |
| `GH-CI-JOBS`, `GH-CODEQL` | `lint`/`test`/`migrate`/`audit` jobs; CodeQL workflow |
| `PY-FILES`, `PY-HASH-LOCK`, `PY-RUFF-PIN` | Profile files; every lock entry hashed; one Ruff version everywhere |
| `DB-MIGRATE-LOCK`, `DB-MIGRATE-CHECKSUM`, `DB-MIGRATE-SECRETS` | Runner locks, checksums, creates secrets |
| `APP-HEALTHZ`, `APP-ERROR-PAGES` | `/healthz` route; branded Nginx error pages |
| `PKG-SYSTEMD-*`, `PKG-SYNC-ROOT` | Hardening, start limits, pre-start chain |
| `PKG-NGINX-HEADERS`, `PKG-NGINX-TLS`, `PKG-NGINX-RATELIMIT` | Header includes in every `add_header` location; TLS ≥ 1.2 and HTTP/2; rate limiting |
| `PKG-SPEC-HASHES`, `PKG-SPEC-MACROS` | `--require-hashes` in `%post`; openSUSE service macros |

Run locally: `python3 path/to/PlatformStandards/scripts/check_conformance.py .`
(`--profile none` for core-only checks). In CI: the
[conformance template](../../templates/.github/workflows/conformance.yml).

The checker verifies files, not GitHub settings. Settings in [GITHUB.md](GITHUB.md) are
applied with the documented `gh api` commands and reviewed when the app bumps its
alignment version.

## 5. How the standard stays honest

- **Standards CI** ([ci.yml](../../.github/workflows/ci.yml)): actionlint + shellcheck on
  all workflows and scripts, Ruff on scripts and templates, checker unit tests, the
  rendered sample app must pass the checker, Markdown links/anchors resolve, and the spec
  template must `rpmbuild` on Leap.
- **Reference implementations** are checked with the conformance workflow too; when a
  reference app proves a better practice, it is back-ported here through an ADR amendment
  rather than left as silent drift.
- **Changes** to the standard go through PRs with an ADR (new or amended) and a CHANGELOG
  entry; [SOURCES.md](../SOURCES.md) records where each practice came from.
