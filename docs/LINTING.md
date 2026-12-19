# Linting and formatting

Platform WSGI apps use **[Ruff](https://docs.astral.sh/ruff/)** for both linting and
formatting. One tool, one config block, one command to fix most problems. This page is
written for contributors — including first-time contributors fixing a single issue.

**Reference implementations:** CVGBudget, CVGReimbursement, OS-Pariah-Portal (`pyproject.toml` `[tool.ruff]`).
See [ARCHITECTURE-DECISIONS.md](../ARCHITECTURE-DECISIONS.md) **ADR-015** for *why* Ruff.

---

## TL;DR

```bash
# From the repo root, inside your virtualenv:
pip install --require-hashes -r requirements-dev.txt   # pinned ruff + pre-commit + pytest

ruff format .                    # auto-format every file
ruff check --fix .               # auto-fix lint issues that are safe to fix
ruff check .                     # report anything left to fix by hand
```

If `ruff format .` and `ruff check .` both pass, your code meets the standard. CI runs the
exact same two commands.

> Windows: use `venv\Scripts\ruff.exe` (or activate the venv first). Unix/macOS: `venv/bin/ruff`.

---

## The standard

| Setting | Value |
|---------|-------|
| Tool | Ruff (lint **and** format) |
| Formatter | `ruff format` (Black-compatible) |
| Line length | **88** |
| Quote style | double (Ruff/Black default) |
| Rule set | `E`, `F`, `W`, `I`, `UP`, `B`, `SIM`, `C4` |
| Line-length lint (`E501`) | **off** — the formatter owns wrapping |
| Type checking (mypy) | not required yet (see ADR-015) |
| Enforcement | pre-commit hook **and** CI |

### What the rule groups mean

| Code | Source | Catches |
|------|--------|---------|
| `E`/`W` | pycodestyle | PEP 8 style errors and warnings |
| `F` | Pyflakes | undefined names, unused imports/variables |
| `I` | isort | unsorted / ungrouped imports |
| `UP` | pyupgrade | old syntax that has a modern equivalent |
| `B` | flake8-bugbear | likely bugs (mutable defaults, etc.) |
| `SIM` | flake8-simplify | needlessly complex constructs |
| `C4` | flake8-comprehensions | slower/unclear comprehensions |

We deliberately **exclude** opinionated groups (naming `N`, docstrings `D`) from the
required set to keep the barrier to contribution low. Security rules (`S`, flake8-bandit)
are **recommended**: CodeQL is the required security scanner
([core/SUPPLY-CHAIN.md](core/SUPPLY-CHAIN.md)), and `S` catches many of the same issues
earlier, in the editor. Repos that enable `S` justify each suppression inline.

---

## Configuration

Ruff is configured in `pyproject.toml`. Copy the `[tool.ruff*]` tables from
[templates/pyproject.toml](../templates/pyproject.toml):

```toml
[tool.ruff]
line-length = 88
target-version = "py313"   # match packaging/<app>.spec Requires

[tool.ruff.lint]
select = ["E", "F", "W", "I", "UP", "B", "SIM", "C4"]
ignore = ["E501"]          # line length is enforced by the formatter, not the linter

[tool.ruff.format]
quote-style = "double"
```

An app that has no `pyproject.toml` should create one with just these tables — it does not
need to become a packaged project to configure Ruff.

---

## Fixing issues

1. **Format first:** `ruff format .` handles whitespace, quotes, and wrapping.
2. **Auto-fix lint:** `ruff check --fix .` resolves imports (`I`), many `UP`/`SIM`/`C4`
   findings, and unused imports (`F401`).
3. **Read what's left:** `ruff check .` prints file/line, the rule code, and an explanation.
   Look up any code with `ruff rule <CODE>` (e.g. `ruff rule B006`).
4. **Suppress only with reason:** if a finding is a false positive, add a targeted
   `# noqa: <CODE>` on that line with a short comment — never a bare `# noqa`, and never
   disable a whole rule to silence one line.

---

## Editor integration (recommended)

Install the official **Ruff** extension (VS Code / Cursor: `charliermarsh.ruff`) and enable
format-on-save so your editor matches CI:

```jsonc
// .vscode/settings.json
{
  "[python]": {
    "editor.defaultFormatter": "charliermarsh.ruff",
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": { "source.organizeImports": "explicit" }
  }
}
```

---

## Pre-commit hook (required)

Install [pre-commit](https://pre-commit.com/) and the shared config from
[templates/.pre-commit-config.yaml](../templates/.pre-commit-config.yaml):

```bash
pip install --require-hashes -r requirements-dev.txt
pre-commit install --hook-type pre-commit --hook-type pre-push
pre-commit run --all-files  # one-time pass over the whole repo
```

On **commit**, Ruff fixes and formats staged files. On **push**, `scripts/check_local.py`
runs the full local gate (Ruff, pytest with coverage, `pip-audit`) — the same checks as CI
except the MariaDB `migrate` job. `make check` runs it manually.

Pin the hook `rev` to the same Ruff version used in CI (`RUFF_VERSION`) and
`requirements-dev.in` so local and CI results never disagree. Dependabot proposes Ruff
bumps; update all three places in the same PR.

---

## CI (required)

`.github/workflows/ci-tests.yml` includes a `lint` job that runs:

```bash
ruff check --output-format=github .
ruff format --check .
```

`ruff format --check` fails (without modifying files) when anything is not formatted. See
[CI.md](CI.md).

---

## Adopting Ruff in an existing repo

1. Add the `[tool.ruff*]` tables to `pyproject.toml`.
2. Add `ruff==<version>` to `requirements-dev.in` and run `make lock`.
3. Run `ruff check --fix .` then `ruff format .`.
4. Commit the tooling config and the (large, mechanical) format pass **separately** from any
   behavioral change so reviewers can trust the diff.
5. Add the pre-commit config and the CI `lint` job.
