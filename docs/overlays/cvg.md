# Overlay: CONvergence / CVG

Organization-specific requirements for CONvergence (CVG) applications. Apply on top of the
[core standard](../core/CORE.md) and the stack profile in use (normally
[python-wsgi-opensuse](../profiles/python-wsgi-opensuse.md)).

## Branding

- CSS tokens from the CONvergence Branding Guide — see [BRANDING.md](../BRANDING.md) and
  [ADR-004](../../ARCHITECTURE-DECISIONS.md#adr-004-convergence-branding-tokens).
- `--brand-purple: #92278f`, `--brand-green: #8dc63f`, Arial / Myriad Pro font stack.
- Spelling: **CONvergence** (product/event), **Convergence Events** (parent org).

## License

- **GNU GPL v3** (`GPL-3.0-or-later` in RPM `License:`), `LICENSE` file at the repo root.

## Hosting

- CVG infrastructure deploys with the python-wsgi-opensuse profile (RPM on openSUSE Leap 16,
  Cloudflare Full (strict)). Other profiles need an ADR in the app repo.

## Non-CVG applications

Skip this overlay. Keep the CSS token **names** from the profile so shared components and
manuals stay portable; choose your own values and license and record them in the README.
