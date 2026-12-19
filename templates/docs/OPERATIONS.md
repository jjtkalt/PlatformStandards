# <App Name> — Operations runbook

Copy to `docs/OPERATIONS.md` and fill in every section. Standard: PlatformStandards
`docs/core/OPERATIONS.md`. Keep this current; it is what on-call reads at 3 a.m.

## Service overview

| Item | Value |
|------|-------|
| Hostnames (production / staging) | `app.example.org` / `app-staging.example.org` |
| Hosts | |
| Units | `<app>.service` (+ timers pulled in by it: `<app>-cloudflare-ip.timer`, `<app>-backup.timer`, …) |
| Database | MariaDB `<db>` on `<host>` |
| Owners / escalation | Team, rotation or channel, backup contact |
| Alert destination | |
| RPO / RTO | 24 h / 4 h (or app-specific) |

## Health and monitoring

- Health: `https://<host>/healthz` — expected `200 {"status":"ok"}`.
- Uptime monitor: <tool and link>.
- Certificate expiry monitor: <tool and link>.
- Backup dead-man's switch: <link>.

## Common procedures

### Deploy / upgrade
See `docs/DEPLOYMENT.md` and PlatformStandards `docs/core/DELIVERY.md`. Verify with
`scripts/verify_deploy.sh <version> <hostname>`.

### Roll back
`sudo zypper install --oldpackage <app>=<previous-version>`, then verify.

### Restart
`sudo systemctl restart <app>` (re-runs dependency sync and migrations).

### Rotate SECRET_KEY
Stop service → delete `/etc/<app>/secrets` → start service. All sessions are invalidated.

### Reset admin password
<app-specific command, e.g. `flask seed-admin`>.

## Backups and restore

- Location: `/var/backups/<app>/` (local), <off-host target>.
- Secrets/config backup: <where>.
- Restore steps: <tested steps>.

| Restore drill date | Backup used | Duration | Result / notes |
|--------------------|-------------|----------|----------------|
| | | | |

## Logs

- App: `journalctl -u <app>` (retention: <value>).
- Nginx: `/var/log/nginx/`.
- Workers: `journalctl -u '<app>-*'`.

## Known issues and alerts

| Alert / symptom | Likely cause | Action |
|-----------------|--------------|--------|
| `/healthz` 503 | Database unreachable | Check `mariadb.service`, credentials in conf |
| Service fails to start | Migration error or dependency sync failure | `journalctl -u <app> -n 100`; fix forward or roll back |
| 429s for many users | Real-IP not restored (all traffic from Cloudflare edges) | `nginx -T | grep set_real_ip_from`; run `<app>-cloudflare-ip.service` |
