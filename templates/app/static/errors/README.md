# Static error page templates

Copy into `app/static/errors/` and replace `APP_NAME` with the product display name.

Wire Nginx `error_page` directives (see `templates/packaging/nginx-app.conf`) and Flask handlers per [docs/ERROR_PAGES.md](../../../docs/ERROR_PAGES.md).
