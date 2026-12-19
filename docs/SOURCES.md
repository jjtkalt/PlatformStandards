# Reference sources

Standards in this repository were derived from the following projects and documents during the June 2026 platform alignment.

| Source | Path / URL | What we took |
|--------|------------|--------------|
| OS-Pariah-Portal | `/home/tskeeley/Documents/Repos/OS-Pariah-Portal` | `scripts/migrate.py`, systemd pre-start chain, master `Before=`/`Requires=` for package timers, `<app>-cloudflare-ip` real-IP updater, dev docs depth, RPM spec pattern, `ci-tests.yml`, `release-rpm.yml` |
| CVGBudget | `/home/tskeeley/Documents/Repos/CVG/CVGBudget` | Tabbed `manual.html`, PyMySQL app layout, `ensure_secrets.py` |
| CVGReimbursement | `/home/tskeeley/Documents/Repos/CVG/CVGReimbursment` | Integration pytest, worker timers, SQLAlchemy app patterns, `ensure_bootstrap_admin()` and `ensure_secrets.py` in `migrate.py`, branded error pages (client + Flask + Nginx `static/errors/`, ADR-016) |
| CONvergence Branding Guide | https://www.convergenceevents.org/wp-origin/uploads/2015/02/ConvergenceBrandingGuide_2016.pdf | Purple `#92278f`, green `#8dc63f`, typography |
| Cloudflare | https://www.cloudflare.com/ips-v4 | Origin real-IP ranges in `<app>-cloudflare-ip.conf` |
| Team decisions | 2026-06-20 conversation | `/opt/<app>/`, HTTPS origin, drop Flask-Migrate, no business logic changes during alignment |
| Team decisions | 2026-06-21 conversation | Single initial migration, bootstrap admin via `migrate.py` (ADR-012), auto-generated secrets file (ADR-013), GitHub CI/release workflows (ADR-014) |
| Team decisions | 2026-07-19 conversation | Package timers via master `Before=`/`Requires=` (not separate enable); app-owned Cloudflare real-IP conf + daily root updater |
| Team decisions | 2026-07-26 conversation | Branded HTTP error pages and three-layer handling (ADR-016); serve `manual.html` from `app/static/` via Nginx (ADR-005 amendment); Nginx `limit_req` on proxied `location /` (5r/s default) |

| OS-Pariah-Portal (2026-12 back-port) | `requirements.in`, `Makefile`, `scripts/check_local.py`, `.github/dependabot.yml`, `ci-tests.yml` `migrate` job, `release-rpm.yml` `ci-gate` + checksums, `os-pariah-backup.timer`, root-owned code tree | Hash-locked dependencies (ADR-018), release gate (ADR-019), MariaDB migrate job (ADR-014 amendment), backup timer (ADR-023), `ExecStartPre=+` (ADR-009 amendment) |
| Mozilla SSL Configuration Generator | https://ssl-config.mozilla.org/ | "Intermediate" TLS profile for the vhost template |
| Cloudflare | https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/ | Origin lockdown options (ADR-021) |
| GitHub docs | Rulesets, reusable workflows, artifact attestations, dependency review | ADR-020, ADR-021, ADR-024 |
| Team decisions | 2026-12-19 conversation | Standards review: core/profile/overlay split (ADR-017), GitHub configuration, supply chain, delivery/rollback, operations, governance; v1.0.0 |

When updating standards, edit [ARCHITECTURE-DECISIONS.md](../ARCHITECTURE-DECISIONS.md) and this file together.
