"""Install or upgrade venv packages to match requirements.txt before service start.

requirements.txt is compiled by pip-tools with ``--generate-hashes`` (see requirements.in),
so installs always use ``--require-hashes`` (supply-chain integrity). Runs as root via
``ExecStartPre=+`` because the venv is root-owned.

When nothing changed this is a fast no-op, but pip still contacts the index, so a PyPI
outage delays start. Set SYNC_REQUIREMENTS_OFFLINE=1 to skip the sync (e.g. air-gapped
hosts where the RPM %post already installed the locked set).
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "requirements.txt"


def main():
    if os.environ.get("SYNC_REQUIREMENTS_OFFLINE", "").strip() in {"1", "true", "yes"}:
        print("SYNC_REQUIREMENTS_OFFLINE set; skipping dependency sync.")
        return

    if not REQUIREMENTS.is_file():
        print(f"requirements.txt not found: {REQUIREMENTS}", file=sys.stderr)
        sys.exit(1)

    cmd = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "--require-hashes",
        "-r",
        str(REQUIREMENTS),
    ]
    print(f"Syncing Python dependencies from {REQUIREMENTS}...")
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print("pip install failed.", file=sys.stderr)
        sys.exit(result.returncode)
    print("Python dependencies are up to date.")


if __name__ == "__main__":
    main()
