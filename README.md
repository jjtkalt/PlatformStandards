# Platform Standards

Shared engineering standards for WSGI web applications deployed on openSUSE with systemd, Gunicorn, Nginx, MariaDB, and optional RPM packaging.

This repository is the **source of truth** for how new projects should be structured, configured, styled, tested, and deployed. It is not tied to a single product domain—CONvergence CVG apps and other WSGI services can adopt the same patterns.

## Quick start

1. Read [docs/STANDARDS.md](docs/STANDARDS.md) for the full checklist.
2. Read [ARCHITECTURE-DECISIONS.md](ARCHITECTURE-DECISIONS.md) for *why* these choices exist.
3. Copy templates from [templates/](templates/) into a new repository (including [templates/app/static/errors/](templates/app/static/errors/) and nginx `error_page` directives).
4. Read [docs/ERROR_PAGES.md](docs/ERROR_PAGES.md) for branded client + Flask + Nginx error handling.
5. Add [docs/CI.md](docs/CI.md) workflows (`.github/workflows/ci-tests.yml` required).
6. Adopt [docs/LINTING.md](docs/LINTING.md) (Ruff lint/format via `pyproject.toml` + pre-commit).
7. Use [prompts/bootstrap-new-app.md](prompts/bootstrap-new-app.md) when asking Cursor to scaffold a project.
8. Enable the Cursor rule in [.cursor/rules/platform-standards.mdc](.cursor/rules/platform-standards.mdc).

## Repository layout

```
PlatformStandards/
├── AGENTS.md                 # Short index for AI agents
├── ARCHITECTURE-DECISIONS.md # Decision log with rationale
├── README.md                 # This file
├── docs/                     # Human-readable standards
├── templates/                # Copy-paste starters (incl. .github/workflows/)
├── prompts/                  # Saved prompts for AI assistance
└── .cursor/rules/            # Cursor rule for automatic guidance
```

## Related reference implementations

| Topic | Reference |
|-------|-----------|
| Dev/ops documentation depth | OS-Pariah-Portal |
| Tabbed end-user manual | CVGBudget / CVGReimbursement `app/static/manual.html` |
| Integration pytest + branded errors | CVGReimbursement `tests/`, `app/static/errors/` |
| RPM + systemd packaging | OS-Pariah-Portal `packaging/os-pariah.spec` |
| GitHub CI + release RPM | OS-Pariah-Portal `.github/workflows/` |

## License

Documentation and templates in this repository are provided under the same terms you apply to your application projects. Application code templates assume **GNU GPL v3** when used for CONvergence/CVG software.
