"""The rendered templates must conform, and each check must catch its regression."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_conformance  # noqa: E402
import render_sample_app  # noqa: E402


@pytest.fixture()
def sample(tmp_path):
    out = tmp_path / "demo"
    render_sample_app.render(out, "demo")
    return out


def run(path, capsys):
    code = check_conformance.main([str(path)])
    return code, capsys.readouterr().out


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_rendered_templates_conform(sample, capsys):
    code, out = run(sample, capsys)
    assert code == 0, out
    assert "0 failed" in out


@pytest.mark.parametrize(
    ("rel", "old", "new", "check"),
    [
        ("README.md", "Aligned to PlatformStandards v1.0", "", "CORE-ALIGNED"),
        (
            ".github/workflows/ci-tests.yml",
            "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
            "actions/checkout@v7",
            "GH-ACTIONS-PINNED",
        ),
        (".github/workflows/ci-tests.yml", "\n  audit:", "\n  auditx:", "GH-CI-JOBS"),
        (
            ".github/workflows/ci-tests.yml",
            "permissions:\n  contents: read\n\nconcurrency",
            "concurrency",
            "GH-WORKFLOW-PERMISSIONS",
        ),
        ("requirements.txt", "\\\n    --hash", "\n    #", "PY-HASH-LOCK"),
        (".pre-commit-config.yaml", "rev: v0.17.8", "rev: v0.17.7", "PY-RUFF-PIN"),
        ("scripts/migrate.py", "GET_LOCK", "NO_LOCK", "DB-MIGRATE-LOCK"),
        (
            "packaging/demo.service",
            "ProtectSystem=strict",
            "ProtectSystem=full",
            "PKG-SYSTEMD-HARDENING",
        ),
        ("packaging/demo.service", "ExecStartPre=+", "ExecStartPre=", "PKG-SYNC-ROOT"),
        (
            "packaging/demo.conf",
            '        add_header Cache-Control "public, no-transform";\n        include /etc/nginx/demo-security-headers.conf;\n    }\n\n    # Offload',
            '        add_header Cache-Control "public, no-transform";\n    }\n\n    # Offload',
            "PKG-NGINX-HEADERS",
        ),
        (
            "packaging/demo.conf",
            "ssl_protocols TLSv1.2 TLSv1.3",
            "ssl_protocols TLSv1.1 TLSv1.2",
            "PKG-NGINX-TLS",
        ),
        ("packaging/demo.spec", "%service_add_post", "%dummy_macro", "PKG-SPEC-MACROS"),
    ],
)
def test_check_catches_regression(sample, capsys, rel, old, new, check):
    edit(sample / rel, old, new)
    code, out = run(sample, capsys)
    assert code == 1
    assert f"FAIL {check}" in out, out


def test_missing_healthz(sample, capsys):
    (sample / "app" / "health.py").unlink()
    code, out = run(sample, capsys)
    assert code == 1
    assert "FAIL APP-HEALTHZ" in out


def test_deviation_with_reason_is_accepted(sample, capsys):
    (sample / "app" / "health.py").unlink()
    (sample / ".platform-deviations").write_text(
        "APP-HEALTHZ  health served by sidecar\n", encoding="utf-8"
    )
    code, out = run(sample, capsys)
    assert code == 0, out
    assert "DEVIATION APP-HEALTHZ" in out


def test_deviation_without_reason_is_rejected(sample, capsys):
    (sample / "app" / "health.py").unlink()
    (sample / ".platform-deviations").write_text("APP-HEALTHZ\n", encoding="utf-8")
    code, out = run(sample, capsys)
    assert code == 1
    assert "FAIL APP-HEALTHZ" in out


def test_core_only_profile_skips_packaging(sample, capsys):
    (sample / "packaging" / "demo.service").unlink()
    code = check_conformance.main([str(sample), "--profile", "none"])
    assert code == 0, capsys.readouterr().out
