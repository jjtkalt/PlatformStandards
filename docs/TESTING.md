# Testing standards (python-wsgi-opensuse profile)

Core requirements: [core/CORE.md](core/CORE.md) C5.

## Philosophy

Tests should prove **real behavior** through HTTP and database layers. Avoid mocking internal
business logic or database access unless the app uses raw SQL without an ORM test double.

**Reference:** CVGReimbursement `tests/` (100+ integration tests, email-only mocking).

## Structure

```
tests/
├── conftest.py              # app + client fixtures
├── test_smoke.py            # /healthz, index, basic routes
├── test_auth.py             # login, sessions, CSRF variants
├── test_packaging_units.py  # optional: systemd/nginx/spec invariants (OS-Pariah pattern)
└── test_*.py                # feature workflows via test_client
```

## SQLAlchemy apps

```python
@pytest.fixture()
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.drop_all()
        db.create_all()
        seed_default_reference_data()
        ensure_default_settings()
    yield application
    # teardown: db.session.remove(); db.drop_all()
```

- `TestConfig`: in-memory SQLite, `TESTING=True`, CSRF off by default.
- Per-module config subclasses for CSRF/production cookie tests.
- Time: set DB timestamps or pass `as_of=` — avoid freezegun unless necessary.

## PyMySQL apps

- Patch `get_db` at route/service import paths with a mock cursor implementing queries your
  tests hit.
- Or use a disposable MariaDB test database (heavier).

## Real MariaDB in CI

SQLite and mocked cursors do not prove the production schema. The required `migrate` job in
`ci-tests.yml` applies every migration against a MariaDB service container twice (see
[CI.md](CI.md)). Apps MAY add a pytest marker (`@pytest.mark.mariadb`) for tests that need
MariaDB-specific behavior and run them in that job.

## Email / external I/O

Patch `send_email` at **every import site** used in the code under test. Capture messages in
a list fixture; assert subject, recipient, body.

Do **not** mock: QBO payload builders (test pure functions), status display logic.

## Coverage

`pytest-cov` runs in CI (`--cov=app`) and in `scripts/check_local.py`. Configuration lives in
`pyproject.toml` (`[tool.coverage.*]`). A floor (`fail_under`) is optional per repo; once set,
raise it over time and never lower it without a note in the PR.

## Health endpoint

Every app exposes `GET /healthz` (see [core/OPERATIONS.md](core/OPERATIONS.md)) and has a
test asserting `200` with a working database and `503` when the database check fails.

## Artifact smoke test

`release-rpm.yml` installs the built RPM on a clean Leap container before publishing (see
[CI.md](CI.md)). That is the test of packaging; unit tests of spec/unit-file invariants are
a cheap complement.

## CI

See [CI.md](CI.md). Copy [ci-tests.yml](../templates/.github/workflows/ci-tests.yml) to
`.github/workflows/ci-tests.yml`.

## What not to test in platform alignment

Platform tasks should not rewrite business workflow tests.
