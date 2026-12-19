#
# RPM spec template (python-wsgi-opensuse profile §10).
# Replace APP_SLUG, APP_NAME, the URL, and the Python version before use.
#

Name:           APP_SLUG
Version:        1.0.0
Release:        %{?build_number}%{!?build_number:1}%{?dist}
Summary:        APP_NAME
License:        GPL-3.0-or-later
URL:            https://github.com/example/APP_SLUG
Source0:        %{name}-%{version}.tar.gz
# Pure Python: the venv is built on the target in %post, so nothing here is arch-specific.
BuildArch:      noarch
%global debug_package %{nil}

BuildRequires:  systemd-rpm-macros
%{?systemd_ordering}
Requires(pre):  shadow
# File require so any provider of python3.13 satisfies it.
Requires:       /usr/bin/python3.13
Requires:       nginx
Requires:       openssl
# The database may live on another host; install the server locally only when wanted.
Recommends:     mariadb
Provides:       user(APP_SLUG)
Provides:       group(APP_SLUG)

%global app_units APP_SLUG.service APP_SLUG-cloudflare-ip.service APP_SLUG-cloudflare-ip.timer APP_SLUG-backup.service APP_SLUG-backup.timer APP_SLUG-backup.service APP_SLUG-backup.timer

%description
APP_NAME — short description.

%prep
%setup -q

%build

%install
mkdir -p %{buildroot}/opt/APP_SLUG/packaging
mkdir -p %{buildroot}/etc/APP_SLUG
mkdir -p %{buildroot}%{_unitdir}
mkdir -p %{buildroot}/etc/nginx/vhosts.d
mkdir -p %{buildroot}/etc/nginx/conf.d
mkdir -p %{buildroot}/var/lib/APP_SLUG
mkdir -p %{buildroot}/var/backups/APP_SLUG
mkdir -p %{buildroot}/var/backups/APP_SLUG

cp -r app scripts migrations wsgi.py requirements.txt %{buildroot}/opt/APP_SLUG/
cp -r packaging/* %{buildroot}/opt/APP_SLUG/packaging/

cp .env.example %{buildroot}/etc/APP_SLUG/APP_SLUG.conf
install -m 0644 packaging/APP_SLUG.service %{buildroot}%{_unitdir}/
install -m 0644 packaging/APP_SLUG-cloudflare-ip.service %{buildroot}%{_unitdir}/
install -m 0644 packaging/APP_SLUG-cloudflare-ip.timer %{buildroot}%{_unitdir}/
install -m 0644 packaging/APP_SLUG-backup.service %{buildroot}%{_unitdir}/
install -m 0644 packaging/APP_SLUG-backup.timer %{buildroot}%{_unitdir}/
install -m 0644 packaging/APP_SLUG-backup.service %{buildroot}%{_unitdir}/
install -m 0644 packaging/APP_SLUG-backup.timer %{buildroot}%{_unitdir}/
install -m 0644 packaging/APP_SLUG.conf %{buildroot}/etc/nginx/vhosts.d/
install -m 0644 packaging/APP_SLUG-security-headers.conf %{buildroot}/etc/nginx/
install -m 0644 packaging/APP_SLUG-cloudflare-ip.conf %{buildroot}/etc/nginx/conf.d/

%pre
getent group nginx >/dev/null || groupadd -r nginx
getent group APP_SLUG >/dev/null || groupadd -r APP_SLUG
getent passwd APP_SLUG >/dev/null || \
    useradd -r -g APP_SLUG -d /opt/APP_SLUG -s /sbin/nologin \
    -c "APP_NAME Daemon User" APP_SLUG
usermod -aG nginx APP_SLUG || true
%service_add_pre %{app_units}

%post
# Reuse the venv across upgrades; rebuild it when the interpreter version changed.
if ! /opt/APP_SLUG/venv/bin/python -c 'import sys; sys.exit(sys.version_info[:2] != (3, 13))' 2>/dev/null; then
    /usr/bin/python3.13 -m venv --clear /opt/APP_SLUG/venv
fi
/opt/APP_SLUG/venv/bin/pip install --disable-pip-version-check --require-hashes \
    -r /opt/APP_SLUG/requirements.txt

# Code and venv are root-owned so a compromised app process cannot rewrite them.
chown -R root:root /opt/APP_SLUG
chmod -R go-w /opt/APP_SLUG
# The app user writes the secrets file here on first start (ADR-013).
install -d -m 0750 -o APP_SLUG -g APP_SLUG /etc/APP_SLUG

# Placeholder origin certificate so nginx -t passes before the real one is installed.
# Replace with a Cloudflare Origin CA or public certificate (docs/DEPLOYMENT.md).
if [ ! -f /etc/nginx/ssl/APP_SLUG.crt ]; then
    install -d -m 0750 /etc/nginx/ssl
    openssl req -x509 -nodes -newkey rsa:2048 -days 30 -subj "/CN=APP_SLUG-placeholder" \
        -keyout /etc/nginx/ssl/APP_SLUG.key -out /etc/nginx/ssl/APP_SLUG.crt 2>/dev/null
    chmod 0600 /etc/nginx/ssl/APP_SLUG.key
fi

# Drop the pre-rename generic Cloudflare conf (duplicate real_ip directives break nginx -t).
rm -f /etc/nginx/conf.d/cloudflare-real-ip.conf

%service_add_post %{app_units}
nginx -t && systemctl reload nginx.service || echo "nginx config test failed; fix and reload nginx manually"

%preun
%service_del_preun %{app_units}

%postun
# On upgrade this try-restarts the app, so ExecStartPre migrations run for the new release.
%service_del_postun %{app_units}
if [ "$1" -eq 0 ]; then
    rm -rf /opt/APP_SLUG/venv
fi

%files
%defattr(-, root, root, -)
/opt/APP_SLUG/
%{_unitdir}/APP_SLUG.service
%{_unitdir}/APP_SLUG-cloudflare-ip.service
%{_unitdir}/APP_SLUG-cloudflare-ip.timer
%{_unitdir}/APP_SLUG-backup.service
%{_unitdir}/APP_SLUG-backup.timer
%{_unitdir}/APP_SLUG-backup.service
%{_unitdir}/APP_SLUG-backup.timer
%config(noreplace) /etc/nginx/vhosts.d/APP_SLUG.conf
%config(noreplace) /etc/nginx/APP_SLUG-security-headers.conf
%config(noreplace) /etc/nginx/conf.d/APP_SLUG-cloudflare-ip.conf
%dir %attr(0750, APP_SLUG, APP_SLUG) /etc/APP_SLUG/
%config(noreplace) %attr(0640, APP_SLUG, APP_SLUG) /etc/APP_SLUG/APP_SLUG.conf
%dir %attr(0750, APP_SLUG, APP_SLUG) /var/lib/APP_SLUG/
%dir %attr(0750, APP_SLUG, APP_SLUG) /var/backups/APP_SLUG/
%license LICENSE
%doc README.md CHANGELOG.md
