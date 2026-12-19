# Deployment guide (template)

Copy to the app's `docs/DEPLOYMENT.md` and replace `<app>`, `<App Name>`, and example
hostnames. Standards: [profile](profiles/python-wsgi-opensuse.md),
[core/DELIVERY.md](core/DELIVERY.md), [core/OPERATIONS.md](core/OPERATIONS.md).

## Prerequisites

- openSUSE Leap 16 with `python313`, nginx, firewalld
- MariaDB (local or remote), same major/minor as CI and staging
- Cloudflare DNS proxy enabled, SSL mode **Full (strict)**
- Origin TLS certificate (Cloudflare Origin CA or public certificate)

## Database

Create the database and user before first start:

```sql
CREATE DATABASE <dbname> CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER '<user>'@'localhost' IDENTIFIED BY '...';
GRANT ALL ON <dbname>.* TO '<user>'@'localhost';
```

## Install from the package repository (recommended)

```bash
sudo rpm --import https://repo.example.org/<app>/RPM-GPG-KEY-<app>
sudo zypper ar -f -c https://repo.example.org/<app>/ <app>
sudo zypper install <app>
sudoedit /etc/<app>/<app>.conf    # DB_*, ADMIN_PASSWORD (required in production), SMTP, etc.
# SECRET_KEY is auto-generated in /etc/<app>/secrets on first start
sudo systemctl enable --now <app> # also starts the packaged timers
```

Without a repository: download the RPM, `SHA256SUMS`, and `RPM-GPG-KEY-<app>` from the
GitHub release, then `sha256sum -c SHA256SUMS`, `rpm --import`, `rpm -K`, and
`sudo zypper install ./<app>-X.Y.Z-N.noarch.rpm`. Optionally
`gh attestation verify <rpm> --repo ORG/REPO`.

## TLS and Cloudflare

1. Replace the placeholder certificate the RPM created at `/etc/nginx/ssl/<app>.crt` /
   `<app>.key` with a Cloudflare Origin CA (or public) certificate; `sudo nginx -t &&
   sudo systemctl reload nginx`.
2. Cloudflare dashboard → SSL/TLS → **Full (strict)**.
3. **Lock the origin to Cloudflare** (firewalld allow-list and/or Authenticated Origin
   Pulls) — see [core/SUPPLY-CHAIN.md](core/SUPPLY-CHAIN.md#origin-lockdown).
4. Confirm `/etc/nginx/conf.d/<app>-cloudflare-ip.conf` is loaded **exactly once**
   (`nginx -T`). Enabling `<app>` also starts `<app>-cloudflare-ip.timer`.
5. Confirm rate limiting on `location /` and that security headers appear on static files
   too: `curl -sI https://<hostname>/static/css/base.css | grep -i strict-transport`.

## Upgrade

```bash
sudo zypper refresh <app> && sudo zypper install <app>=X.Y.Z
scripts/verify_deploy.sh X.Y.Z <hostname>
```

The package restarts the service on upgrade; `ExecStartPre` syncs dependencies and runs
migrations. Deploy to staging first ([core/DELIVERY.md](core/DELIVERY.md)).

## Rollback

```bash
sudo zypper install --oldpackage <app>=<previous-version>
scripts/verify_deploy.sh <previous-version> <hostname>
```

The database is not rolled back; expand/contract migrations keep the previous release
compatible ([core/DELIVERY.md](core/DELIVERY.md) §6).

## Manual install (development hosts only)

```bash
sudo useradd -r -d /opt/<app> -s /sbin/nologin <app>
sudo mkdir -p /opt/<app> /etc/<app> /var/lib/<app> /var/backups/<app>
sudo cp -r app scripts migrations wsgi.py requirements.txt /opt/<app>/
sudo python3.13 -m venv /opt/<app>/venv
sudo /opt/<app>/venv/bin/pip install --require-hashes -r /opt/<app>/requirements.txt
sudo cp .env.example /etc/<app>/<app>.conf
sudo chown <app>:<app> /etc/<app> /var/lib/<app> /var/backups/<app>
sudo cp packaging/<app>.service packaging/<app>-*.service packaging/<app>-*.timer \
        /usr/lib/systemd/system/
sudo cp packaging/<app>.conf /etc/nginx/vhosts.d/
sudo cp packaging/<app>-security-headers.conf /etc/nginx/
sudo cp packaging/<app>-cloudflare-ip.conf /etc/nginx/conf.d/
sudo systemctl daemon-reload
sudo systemctl enable --now <app>
```

## Secrets

Back up `/etc/<app>/secrets` separately from MariaDB dumps. Rotate `SECRET_KEY`: stop
service, delete the secrets file, start service. **HA:** inject the same `SECRET_KEY` via
process environment on all nodes, or share the secrets file.

## Verification

- `scripts/verify_deploy.sh X.Y.Z <hostname>` passes (service active, `/healthz` 200 with
  the expected version, no migration errors).
- `systemd-analyze security <app>` exposure score reviewed.
- Session cookies work over HTTPS (`SESSION_COOKIE_SECURE=true` in production).
- Oversized upload / missing path / upstream down show branded pages under
  `/static/errors/` — see [ERROR_PAGES.md](ERROR_PAGES.md).
- The origin is not reachable directly: `curl -kI https://<origin-ip>/ -H 'Host: <hostname>'`
  from outside Cloudflare fails.
