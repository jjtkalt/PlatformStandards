# Testing standards

## Philosophy

Tests should prove **real behavior** through HTTP and database layers. Avoid mocking internal business logic or database access unless the app uses raw SQL without an ORM test double.

**Reference:** CVGReimbursement `tests/` (100+ integration tests, email-only mocking).

## Structure

```
tests/
├── conftest.py       # app + client fixtures
├── test_smoke.py     # health, index, basic routes
├── test_auth.py      # login, sessions, CSRF variants
└── test_*.py         # feature workflows via test_client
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

- Patch `get_db` at route/service import paths with a mock cursor implementing queries your tests hit.
- Or use a disposable MariaDB test database (heavier).

## Email / external I/O

Patch `send_email` at **every import site** used in the code under test. Capture messages in a list fixture; assert subject, recipient, body.

Do **not** mock: QBO payload builders (test pure functions), status display logic.

## CI

See [CI.md](CI.md). Copy [templates/.github/workflows/ci-tests.yml](../templates/.github/workflows/ci-tests.yml) to `.github/workflows/ci-tests.yml`.

Minimum job:

```yaml
permissions:
  contents: read
  actions: write
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"  # match packaging/app.spec
          cache: pip
      - run: pip install -r requirements.txt
      - run: pytest -v tests/
```

Optional release workflow: [release-rpm.yml](../templates/.github/workflows/release-rpm.yml).

## What not to test in platform alignment

Migration SQL correctness against MariaDB (optional separate job). Platform tasks should not rewrite business workflow tests.
