# Core standard (any stack)

Rules every platform application follows, regardless of language, framework, or how it is
deployed. A stack **profile** (for example
[python-wsgi-opensuse](../profiles/python-wsgi-opensuse.md)) says *how* to meet each rule
for a specific toolchain; an org **overlay** (for example [CVG](../overlays/cvg.md)) adds
organization-specific requirements such as branding and licensing.

**Rationale:** [ARCHITECTURE-DECISIONS.md](../../ARCHITECTURE-DECISIONS.md) (ADR-017 for the
layering itself).

Requirement keywords: **MUST** = required for alignment; **SHOULD** = expected unless a
documented deviation exists; **MAY** = optional.

---

## C1. Repository essentials

| File | Requirement |
|------|-------------|
| `README.md` | MUST: purpose, local dev quick start, how to run tests, link to deployment docs, and the line `Aligned to PlatformStandards vX.Y` |
| `CHANGELOG.md` | MUST: [Keep a Changelog](https://keepachangelog.com/) format; one section per released version |
| `SECURITY.md` | MUST: supported versions and how to report a vulnerability privately |
| `LICENSE` | MUST: explicit license (overlay may mandate which) |
| `docs/DEPLOYMENT.md` | MUST: install, upgrade, rollback, and verification steps |
| `docs/OPERATIONS.md` | MUST: runbook — see [OPERATIONS.md](OPERATIONS.md) |
| `.env.example` | MUST when the app reads environment config: every key, no real secrets |
| `.github/` | MUST: CI workflows, `dependabot.yml`, `CODEOWNERS`, PR template — see [GITHUB.md](GITHUB.md) |
| End-user manual | SHOULD: versioned with the code (profile defines format and URL) |

Deviations from any MUST/SHOULD are recorded in a **Platform deviations** section of the
README, each with a one-line reason (and an app ADR when non-trivial).

## C2. Branching, versioning, and releases

- `main` is always releasable; `develop` is the integration branch. Feature branches merge
  through pull requests only. After every release or hotfix, `main` is merged back into
  `develop` ([GITHUB.md](GITHUB.md) §1).
- Versions follow [SemVer](https://semver.org/). Releases are tags `vX.Y.Z` created **from
  `main`** and only for commits that passed CI (enforced by the release gate — see
  [DELIVERY.md](DELIVERY.md)).
- Every release has a CHANGELOG entry; the running application can report its version.

## C3. Configuration and secrets

- Configuration lives outside the code tree and is environment-specific; code ships with
  safe defaults and an example file only.
- Secrets MUST NOT be committed, baked into packages/images, or stored in the application
  database. Per-installation secrets are generated on first start when absent.
- Precedence: **process environment wins** over any file, so orchestrators and secret
  managers can inject values without code changes.
- Default or well-known credentials MUST be refused in production (fail closed).
- Secret backup and rotation procedures are documented in `docs/OPERATIONS.md`.

## C4. Data and schema migrations

- Schema changes are versioned, ordered, forward-only files reviewed in pull requests.
- The migration runner MUST be idempotent, record what it applied, detect edited
  already-applied files (checksum), and serialize concurrent runs (lock).
- Migrations MUST run in CI against the **same database engine** as production.
- Schema changes follow **expand/contract** so release N-1 keeps working against release N's
  schema — this is what makes rollback possible (see [DELIVERY.md](DELIVERY.md)).

## C5. Testing

- Integration-first: exercise the app through its HTTP interface and real persistence.
  Mock only external I/O (email, third-party APIs).
- Coverage is measured and reported in CI. A floor MAY be enforced per repo; coverage must
  not drop silently.
- The **built artifact** (package or image) is smoke-tested before it is published.

## C6. Code quality

- One formatter and one linter per language, configured in the repo, enforced identically by
  a pre-commit hook and a CI job. Tool versions are pinned in one place and kept in sync.
- Formatting changes are committed separately from behavioral changes.

## C7. CI gates (required status checks)

Every pull request to `main` or `develop` MUST pass:

| Gate | Purpose |
|------|---------|
| `lint` | Formatter check + linter |
| `test` | Automated test suite with coverage report |
| `migrate` | Apply all migrations twice against the production DB engine |
| `audit` | Known-vulnerability scan of locked dependencies |
| `codeql` (or profile equivalent) | Static security analysis |
| `dependency-review` | Block PRs that introduce vulnerable or disallowed dependencies |

Workflows use least-privilege `permissions`, SHA-pinned third-party actions,
`timeout-minutes`, and `concurrency` cancellation. Details: [GITHUB.md](GITHUB.md),
[SUPPLY-CHAIN.md](SUPPLY-CHAIN.md), and the profile's CI guide.

## C8. GitHub configuration

Branch rulesets, required reviews, CODEOWNERS, protected release environment, Actions
allow-list, secret scanning. See [GITHUB.md](GITHUB.md).

## C9. Supply chain

Hash-locked dependencies, automated update PRs, vulnerability scanning, signed artifacts
with checksums, SBOM and build provenance. See [SUPPLY-CHAIN.md](SUPPLY-CHAIN.md).

## C10. Security baseline (runtime)

- TLS on every network hop, including CDN/proxy → origin. The origin accepts traffic only
  from its proxy/CDN when one is used.
- The app runs as a dedicated unprivileged account; the code tree is not writable by it.
- Service sandboxing is enabled (profile defines the mechanism, e.g. systemd hardening).
- Request rate limiting and standard security headers (HSTS, `nosniff`, `Referrer-Policy`,
  a Content-Security-Policy, framing protection) are applied at the edge of the app.
- Errors shown to users are branded and never leak stack traces or existence oracles.

## C11. Delivery

Artifacts are built once in CI, promoted through staging to production, verified by a health
check after deploy, and can be rolled back to the previous release. See
[DELIVERY.md](DELIVERY.md).

## C12. Operations

Logs with retention, a `/healthz` endpoint, uptime and certificate monitoring with alert
routing, documented and tested backup/restore. See [OPERATIONS.md](OPERATIONS.md).

## C13. Decisions and conformance

- Non-obvious platform choices in an app are recorded as ADRs (or README deviations).
- Conformance is checked automatically with the PlatformStandards conformance workflow — see
  [GOVERNANCE.md](GOVERNANCE.md).
