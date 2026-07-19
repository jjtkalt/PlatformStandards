#
# RPM spec template — replace APP_SLUG, APP_NAME, URLs, Python version
#

Name:           APP_SLUG
Version:        1.0.0
Release:        %{?build_number}%{!?build_number:1}%{?dist}
Summary:        APP_NAME

License:        GPL-3.0-or-later
URL:            https://github.com/example/APP_SLUG
Source0:        %{name}-%{version}.tar.gz
BuildArch:      x86_64

Requires:       python313
Requires:       python313-devel
Requires:       nginx
Requires:       mariadb

%description
APP_NAME — short description.

%prep
%setup -q

%pre
getent group nginx >/dev/null || groupadd -r nginx
getent group APP_SLUG >/dev/null || groupadd -r APP_SLUG
getent passwd APP_SLUG >/dev/null || \
    useradd -r -g APP_SLUG -d /opt/APP_SLUG -s /sbin/nologin \
    -c "APP_NAME Daemon User" APP_SLUG
usermod -aG nginx APP_SLUG || true

%install
mkdir -p %{buildroot}/opt/APP_SLUG
mkdir -p %{buildroot}/etc/APP_SLUG
mkdir -p %{buildroot}/usr/lib/systemd/system
mkdir -p %{buildroot}/etc/nginx/vhosts.d
mkdir -p %{buildroot}/etc/nginx/conf.d
mkdir -p %{buildroot}/var/log/APP_SLUG

cp -r app scripts migrations wsgi.py requirements.txt manual.html %{buildroot}/opt/APP_SLUG/
cp -r packaging/* %{buildroot}/opt/APP_SLUG/packaging/

cp .env.example %{buildroot}/etc/APP_SLUG/APP_SLUG.conf
cp packaging/APP_SLUG.service %{buildroot}/usr/lib/systemd/system/
cp packaging/APP_SLUG-cloudflare-ip.service %{buildroot}/usr/lib/systemd/system/
cp packaging/APP_SLUG-cloudflare-ip.timer %{buildroot}/usr/lib/systemd/system/
cp packaging/APP_SLUG.conf %{buildroot}/etc/nginx/vhosts.d/
cp packaging/APP_SLUG-cloudflare-ip.conf %{buildroot}/etc/nginx/conf.d/

%post
/usr/bin/python3.13 -m venv /opt/APP_SLUG/venv
/opt/APP_SLUG/venv/bin/pip install --upgrade pip
/opt/APP_SLUG/venv/bin/pip install -r /opt/APP_SLUG/requirements.txt
chown -R APP_SLUG:APP_SLUG /opt/APP_SLUG /var/log/APP_SLUG
install -d -m 0750 -o APP_SLUG -g APP_SLUG /etc/APP_SLUG
systemctl daemon-reload
# Drop pre-rename generic Cloudflare conf if present (avoid duplicate real_ip directives).
if [ -f /etc/nginx/conf.d/cloudflare-real-ip.conf ]; then
    rm -f /etc/nginx/conf.d/cloudflare-real-ip.conf
fi
nginx -t && systemctl reload nginx.service || echo "Fix nginx manually"

%files
/opt/APP_SLUG/
%dir %attr(0755, APP_SLUG, APP_SLUG) /var/log/APP_SLUG/
/usr/lib/systemd/system/APP_SLUG.service
/usr/lib/systemd/system/APP_SLUG-cloudflare-ip.service
/usr/lib/systemd/system/APP_SLUG-cloudflare-ip.timer
%config(noreplace) /etc/nginx/vhosts.d/APP_SLUG.conf
%config(noreplace) /etc/nginx/conf.d/APP_SLUG-cloudflare-ip.conf
%config(noreplace) %attr(0640, APP_SLUG, APP_SLUG) /etc/APP_SLUG/APP_SLUG.conf
