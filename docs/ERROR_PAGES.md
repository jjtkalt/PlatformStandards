# Branded HTTP error pages

Users should never see bare Nginx or Werkzeug error chrome for common failures. Platform apps use **three complementary layers** so recoverable mistakes and outages stay on-brand.

**Reference:** CVGReimbursement (`app/error_handlers.py`, `app/static/errors/`, client upload-size check). See [ADR-016](../ARCHITECTURE-DECISIONS.md#adr-016-branded-error-pages-and-three-layer-handling).

---

## Three layers

| Layer | When it runs | Mechanism |
|-------|----------------|-----------|
| **1. Client-side prevention** | Before the request leaves the browser | JS checks (e.g. file size vs `data-max-upload-bytes`); show flash-style message; block submit |
| **2. Application handlers** | Request reaches Gunicorn/Flask | `@app.errorhandler` → Jinja templates extending `base.html` (session, nav, CSS tokens) |
| **3. Reverse-proxy static pages** | Nginx rejects before/without the app (body too large, upstream down, denied path, missing static file) | `error_page NNN /static/errors/….html` served from `app/static/errors/` |

Do **not** enable `proxy_intercept_errors` by default. Let Flask’s themed responses pass through for proxied requests; Nginx static pages cover errors Nginx generates itself.

---

## Required status codes

| Code | Flask (Jinja) | Nginx static | Notes |
|------|---------------|--------------|--------|
| **401** | Yes | Yes | Explicit `abort(401)`; Flask-Login may still redirect to login for `@login_required` |
| **403** | Yes | Yes | Role denials; Nginx `deny` (e.g. dotfiles) |
| **404** | Yes | Yes | Keep messages generic for magic links / tokens (no oracle) |
| **413** | Yes | Yes | Align `client_max_body_size` with app `MAX_CONTENT_LENGTH` / upload setting |
| **500** | Yes | — | App bugs while Gunicorn is up |
| **502 / 503 / 504** | — | **50x** page | Upstream down/timeout; use one branded `50x.html` |

---

## Layout

```
app/
├── error_handlers.py          # register_error_handlers(app)
├── static/errors/
│   ├── 401.html
│   ├── 403.html
│   ├── 404.html
│   ├── 413.html
│   └── 50x.html
└── templates/errors/
    ├── http_error.html        # shared 401/403/404/500
    └── 413.html               # may include live max size
```

Static pages: link `/static/css/base.css`, reuse brand header + `.flash` classes, offer Home / Go back (and Sign in for 401).

---

## Nginx snippet

```nginx
error_page   401 /static/errors/401.html;
error_page   403 /static/errors/403.html;
error_page   404 /static/errors/404.html;
error_page   413 /static/errors/413.html;
error_page   500 502 503 504 /static/errors/50x.html;
```

Keep `client_max_body_size` documented next to the app upload limit. Prefer client-side size checks on every `enctype="multipart/form-data"` form.

---

## Checklist

- [ ] Flask handlers for 401, 403, 404, 413, 500
- [ ] Static pages under `app/static/errors/` for 401, 403, 404, 413, 50x
- [ ] Nginx `error_page` directives (no openSUSE default `/50x.html` from `/srv/www/htdocs/`)
- [ ] Upload forms: client size guard + documented max size
- [ ] Tests assert themed HTML (and generic 404 for invalid guest/invite tokens)
