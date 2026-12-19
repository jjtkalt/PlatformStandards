# Platform Standards

Shared engineering standards for building, testing, releasing, and operating web
applications consistently. Current version: see [CHANGELOG.md](CHANGELOG.md) (v1.0.0).

The standard has three layers:

- **Core** ([docs/core/CORE.md](docs/core/CORE.md)) — applies to every application, any
  stack: repository essentials, branching and releases, secrets, migrations, testing, CI
  gates, GitHub configuration, supply chain, delivery, operations, conformance.
- **Profiles** — how one stack meets the core. Today:
  [python-wsgi-opensuse](docs/profiles/python-wsgi-opensuse.md) (Flask/WSGI, Gunicorn,
  systemd, Nginx, MariaDB, Cloudflare, RPM on openSUSE Leap 16).
- **Overlays** — organization-specific rules. Today: [CVG](docs/overlays/cvg.md)
  (CONvergence branding, GPL v3).

## Quick start

1. Read [docs/STANDARDS.md](docs/STANDARDS.md) (entry point), then the core, your
   profile, and your overlay.
2. Read [ARCHITECTURE-DECISIONS.md](ARCHITECTURE-DECISIONS.md) for *why*.
3. Copy [templates/](templates/) into the app (or call the reusable workflows — see
   [docs/core/GOVERNANCE.md](docs/core/GOVERNANCE.md)).
4. Apply the GitHub settings in [docs/core/GITHUB.md](docs/core/GITHUB.md).
5. Run the conformance checker and fix what it reports:
   `python3 scripts/check_conformance.py /path/to/app`
6. Add `Aligned to PlatformStandards v1.0` to the app's README.
7. For AI-assisted work: [prompts/bootstrap-new-app.md](prompts/bootstrap-new-app.md) and
   [.cursor/rules/platform-standards.mdc](.cursor/rules/platform-standards.mdc).

## Repository layout

```
PlatformStandards/
├── AGENTS.md                 # Short index for AI agents
├── ARCHITECTURE-DECISIONS.md # Decision log with rationale (ADR-001 … ADR-024)
├── CHANGELOG.md              # Versions of the standard
├── docs/
│   ├── STANDARDS.md          # Entry point
│   ├── core/                 # Any-stack requirements and topic guides
│   ├── profiles/             # Stack profiles
│   ├── overlays/             # Organization overlays
│   └── *.md                  # Profile guides (CI, linting, testing, deployment, errors, branding)
├── templates/                # Copy-paste starters for apps (incl. .github/, docs/)
├── scripts/                  # check_conformance.py, render_sample_app.py
├── tests/                    # Tests for the conformance checker
├── .github/workflows/        # Reusable workflows for apps + this repo's own CI
├── prompts/                  # Saved prompts for AI assistance
└── .cursor/rules/            # Cursor rule for automatic guidance
```

## Reference implementations

| Topic | Reference |
|-------|-----------|
| Dev/ops documentation depth, CI + release RPM, hash-locked deps | OS-Pariah-Portal |
| Tabbed end-user manual | CVGBudget / CVGReimbursement `app/static/manual.html` |
| Integration pytest + branded errors | CVGReimbursement `tests/`, `app/static/errors/` |

Reference apps are checked against the standard like any other app; gaps are tracked in
each app, and practices they prove are back-ported here via ADRs.

## Contributing

Changes go through pull requests to `main` with Standards CI green, an ADR (new or
amended) for any decision, and a CHANGELOG entry. Versioning rules:
[docs/core/GOVERNANCE.md](docs/core/GOVERNANCE.md).

## License

Documentation and templates are provided under the same terms you apply to your
application projects. Application code templates assume **GNU GPL v3** when used for
CONvergence/CVG software.
