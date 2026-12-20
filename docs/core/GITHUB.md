# GitHub repository configuration (core C8)

Settings every platform repository applies. Most are not visible in the code, so they drift
silently; the conformance workflow ([GOVERNANCE.md](GOVERNANCE.md)) checks the files, and the
`gh` commands below make the settings reproducible. Rationale: **ADR-020**.

Templates: [templates/.github/](../../templates/.github/).

---

## 1. Branches and rulesets

| Branch | Role | Merge method |
|--------|------|--------------|
| `main` | Releasable; release tags are cut here | **Merge commit** only |
| `develop` | Integration; default branch for PRs and Dependabot | **Squash** for feature PRs; **merge commit** for back-merges from `main` |
| `feature/*`, `fix/*` | Short-lived, from `develop`; deleted on merge | — |
| `hotfix/*` | Short-lived, from `main`; deleted on merge | — |

**Flows:**

| Flow | Steps |
|------|-------|
| Feature | Branch from `develop` → PR into `develop` → **squash** |
| Release | PR `develop` → `main` → **merge commit** → tag `vX.Y.Z` on `main` → back-merge PR `main` → `develop` (**merge commit**) |
| Hotfix | Branch from `main` → PR into `main` → **merge commit** → tag → back-merge PR `main` → `develop` (**merge commit**) |

The back-merge after every release and hotfix brings `main`'s merge commits into `develop`,
so the next release PR only contains new work. That is why `develop` allows merge commits
(no linear-history rule) and why `main` does not require PR branches to be up to date
(`develop` never contains `main`'s newest merge commit before the release PR merges).

Use **repository rulesets** (not legacy branch protection). Import the JSON templates:

| Template | Applies to | Key rules |
|----------|-----------|-----------|
| [main.json](../../templates/.github/rulesets/main.json) | `main` | PR required, 1 approval, code-owner review, stale approvals dismissed, last-push approval, conversations resolved, required checks, CodeQL alert gate, **signed commits**, merge commits only, no force-push, no deletion |
| [develop.json](../../templates/.github/rulesets/develop.json) | `develop` | Same reviews, checks and CodeQL gate (no last-push approval, no signing); squash or merge; no force-push, no deletion |
| [main-solo.json](../../templates/.github/rulesets/main-solo.json), [develop-solo.json](../../templates/.github/rulesets/develop-solo.json) | Solo-maintainer repos | As above with 0 approvals and no code-owner or last-push review; everything else unchanged |
| [release-tags.json](../../templates/.github/rulesets/release-tags.json) | `vX.Y.Z` tags (`v*.*.*`) | Tags cannot be moved or deleted |

```bash
# Team repos: main develop release-tags. Solo repos: main-solo develop-solo release-tags.
for f in main develop release-tags; do
  gh api "repos/OWNER/REPO/rulesets" --method POST --input "templates/.github/rulesets/$f.json"
done
```

**Required status checks** are the job names from `ci-tests.yml` (`lint`, `test`,
`migrate`, `audit`, `dependency-review`), `codeql.yml` (`Analyze (python)`), and
`conformance.yml` (`conformance / check`). Jobs that come from reusable workflows appear
as `<caller job> / <called job>` — copy the exact names from a PR's checks list. Each
check is pinned to the GitHub Actions app (`integration_id: 15368`), so another app or
token posting a status with the same name cannot satisfy it.

**CodeQL gate:** the required `Analyze (python)` check only proves the scan ran — it passes
even when it finds problems. The `code_scanning` rule is what blocks a PR that introduces
CodeQL alerts of severity *error* or security severity *high* or above.

**Signed commits on `main`:** commits GitHub creates (squash and merge commits made in the
web UI, Dependabot commits) are signed automatically, so normal flows need nothing extra.
Commits written by hand on `hotfix/*` branches must be signed with the developer's SSH or
GPG key ([GitHub docs](https://docs.github.com/en/authentication/managing-commit-signature-verification)).
Merge PRs in the GitHub UI rather than locally; local merge commits are unsigned unless
signing is configured.

**Bypass:** keep `bypass_actors` empty. Emergency changes go through a PR like everything
else; an admin can temporarily disable a ruleset, which is audit-logged.

**Single-maintainer repos:** GitHub does not let authors approve their own PRs, and
code-owner and last-push review both need a second person. Use the `-solo` rulesets
instead of adding an admin bypass: required checks, the CodeQL gate, signing and
no-force-push still apply to the maintainer. Record "solo rulesets" under
**Platform deviations** in the README and switch to the team rulesets when a second
maintainer joins.

**Plan requirements:** rulesets and environment required reviewers need a **public**
repository or a paid plan (Pro for personal accounts, Team for organisations).
Reusable workflows in a private repository cannot be called from public repositories.

## 2. Repository settings

| Setting | Value |
|---------|-------|
| Default branch | `develop` |
| Allow merge commits / squash | On (rulesets restrict per branch) |
| Allow rebase merging | Off (not used by any flow) |
| Automatically delete head branches | **On** (replaces a delete-merged-branch workflow) |
| Always suggest updating PR branches | On |
| Wikis / Projects | Off unless used |

```bash
gh api -X PATCH repos/OWNER/REPO \
  -f default_branch=develop -F delete_branch_on_merge=true -F allow_update_branch=true \
  -F allow_merge_commit=true -F allow_squash_merge=true -F allow_rebase_merge=false
```

## 3. CODEOWNERS and PR template

- [CODEOWNERS](../../templates/.github/CODEOWNERS): default owners plus the platform team
  for `.github/`, `packaging/`, `scripts/`, `migrations/`, and lock files. In an
  organisation, use teams, not individuals, so ownership survives staff changes. Personal
  accounts have no teams: use `@username` handles instead.
- [pull_request_template.md](../../templates/.github/pull_request_template.md): checklist
  covering tests, CHANGELOG, migration safety (expand/contract), config docs, manual, and
  deployment notes.

## 4. GitHub Actions policy

| Setting | Value |
|---------|-------|
| Allowed actions | **Allow select actions**: GitHub-owned, plus an explicit list (`softprops/action-gh-release`, `anchore/sbom-action`, and any others the profile templates use) |
| Require actions pinned to full-length SHA | On (org or repo setting where available) |
| Workflow permissions | **Read repository contents** (default token is read-only; workflows request more per job) |
| Allow Actions to create or approve PRs | Off |
| Fork PR workflows | Require approval for first-time contributors |

```bash
gh api -X PUT repos/OWNER/REPO/actions/permissions/workflow \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
```

## 5. Environments

| Environment | Protection | Holds |
|-------------|-----------|-------|
| `release` | Required reviewers (platform team), deployment branches/tags limited to `v*.*.*` tags | `GPG_PRIVATE_KEY`, `GPG_PASSPHRASE` |
| `staging` / `production` (when deploys are automated) | Required reviewers for `production`; wait timer optional | Deploy credentials (SSH key or repo-publish token) |

Secrets live in the **environment**, never at repository level, so only approved jobs can
read them.

## 6. Security features

Enable all of these (Settings → Code security):

| Feature | Notes |
|---------|-------|
| Dependency graph | Required by `dependency-review` and Dependabot |
| Dependabot alerts + security updates | Plus version updates via `.github/dependabot.yml` |
| Secret scanning + **push protection** | Blocks pushes containing detected secrets |
| Code scanning (CodeQL) | Via `codeql.yml`; new alerts block PRs through the rulesets' `code_scanning` rule |
| Private vulnerability reporting | Matches `SECURITY.md` |

```bash
gh api -X PATCH repos/OWNER/REPO --input - <<'JSON'
{"security_and_analysis": {
  "secret_scanning": {"status": "enabled"},
  "secret_scanning_push_protection": {"status": "enabled"},
  "dependabot_security_updates": {"status": "enabled"}
}}
JSON
gh api -X PUT repos/OWNER/REPO/vulnerability-alerts
gh api -X PUT repos/OWNER/REPO/private-vulnerability-reporting
```

Private repositories need GitHub Advanced Security (or the Secret Protection / Code Security
products) for secret scanning, CodeQL, and dependency review. Without it, keep `pip-audit`
and Dependabot alerts as the gate and record the deviation.

## 7. Releases

- Releases are created from `main` with tag `vX.Y.Z` (the `release-tags` ruleset makes tags
  immutable).
- Release notes come from the CHANGELOG section for that version.
- See [DELIVERY.md](DELIVERY.md) for the full release and promotion flow.
