# Supply chain and security scanning (core C9, C10)

What goes into a release, how we know it is what we built, and how the running origin is
protected. Rationale: **ADR-018** (hash-locked dependencies) and **ADR-021** (supply chain).

---

## 1. Dependencies

| Rule | python-wsgi-opensuse implementation |
|------|--------------------------------------|
| Direct dependencies are declared by hand; the full tree is **locked with hashes** | `requirements.in` → `requirements.txt` via `pip-compile --generate-hashes` (`make lock`); same for `requirements-dev.in` |
| Every install verifies hashes | `pip install --require-hashes` in CI, RPM `%post`, `scripts/sync_requirements.py`, `make sync` |
| Dev tooling is locked separately and never shipped | `requirements-dev.txt` constrained by `requirements.txt` (`-c`) |
| Updates arrive as reviewable PRs | Dependabot weekly grouped PRs to `develop` for pip and GitHub Actions ([template](../../templates/.github/dependabot.yml)) |
| Known vulnerabilities block merges | CI `audit` job (`pip-audit --strict`) and `dependency-review` on PRs |

When an advisory has no fix yet, either pin to an unaffected version or add a time-boxed
`--ignore-vuln <ID>` to the `audit` job with an issue link and expiry date in a comment.

## 2. Source and workflow security

- **CodeQL** ([codeql.yml](../../templates/.github/workflows/codeql.yml)) on push, PR, and
  weekly, with the `security-extended` suite for `python` and `actions`.
- **Ruff `S` rules** recommended for faster feedback in the editor ([LINTING.md](../LINTING.md)).
- **Secret scanning with push protection** ([GITHUB.md](GITHUB.md) §6). Secrets that reach a
  commit are rotated, not just deleted.
- **Workflow hardening:**
  - Third-party actions pinned to full commit SHAs with a `# vX.Y.Z` comment; Dependabot
    bumps both.
  - Default token `contents: read`; jobs request extra permissions individually.
  - `actions/checkout` with `persist-credentials: false`.
  - Never interpolate `${{ github.event.* }}` text (titles, branch names, bodies) directly
    into `run:` scripts — pass it through `env:` (the templates do this for the release tag).
  - No `pull_request_target` workflows that check out PR code.

## 3. Build integrity and release artifacts

The release workflow ([release-rpm.yml](../../templates/.github/workflows/release-rpm.yml))
produces, for every release:

| Artifact | Purpose | Verify with |
|----------|---------|-------------|
| Signed RPM | Integrity and origin for `zypper`/`rpm` | `rpm --import RPM-GPG-KEY-<app>; rpm -K <app>-X.Y.Z-N.noarch.rpm` |
| `RPM-GPG-KEY-<app>` | Public signing key | Compare fingerprint with the one published in `SECURITY.md` |
| `SHA256SUMS` | Download integrity | `sha256sum -c SHA256SUMS` |
| `<app>.spdx.json` | SBOM (SPDX) of the packaged tree | Feed to vulnerability scanners / inventory |
| Build provenance attestation | Proves the RPM was built by this repo's workflow from the tagged commit | `gh attestation verify <rpm> --repo ORG/REPO` |

Signing keys are dedicated to package signing, stored only in the `release` environment,
rotated on staff changes, and their fingerprint is published in `SECURITY.md`.

The runtime dependency set is fixed by the hash-locked `requirements.txt` inside the RPM, so
two installs of the same release get identical Python packages.

## Origin lockdown

Cloudflare Full (strict) encrypts the Cloudflare → origin hop but does not stop someone who
learns the origin IP from bypassing Cloudflare (and its WAF, rate limiting, and DDoS
protection). The origin MUST accept web traffic only from Cloudflare. Use at least one, and
preferably both:

**A. Firewall allow-list (firewalld on openSUSE)**

```bash
firewall-cmd --permanent --new-ipset=cloudflare4 --type=hash:net
firewall-cmd --permanent --new-ipset=cloudflare6 --type=hash:net --option=family=inet6
for net in $(curl -fsS https://www.cloudflare.com/ips-v4); do
  firewall-cmd --permanent --ipset=cloudflare4 --add-entry="$net"; done
for net in $(curl -fsS https://www.cloudflare.com/ips-v6); do
  firewall-cmd --permanent --ipset=cloudflare6 --add-entry="$net"; done
firewall-cmd --permanent --zone=public --remove-service=http --remove-service=https
firewall-cmd --permanent --zone=public --add-rich-rule='rule family=ipv4 source ipset=cloudflare4 service name=https accept'
firewall-cmd --permanent --zone=public --add-rich-rule='rule family=ipv6 source ipset=cloudflare6 service name=https accept'
firewall-cmd --reload
```

Refresh the ipsets from the same daily job that updates `<app>-cloudflare-ip.conf`
(profile §6) so both use the same ranges. Keep SSH reachable from your admin networks only.
If the host has multiple Cloudflare-fronted apps, manage the ipsets once per host.

**B. Authenticated Origin Pulls (mTLS)**

Enable in Cloudflare (SSL/TLS → Origin Server), install Cloudflare's origin-pull CA, and
uncomment the `ssl_client_certificate` / `ssl_verify_client on` lines in the vhost template.
Requests that did not come through your Cloudflare zone then fail the TLS handshake.

**Verify:** from a host outside Cloudflare, `curl -kI https://<origin-ip>/ -H 'Host: <hostname>'`
must time out (A) or fail the handshake (B).

## 4. Runtime hardening (summary)

Covered in the profile: dedicated service user, root-owned read-only code tree, systemd
sandboxing (profile §5), security headers including CSP (profile §6), rate limiting, and
production refusal of default credentials (profile §4).
