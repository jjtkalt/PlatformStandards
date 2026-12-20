# Continuous delivery (core C2, C11)

How a change gets from a merged pull request to production, how we know the deploy worked,
and how we undo it. Rationale: **ADR-019** (release gate) and **ADR-022** (delivery and
rollback).

```mermaid
flowchart LR
    PR[PR to develop] -->|"required checks"| Develop[develop]
    Develop -->|"release PR, merge commit"| Main[main]
    Main -.->|"back-merge PR, merge commit"| Develop
    Main -->|"publish vX.Y.Z"| Gate[ci-gate]
    Gate --> Build["build + sign"]
    Build --> Smoke[artifact smoke test]
    Smoke --> Publish["publish: RPM, SBOM, provenance"]
    Publish --> Repo[package repository]
    Repo --> Staging[staging deploy + verify]
    Staging -->|"approve"| Prod[production deploy + verify]
    Prod -.->|"failed verify"| Rollback[install previous release]
```

---

## 1. Principles

- **Build once, promote the same artifact.** Staging and production install the identical
  signed package; nothing is rebuilt per environment. Configuration differs, code does not.
- **Releases come only from `main`, only for commits that passed CI**, enforced by the
  release workflow's `ci-gate` job rather than by convention.
- **Version numbers are cheap.** A release that fails in staging is fixed forward with
  `vX.Y.Z+1`; tags are never moved or reused (the `release-tags` ruleset blocks it).
- **Every deploy is verified** by an automated health check, and **every deploy can be
  rolled back** to the previous release without restoring the database.

## 2. Release steps

1. Merge feature PRs into `develop` (required checks green).
2. Open a release PR `develop` → `main`; move the CHANGELOG **Unreleased** section under
   the new version and date. Merge with a merge commit.
3. Publish GitHub Release `vX.Y.Z` targeting `main` (notes from the CHANGELOG).
4. The release workflow gates, builds, signs (after `release` environment approval),
   smoke-tests the installed artifact, and publishes the RPM, `SHA256SUMS`, SBOM, signing
   key, and provenance attestation.
5. Open a back-merge PR `main` → `develop` and merge it with a merge commit, so `develop`
   contains the release merge commit and the next release PR shows only new work.
6. Publish the RPM to the package repository (§3).
7. Deploy to **staging**, run verification (§5), then deploy to **production** and verify.

**Hotfixes:** branch `hotfix/*` from `main`, PR into `main` (merge commit), release as above
from step 3, then back-merge `main` → `develop` (step 5). Branch flows and the rulesets that
enforce them: [GITHUB.md](GITHUB.md) §1.

## 3. Package repository

Servers install from a **zypper repository**, not from hand-downloaded files, so upgrades are
`zypper up` and every previous version stays available for rollback.

| Option | When | How |
|--------|------|-----|
| **OBS** (Open Build Service) project | Public or community apps | Upload the spec + tarball; OBS builds and signs; `zypper ar` the project URL |
| **Static repo** (`createrepo_c`) | Internal apps | A `publish-repo` job (or ops script) downloads release assets, runs `createrepo_c --update`, signs `repomd.xml` (`gpg --detach-sign --armor`), and syncs to GitHub Pages, object storage, or an internal web server |

On each server, once:

```bash
sudo rpm --import https://repo.example.org/<app>/RPM-GPG-KEY-<app>
sudo zypper ar -f -c https://repo.example.org/<app>/ <app>
```

Keep at least the last five releases in the repository. Hosts that cannot reach a repository
may install the signed RPM from the release page (`zypper in ./<app>-X.Y.Z-N.noarch.rpm`)
after `rpm -K` and `sha256sum -c`.

## 4. Environments

| Environment | Purpose | Data |
|-------------|---------|------|
| **dev** | Developer machines; `.env` / `.secrets` | Disposable |
| **CI** | Ephemeral; MariaDB service container | Disposable |
| **staging** | Same OS, profile, and package as production; separate hostname and Cloudflare record | Synthetic or masked copy of production; never real personal data unless policy allows |
| **production** | Live | Real |

Staging MUST run the same MariaDB major/minor and openSUSE release as production. A single
staging host may serve several apps. Apps without a staging host record that as a platform
deviation and compensate with the artifact smoke test plus a maintenance window.

## 5. Deploy and verify

```bash
sudo zypper --non-interactive refresh <app>
sudo zypper --non-interactive install <app>=X.Y.Z     # RPM %postun try-restarts the service;
                                                     # ExecStartPre runs migrations
sudo systemctl is-active --quiet <app> || exit 1
curl -fsS --unix-socket /run/<app>/<app>.sock http://localhost/healthz   # origin, bypassing nginx
curl -fsS https://<hostname>/healthz                                     # full path via Cloudflare
journalctl -u <app> -n 50 --no-pager                                     # migration output
```

Verification passes when the service is active, both `/healthz` calls return `200` with
`"version": "X.Y.Z"`, and the journal shows the migrations ran without errors. Automate this
as `scripts/verify_deploy.sh` (or an Ansible task, or a `deploy` workflow job using the
`production` environment) so every deploy runs the same checks.

## 6. Rollback

Rollback means installing the previous release; the database is **not** rolled back.

```bash
sudo zypper --non-interactive install --oldpackage <app>=X.Y.(Z-1)
# then run the §5 verification
```

This works only because migrations follow **expand/contract**:

| Release | Schema change | Code |
|---------|---------------|------|
| N (expand) | Add new column/table, nullable or defaulted; backfill | Writes both old and new; reads old |
| N+1 (migrate) | — | Reads and writes new |
| N+2 (contract) | Drop old column/table | Old no longer referenced |

So release N-1 always runs against release N's schema. Rules:

- Never rename or drop in the same release that stops using something.
- Never add a `NOT NULL` column without a default in an expand step.
- A destructive (contract) migration ships only after the release that stopped using the
  object has been in production long enough that you would not roll back past it.
- If a migration itself is broken, fix forward with a new migration. Restoring the database
  from backup ([OPERATIONS.md](OPERATIONS.md) §4) is the last resort, and loses writes made
  since the backup.

## 7. Artifact smoke test

Before publishing, the release workflow installs the RPM on a clean Leap container and
checks the signature, install scripts, file layout, Python imports, `nginx -t`, and unit
syntax (see [CI.md](../CI.md)). It cannot start systemd services; the staging deploy is
where the running service is proven.
