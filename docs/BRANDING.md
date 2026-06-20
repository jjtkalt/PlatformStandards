# Branding tokens for platform apps

When an application is part of CONvergence / CVG, use tokens from the official guide:

**Source:** [CONvergence Branding Style and Usage Guide (2016)](https://www.convergenceevents.org/wp-origin/uploads/2015/02/ConvergenceBrandingGuide_2016.pdf)

## Core colors

| Name | Hex | Usage |
|------|-----|--------|
| CONvergence Purple | `#92278f` | `--brand-purple`, `--primary`, headers |
| CONvergence Green | `#8dc63f` | `--brand-green`, `--accent`, success highlights |

## Typography

| Use | Font stack |
|-----|------------|
| Body | `Arial, "Myriad Pro", Helvetica, sans-serif` |
| Headings (web) | Same as body, or display font if licensed |

Minimum body size: 8pt equivalent (~14px on web).

## Naming

- Convention: **CONvergence** (capital CON).
- Parent org: **Convergence Events** (no CON capitalization).

## Recommended `:root` block

Copy from [templates/app/static/css/base.css](../templates/app/static/css/base.css).

## Non-CVG apps

Apps outside CONvergence may replace `--brand-purple` / `--brand-green` but **keep token names** so shared components and manuals remain portable.
