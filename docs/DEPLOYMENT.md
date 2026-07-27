# Deployment guide (template)

Replace `<app>`, `<App Name>`, and example hostnames before use.

## Prerequisites

- openSUSE Leap 16
- MariaDB, nginx, Python 3.13+
- Cloudflare DNS proxy enabled, SSL mode **Full (strict)**
- Origin TLS certificate (Let's Encrypt or Cloudflare origin cert)

## Install via RPM

```bash
sudo rpm -Uvh <app>-1.0.0-1.x86_64.rpm
sudo vi /etc/<app>/<app>.conf    # DB credentials, ADMIN_PASSWORD, SMTP, etc.
# SECRET_KEY auto-generated in /etc/<app>/secrets on first service start
sudo systemctl enable --now <app>
sudo nginx -t && sudo systemctl reload nginx
```

## Manual install

```bash
sudo useradd -r -d /opt/<app> -s /sbin/nologin <app>
sudo mkdir -p /opt/<app> /etc/<app> /var/log/<app>
sudo cp -r app scripts migrations wsgi.py requirements.txt /opt/<app>/
python3 -m venv /opt/<app>/venv
/opt/<app>/venv/bin/pip install -r /opt/<app>/requirements.txt
sudo cp .env.example /etc/<app>/<app>.conf
sudo cp packaging/<app>.service packaging/<app>-cloudflare-ip.service \
        packaging/<app>-cloudflare-ip.timer /usr/lib/systemd/system/
sudo cp packaging/<app>.conf /etc/nginx/vhosts.d/
sudo cp packaging/<app>-cloudflare-ip.conf /etc/nginx/conf.d/
sudo systemctl daemon-reload
sudo systemctl enable --now <app>
```

## Database

Migrations run automatically on service start (secrets file, schema, seed data, bootstrap admin where applicable). Manual run:

```bash
cd /opt/<app>
/opt/<app>/venv/bin/python scripts/migrate.py
```

Create database and user in MariaDB before first start:

```sql
CREATE DATABASE <dbname> CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER '<user>'@'localhost' IDENTIFIED BY '...';
GRANT ALL ON <dbname>.* TO '<user>'@'localhost';
```

**Secrets:** Back up `/etc/<app>/secrets` separately from MariaDB dumps. To rotate `SECRET_KEY`: stop service, delete the secrets file, start service.

**HA:** Inject the same `SECRET_KEY` via process environment on all nodes, or share the secrets file mount.

## Cloudflare origin HTTPS

1. Install valid cert on origin (paths in `packaging/<app>.conf`).
2. Cloudflare dashboard → SSL/TLS → **Full (strict)**.
3. Confirm `/etc/nginx/conf.d/<app>-cloudflare-ip.conf` is installed and loaded **exactly once** (openSUSE: via `conf.d/*.conf` in the main `nginx.conf`; do not re-include from the vhost). Enabling `<app>` also starts `<app>-cloudflare-ip.timer` (via master `Requires=`). One-shot: `systemctl start <app>-cloudflare-ip.service`.
4. Confirm the vhost rate-limits proxied traffic (`limit_req` on `location /`; zone defined in http context). Without real-IP, Cloudflare edge addresses share one bucket.

## Verification

- `curl -I https://<hostname>/` returns 200/302.
- `systemctl status <app>` active.
- `journalctl -u <app> -n 50` shows migration success.
- Session cookies work over HTTPS (`SESSION_COOKIE_SECURE=true` in production).
- Oversized upload / missing path / upstream down show branded pages under `/static/errors/` (not stock Nginx HTML) — see [ERROR_PAGES.md](ERROR_PAGES.md).
