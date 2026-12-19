# GitHub repository configuration (core C8)

Settings every platform repository applies. Most are not visible in the code, so they drift
silently; the conformance workflow ([GOVERNANCE.md](GOVERNANCE.md)) checks the files, and the
`gh` commands below make the settings reproducible. Rationale: **ADR-020**.

Templates: [templates/.github/](../../templates/.github/).

---

## 1. Branches and rulesets

| Branch | Role | Merge method |
|--------|------|--------------|
| `main` | Releasable; release tags are cut here | **Merge commit** from `develop` (keeps `develop` and `main` history in sync) |
| `develop` | Integration; default branch for PRs and Dependabot | **Squash** or rebase (linear history) |
| feature branches | Short-lived; deleted on merge | — |

Use **repository rulesets** (not legacy branch protection). Import the JSON templates:

| Template | Applies to | Key rules |
|----------|-----------|-----------|
| [main.json](../../templates/.github/rulesets/main.json) | `main` | PR required, 1 approval, code-owner review, stale approvals dismissed, last-push approval, conversations resolved, required checks (strict/up-to-date), no force-push, no deletion |
| [develop.json](../../templates/.github/rulesets/develop.json) | `develop` | Same reviews and checks, linear history, no force-push, no deletion |
| [release-tags.json](../../templates/.github/rulesets/release-tags.json) | `v*` tags | Tags cannot be moved or deleted |

```bash
for f in main develop release-tags; do
  gh api "repos/ORG/REPO/rulesets" --method POST --input "templates/.github/rulesets/$f.json"
done
```

**Required status checks** are the job names from `ci-tests.yml` (`lint`, `test`,
`migrate`, `audit`, `dependency-review`), `codeql.yml` (`Analyze (python)`), and
`conformance.yml` (`conformance / check`). Jobs that come from reusable workflows appear
as `<caller job> / <called job>` — copy the exact names from a PR's checks list.

**Bypass:** keep `bypass_actors` empty. Emergency changes go through a PR like everything
else; an admin can temporarily disable a ruleset, which is audit-logged.

**Single-maintainer repos:** GitHub does not let authors approve their own PRs. Set
`required_approving_review_count` to `0` (keep every other rule, especially required
checks) and record it under **Platform deviations** in the README.

## 2. Repository settings

| Setting | Value |
|---------|-------|
| Default branch | `develop` |
| Allow merge commits / squash / rebase | All on (rulesets restrict per branch) |
| Automatically delete head branches | **On** (replaces a delete-merged-branch workflow) |
| Always suggest updating PR branches | On |
| Wikis / Projects | Off unless used |

```bash
gh api -X PATCH repos/ORG/REPO \
  -f default_branch=develop -F delete_branch_on_merge=true -F allow_update_branch=true
```

## 3. CODEOWNERS and PR template

- [CODEOWNERS](../../templates/.github/CODEOWNERS): default owners plus the platform team
  for `.github/`, `packaging/`, `scripts/`, `migrations/`, and lock files. Use teams, not
  individuals, so ownership survives staff changes.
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
gh api -X PUT repos/ORG/REPO/actions/permissions/workflow \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
```

## 5. Environments

| Environment | Protection | Holds |
|-------------|-----------|-------|
| `release` | Required reviewers (platform team), deployment branches/tags limited to `v*` tags | `GPG_PRIVATE_KEY`, `GPG_PASSPHRASE` |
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
| Code scanning (CodeQL) | Via `codeql.yml`; alerts gate PRs through the required check |
| Private vulnerability reporting | Matches `SECURITY.md` |

```bash
gh api -X PATCH repos/ORG/REPO --input - <<'JSON'
{"security_and_analysis": {
  "secret_scanning": {"status": "enabled"},
  "secret_scanning_push_protection": {"status": "enabled"},
  "dependabot_security_updates": {"status": "enabled"}
}}
JSON
gh api -X PUT repos/ORG/REPO/vulnerability-alerts
gh api -X PUT repos/ORG/REPO/private-vulnerability-reporting
```

Private repositories need GitHub Advanced Security (or the Secret Protection / Code Security
products) for secret scanning, CodeQL, and dependency review. Without it, keep `pip-audit`
and Dependabot alerts as the gate and record the deviation.

## 7. Releases

- Releases are created from `main` with tag `vX.Y.Z` (the `release-tags` ruleset makes tags
  immutable).
- Release notes come from the CHANGELOG section for that version.
- See [DELIVERY.md](DELIVERY.md) for the full release and promotion flow.
