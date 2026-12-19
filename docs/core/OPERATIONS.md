# Operations (core C12)

What every production app needs so that someone other than its author can run it: logs that
are kept, a health signal, alerts that reach a person, and backups that have actually been
restored. Rationale: **ADR-023**.

Each app documents its specifics in `docs/OPERATIONS.md`, starting from the
[template](../../templates/docs/OPERATIONS.md).

---

## 1. Logging

- Applications log to **stdout/stderr**; systemd captures it in the journal. File logging
  under `/var/log/<app>/` only when a consumer needs files, and then with a logrotate rule.
- Gunicorn access logging stays off; Nginx access logs are the request record (openSUSE
  rotates `/var/log/nginx/` via logrotate).
- Each log line carries a level and, for requests, a request ID (`X-Request-ID` from Nginx
  `$request_id` passed through the proxy) so app and Nginx lines can be correlated.
- Never log secrets, session tokens, passwords, or full request bodies.
- **Journal retention** is set per host in `/etc/systemd/journald.conf.d/retention.conf`:

  ```ini
  [Journal]
  Storage=persistent
  SystemMaxUse=2G
  MaxRetentionSec=90day
  ```

  Adjust to the org's retention policy; forward to a central log store when one exists.

## 2. Health endpoint

Every app exposes `GET /healthz` ([template](../../templates/app/health.py)):

- `200 {"status":"ok","db":"ok","version":"X.Y.Z"}` when the app can query its database.
- `503 {"status":"error","db":"unavailable",...}` otherwise; no exception details.
- No authentication, no writes, no rate limiting (Nginx `location = /healthz` in the
  profile vhost), excluded from access logs.

`/healthz` is used by uptime monitors and by post-deploy verification
([DELIVERY.md](DELIVERY.md) §5).

## 3. Monitoring and alerting

| Check | How | Alert when |
|-------|-----|------------|
| Uptime | External monitor (e.g. Uptime Kuma, Healthchecks, Cloudflare Health Checks) polling `https://<host>/healthz` every 1–5 min | 2 consecutive failures |
| Origin certificate expiry | Monitor the origin cert (Cloudflare Origin CA or public cert) | < 21 days left |
| Failed systemd units / timers | `OnFailure=<app>-alert@%n.service` on app, worker, and backup units; or node exporter `systemd` collector | Any failure |
| Backup freshness | Backup job pings a dead-man's-switch URL (Healthchecks-style) on success | No ping in 26 h |
| Disk space | Host monitoring | `/`, `/var` > 85 % |
| MariaDB | Host monitoring or `mysqld_exporter` | Down, replication lag (if any) |

Alerts go to a **named rotation or channel**, documented in the app's `docs/OPERATIONS.md`,
never only to the author's personal email.

Minimal `OnFailure` handler (mail via the host MTA):

```ini
# /etc/systemd/system/<app>-alert@.service
[Unit]
Description=Alert on failure of %i

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'systemctl status --full --no-pager %i | mail -s "[<app>] %i failed on %H" ops@example.org'
```

## 4. Backup and restore

| What | How | Where |
|------|-----|-------|
| Database | Nightly `mariadb-dump --single-transaction` via `<app>-backup.timer` ([script](../../templates/scripts/backup_db.py)), 14-day local retention | `/var/backups/<app>/`, **copied off-host** daily (encrypted at rest) |
| Secrets file `/etc/<app>/secrets` | Ops backup, **separate** from the dumps (a stolen dump alone must not allow session forgery) | Secret store / encrypted ops backup |
| Config `/etc/<app>/<app>.conf` | Config management or ops backup | With the secrets |
| Uploads `/var/lib/<app>/` (if any) | File-level backup, same schedule as the DB | Off-host |

Targets each app states in its `docs/OPERATIONS.md`: **RPO** (max data loss, default 24 h)
and **RTO** (max time to restore, default 4 h).

**Restore drill:** at least every six months, restore the latest dump into staging (or a
scratch database), start the app against it, and pass the §5 checks from
[DELIVERY.md](DELIVERY.md). Record the date and duration in `docs/OPERATIONS.md`. A backup
that has never been restored is not a backup.

Restore outline:

```bash
sudo systemctl stop <app>
gunzip -c /var/backups/<app>/<app>-<stamp>.sql.gz | mariadb <db_name>
sudo systemctl start <app>        # migrate.py re-applies any newer migrations
scripts/verify_deploy.sh <version>
```

## 5. Routine maintenance

| Task | Cadence |
|------|---------|
| Merge Dependabot PRs; release | Weekly to monthly |
| OS patches (`zypper patch`) on staging, then production | Monthly, or immediately for critical CVEs |
| Review alerts that fired; tune or fix | Monthly |
| Restore drill | Every 6 months |
| Rotate `SECRET_KEY` (invalidates sessions) and DB passwords | Yearly, and on staff changes |
| Confirm Cloudflare ranges in the origin allow-list match the published list | Automatic daily; review quarterly |
