## Summary

<!-- What changes and why. Link the issue if there is one. -->

## Type of change

- [ ] Feature
- [ ] Bug fix
- [ ] Platform / packaging / CI (no business-logic change — ADR-011)
- [ ] Dependency update
- [ ] Documentation

## Checklist

- [ ] `make check` passes locally (Ruff, pytest with coverage, pip-audit)
- [ ] Tests added or updated for the change
- [ ] `CHANGELOG.md` updated under **Unreleased**
- [ ] Migrations: new file only (no edits to applied files), re-runnable, and expand/contract safe (the previous release still works against the new schema)
- [ ] Config: new keys added to `.env.example` and `docs/DEPLOYMENT.md`
- [ ] User-facing change: `app/static/manual.html` updated
- [ ] Security-relevant change called out below (auth, secrets, input handling, headers)

## Deployment notes

<!-- Anything operators must do: config changes, manual steps, rollback caveats. "None" is fine. -->
