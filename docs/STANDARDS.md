# Platform Standards

Entry point for aligning or creating an application. The standard has three layers; an
application follows **the core, exactly one stack profile, and any overlays for its
organization**.

| Layer | Applies to | Document |
|-------|-----------|----------|
| **Core** | Every application, any stack | [core/CORE.md](core/CORE.md) |
| **Profile** | One technology stack | [profiles/python-wsgi-opensuse.md](profiles/python-wsgi-opensuse.md) (Flask/WSGI, RPM on openSUSE, Nginx, MariaDB, Cloudflare) |
| **Overlay** | One organization | [overlays/cvg.md](overlays/cvg.md) (CONvergence branding, GPL v3) |

**Rationale:** [ARCHITECTURE-DECISIONS.md](../ARCHITECTURE-DECISIONS.md) (ADR-017 explains
the layering). **Version and change history:** [CHANGELOG.md](../CHANGELOG.md).

> Older documents refer to "STANDARDS §1–§13". Those sections now live, with the same
> numbering, in the [python-wsgi-opensuse profile](profiles/python-wsgi-opensuse.md).

---

## Core topic guides

| Topic | Guide |
|-------|-------|
| GitHub repository configuration | [core/GITHUB.md](core/GITHUB.md) |
| Supply chain and security scanning | [core/SUPPLY-CHAIN.md](core/SUPPLY-CHAIN.md) |
| Continuous delivery, staging, rollback | [core/DELIVERY.md](core/DELIVERY.md) |
| Operations: logs, health, monitoring, backups | [core/OPERATIONS.md](core/OPERATIONS.md) |
| Versioning of the standard, conformance checks, reusable workflows | [core/GOVERNANCE.md](core/GOVERNANCE.md) |

## Profile guides (python-wsgi-opensuse)

| Topic | Guide |
|-------|-------|
| CI and release workflows | [CI.md](CI.md) |
| Ruff lint/format | [LINTING.md](LINTING.md) |
| Testing | [TESTING.md](TESTING.md) |
| Deployment guide template | [DEPLOYMENT.md](DEPLOYMENT.md) |
| Branded error pages | [ERROR_PAGES.md](ERROR_PAGES.md) |
| Branding tokens (CVG overlay) | [BRANDING.md](BRANDING.md) |

---

## Adopting the standard

1. Read the core, then your profile, then your overlay.
2. Copy templates from [templates/](../templates/) (profile starters, `.github/` files,
   `docs/OPERATIONS.md`).
3. Apply the GitHub settings in [core/GITHUB.md](core/GITHUB.md).
4. Add the conformance workflow ([core/GOVERNANCE.md](core/GOVERNANCE.md)) and fix what it
   reports.
5. Record `Aligned to PlatformStandards vX.Y` and any **Platform deviations** in the README.

## Adding a new profile

A new stack (for example containers on Kubernetes, or a Node.js service) gets its own
`profiles/<name>.md` that maps every core item (C1–C13) to concrete tooling, plus templates
under `templates/` and an ADR. Profiles may not weaken a core MUST.
