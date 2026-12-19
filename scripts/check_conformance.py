#!/usr/bin/env python3
"""Check an application repository against PlatformStandards (docs/core/GOVERNANCE.md).

Usage:
    python3 scripts/check_conformance.py PATH [--profile python-wsgi-opensuse|none]
                                              [--slug SLUG]

Every finding has a stable check ID. To accept a known gap, list it in the app repo's
`.platform-deviations` file, one per line: `CHECK-ID  reason` (the reason is required).
Accepted deviations are reported but do not fail the run.

Exit status: 0 when there are no unaccepted failures, 1 otherwise. Standard library only.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

STANDARDS_REPO = "jjtkalt/PlatformStandards"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


@dataclass
class Finding:
    check: str
    message: str
    path: str = ""


class Checker:
    def __init__(self, root: Path, profile: str, slug: str | None):
        self.root = root
        self.profile = profile
        self.slug = slug
        self.findings: list[Finding] = []
        self.passed = 0

    # -- helpers ---------------------------------------------------------------------

    def fail(self, check: str, message: str, path: str = "") -> None:
        self.findings.append(Finding(check, message, path))

    def ok(self) -> None:
        self.passed += 1

    def read(self, rel: str) -> str | None:
        path = self.root / rel
        if not path.is_file():
            return None
        return path.read_text(encoding="utf-8", errors="replace")

    def require_file(self, check: str, rel: str) -> str | None:
        text = self.read(rel)
        if text is None:
            self.fail(check, f"missing {rel}", rel)
        else:
            self.ok()
        return text

    def require_pattern(
        self, check: str, rel: str, text: str | None, pattern: str, what: str
    ) -> None:
        if text is None:
            return
        if re.search(pattern, text, re.MULTILINE):
            self.ok()
        else:
            self.fail(check, f"{rel}: {what}", rel)

    # -- core ------------------------------------------------------------------------

    def check_core(self) -> None:
        for rel in (
            "README.md",
            "CHANGELOG.md",
            "SECURITY.md",
            "LICENSE",
            "docs/DEPLOYMENT.md",
            "docs/OPERATIONS.md",
        ):
            self.require_file("CORE-FILES", rel)

        readme = self.read("README.md")
        self.require_pattern(
            "CORE-ALIGNED",
            "README.md",
            readme,
            r"Aligned to PlatformStandards v\d+",
            "missing 'Aligned to PlatformStandards vX.Y'",
        )

        self.require_file("GH-DEPENDABOT", ".github/dependabot.yml")
        self.require_file("GH-CODEOWNERS", ".github/CODEOWNERS")
        self.require_file("GH-PR-TEMPLATE", ".github/pull_request_template.md")
        self.check_workflows()

    def check_workflows(self) -> None:
        wf_dir = self.root / ".github" / "workflows"
        workflows = sorted(wf_dir.glob("*.y*ml")) if wf_dir.is_dir() else []
        if not workflows:
            self.fail("GH-CI-JOBS", "no workflows in .github/workflows/")
            return

        for wf in workflows:
            rel = wf.relative_to(self.root).as_posix()
            text = wf.read_text(encoding="utf-8")
            if re.search(r"^permissions:", text, re.MULTILINE):
                self.ok()
            else:
                self.fail(
                    "GH-WORKFLOW-PERMISSIONS", f"{rel}: no top-level permissions", rel
                )
            for match in re.finditer(r"^\s*-?\s*uses:\s*([^\s#]+)", text, re.MULTILINE):
                self.check_action_pin(rel, match.group(1))

        ci = self.read(".github/workflows/ci-tests.yml")
        if ci is None:
            self.fail("GH-CI-JOBS", "missing .github/workflows/ci-tests.yml")
        else:
            jobs = set(re.findall(r"^  ([A-Za-z0-9_-]+):\s*$", ci, re.MULTILINE))
            for job in ("lint", "test", "migrate", "audit"):
                if job in jobs:
                    self.ok()
                else:
                    self.fail("GH-CI-JOBS", f"ci-tests.yml: no '{job}' job")

        if self.read(".github/workflows/codeql.yml") is None:
            self.fail("GH-CODEQL", "missing .github/workflows/codeql.yml")
        else:
            self.ok()

    def check_action_pin(self, rel: str, ref: str) -> None:
        if ref.startswith("./") or ref.startswith("docker://"):
            return
        if "@" not in ref:
            self.fail("GH-ACTIONS-PINNED", f"{rel}: '{ref}' has no ref", rel)
            return
        name, version = ref.rsplit("@", 1)
        if name.startswith(f"{STANDARDS_REPO}/.github/workflows/"):
            # Reusable platform workflows are pinned to a release tag by design.
            if re.fullmatch(r"v\d+(\.\d+){0,2}", version) or SHA_RE.match(version):
                self.ok()
            else:
                self.fail("GH-ACTIONS-PINNED", f"{rel}: '{ref}' not a release tag", rel)
            return
        if SHA_RE.match(version):
            self.ok()
        else:
            self.fail(
                "GH-ACTIONS-PINNED",
                f"{rel}: '{ref}' is not pinned to a commit SHA",
                rel,
            )

    # -- python-wsgi-opensuse profile ------------------------------------------------

    def detect_slug(self) -> str | None:
        if self.slug:
            return self.slug
        specs = sorted((self.root / "packaging").glob("*.spec"))
        for spec in specs:
            match = re.search(
                r"^Name:\s*(\S+)", spec.read_text(encoding="utf-8"), re.MULTILINE
            )
            if match:
                return match.group(1)
        return None

    def check_profile(self) -> None:
        for rel in (
            ".env.example",
            ".pre-commit-config.yaml",
            "pyproject.toml",
            "wsgi.py",
            "scripts/migrate.py",
            "app/static/css/base.css",
            "app/static/manual.html",
        ):
            self.require_file("PY-FILES", rel)
        for code in ("401", "403", "404", "413", "50x"):
            self.require_file("APP-ERROR-PAGES", f"app/static/errors/{code}.html")

        self.check_healthz()
        self.check_dependencies()
        self.check_ruff_pin()
        self.check_migrate()

        slug = self.detect_slug()
        if slug is None:
            self.fail("PKG-SPEC", "no packaging/*.spec with a Name: line")
            return
        self.check_systemd(slug)
        self.check_nginx(slug)
        self.check_spec(slug)

    def check_healthz(self) -> None:
        app_dir = self.root / "app"
        found = app_dir.is_dir() and any(
            "/healthz" in p.read_text(encoding="utf-8", errors="replace")
            for p in app_dir.rglob("*.py")
        )
        if found:
            self.ok()
        else:
            self.fail("APP-HEALTHZ", "no /healthz route found under app/")

    def check_dependencies(self) -> None:
        for source, lock in (
            ("requirements.in", "requirements.txt"),
            ("requirements-dev.in", "requirements-dev.txt"),
        ):
            self.require_file("PY-HASH-LOCK", source)
            text = self.require_file("PY-HASH-LOCK", lock)
            if text is None:
                continue
            unhashed = []
            for block in re.split(r"(?<!\\)\n", text):
                line = block.strip()
                if not line or line.startswith("#") or line.startswith("-"):
                    continue
                if "--hash=" not in line:
                    unhashed.append(line.split()[0])
            if unhashed:
                self.fail(
                    "PY-HASH-LOCK",
                    f"{lock}: entries without --hash: {', '.join(unhashed[:5])}",
                    lock,
                )
            else:
                self.ok()

    def check_ruff_pin(self) -> None:
        versions: dict[str, str] = {}
        precommit = self.read(".pre-commit-config.yaml") or ""
        match = re.search(
            r"ruff-pre-commit\s*\n\s*rev:\s*v?([0-9][0-9.]*)", precommit, re.MULTILINE
        )
        if match:
            versions[".pre-commit-config.yaml"] = match.group(1)
        for rel in ("requirements-dev.in", "requirements-dev.txt"):
            match = re.search(r"^ruff==([0-9.]+)", self.read(rel) or "", re.MULTILINE)
            if match:
                versions[rel] = match.group(1)
        ci = self.read(".github/workflows/ci-tests.yml") or ""
        match = re.search(r"RUFF_VERSION:\s*\"?([0-9.]+)|ruff==([0-9.]+)", ci)
        if match:
            versions["ci-tests.yml"] = match.group(1) or match.group(2)

        if len(versions) < 2:
            self.fail(
                "PY-RUFF-PIN", f"Ruff version pinned in too few places: {versions}"
            )
        elif len(set(versions.values())) == 1:
            self.ok()
        else:
            self.fail("PY-RUFF-PIN", f"Ruff versions disagree: {versions}")

    def check_migrate(self) -> None:
        text = self.read("scripts/migrate.py")
        rel = "scripts/migrate.py"
        self.require_pattern(
            "DB-MIGRATE-LOCK", rel, text, r"GET_LOCK", "no GET_LOCK advisory lock"
        )
        self.require_pattern(
            "DB-MIGRATE-CHECKSUM", rel, text, r"sha256", "no per-file checksum"
        )
        self.require_pattern(
            "DB-MIGRATE-SECRETS",
            rel,
            text,
            r"ensure_secret_key",
            "no ensure_secret_key()",
        )

    def check_systemd(self, slug: str) -> None:
        rel = f"packaging/{slug}.service"
        text = self.require_file("PKG-SYSTEMD", rel)
        if text is None:
            return
        for directive in (
            "NoNewPrivileges=yes",
            "ProtectSystem=strict",
            "ProtectHome=yes",
            "PrivateTmp=yes",
        ):
            self.require_pattern(
                "PKG-SYSTEMD-HARDENING",
                rel,
                text,
                rf"^{re.escape(directive)}",
                f"missing {directive}",
            )
        self.require_pattern(
            "PKG-SYSTEMD-STARTLIMIT",
            rel,
            text,
            r"^StartLimitBurst=",
            "no StartLimitBurst",
        )
        self.require_pattern(
            "PKG-SYNC-ROOT",
            rel,
            text,
            r"^ExecStartPre=\+.*sync_requirements\.py",
            "sync_requirements.py must run with ExecStartPre=+",
        )
        self.require_pattern(
            "PKG-SYSTEMD-PRESTART",
            rel,
            text,
            r"^ExecStartPre=.*migrate\.py",
            "no ExecStartPre migrate.py",
        )

    def check_nginx(self, slug: str) -> None:
        rel = f"packaging/{slug}.conf"
        text = self.require_file("PKG-NGINX", rel)
        if text is None:
            return
        body = "\n".join(line.split("#", 1)[0] for line in text.splitlines())

        self.require_pattern(
            "PKG-NGINX-HEADERS",
            rel,
            body,
            r"include\s+\S*security-headers\.conf",
            "security-headers include missing",
        )
        for name, block in iter_location_blocks(body):
            if "add_header" in block and "security-headers.conf" not in block:
                self.fail(
                    "PKG-NGINX-HEADERS",
                    f"{rel}: location {name} sets add_header without including the "
                    "security headers (nginx drops inherited headers there)",
                    rel,
                )
            else:
                self.ok()

        protocols = re.findall(r"ssl_protocols\s+([^;]+);", body)
        weak = {"SSLv3", "TLSv1", "TLSv1.1"}
        if not protocols:
            self.fail("PKG-NGINX-TLS", f"{rel}: no ssl_protocols", rel)
        elif any(weak & set(p.split()) for p in protocols):
            self.fail("PKG-NGINX-TLS", f"{rel}: weak ssl_protocols {protocols}", rel)
        else:
            self.ok()
        self.require_pattern(
            "PKG-NGINX-TLS", rel, body, r"http2\s+on|listen\s+.*http2", "HTTP/2 not on"
        )
        self.require_pattern(
            "PKG-NGINX-RATELIMIT", rel, body, r"limit_req\s+zone=", "no limit_req"
        )

    def check_spec(self, slug: str) -> None:
        rel = f"packaging/{slug}.spec"
        text = self.read(rel)
        if text is None:
            return
        self.require_pattern(
            "PKG-SPEC-HASHES",
            rel,
            text,
            r"pip install[^\n]*--require-hashes|--require-hashes[^\n]*\\\n[^\n]*requirements",
            "%post pip install without --require-hashes",
        )
        self.require_pattern(
            "PKG-SPEC-MACROS", rel, text, r"%service_add_post", "no %service_add_post"
        )
        self.require_pattern(
            "PKG-SPEC-MACROS",
            rel,
            text,
            r"%service_del_postun",
            "no %service_del_postun",
        )

    # -- run -------------------------------------------------------------------------

    def run(self) -> None:
        self.check_core()
        if self.profile == "python-wsgi-opensuse":
            self.check_profile()


def iter_location_blocks(text: str):
    """Yield (selector, body) for each `location ... { ... }` block (brace-matched)."""
    for match in re.finditer(r"location\s+([^{]+)\{", text):
        depth, start = 1, match.end()
        pos = start
        while pos < len(text) and depth:
            if text[pos] == "{":
                depth += 1
            elif text[pos] == "}":
                depth -= 1
            pos += 1
        yield match.group(1).strip(), text[start : pos - 1]


def load_deviations(root: Path) -> dict[str, str]:
    path = root / ".platform-deviations"
    deviations: dict[str, str] = {}
    if not path.is_file():
        return deviations
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        check, _, reason = line.partition(" ")
        deviations[check] = reason.strip()
    return deviations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path, nargs="?", default=Path("."))
    parser.add_argument(
        "--profile",
        default="python-wsgi-opensuse",
        choices=["python-wsgi-opensuse", "none"],
    )
    parser.add_argument(
        "--slug", help="app slug (default: Name: from packaging/*.spec)"
    )
    args = parser.parse_args(argv)

    root = args.path.resolve()
    checker = Checker(root, args.profile, args.slug)
    checker.run()
    deviations = load_deviations(root)
    annotate = os.environ.get("GITHUB_ACTIONS") == "true"

    failures = 0
    for finding in checker.findings:
        reason = deviations.get(finding.check)
        if reason:
            print(f"DEVIATION {finding.check}: {finding.message} (accepted: {reason})")
            continue
        if finding.check in deviations:
            print(
                f"NOTE {finding.check}: deviation listed without a reason; not accepted"
            )
        failures += 1
        print(f"FAIL {finding.check}: {finding.message}")
        if annotate:
            params = [f"title={finding.check}"]
            if finding.path:
                params.insert(0, f"file={finding.path}")
            print(f"::error {','.join(params)}::{finding.message}")

    print(
        f"\n{checker.passed} checks passed, {failures} failed, "
        f"{len(checker.findings) - failures} accepted deviations "
        f"(profile: {args.profile})."
    )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
