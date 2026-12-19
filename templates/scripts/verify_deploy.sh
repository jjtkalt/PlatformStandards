#!/usr/bin/env bash
# Post-deploy verification (core DELIVERY.md §5). Run on the target host after install.
# Usage: verify_deploy.sh <expected-version> [public-hostname]
# Exit 0 only if the service is active and /healthz reports ok with the expected version.
set -euo pipefail

APP_SLUG="APP_SLUG" # replace
EXPECTED_VERSION="${1:?usage: verify_deploy.sh <expected-version> [hostname]}"
HOSTNAME_PUBLIC="${2:-}"

fail() { echo "VERIFY FAILED: $*" >&2; exit 1; }

check_health() {
  local label="$1"; shift
  local body
  for _ in $(seq 1 30); do
    if body=$(curl -fsS --max-time 5 "$@" 2>/dev/null); then
      grep -q '"status": *"ok"' <<<"$body" || fail "$label: status not ok: $body"
      grep -q "\"version\": *\"${EXPECTED_VERSION}\"" <<<"$body" \
        || fail "$label: expected version ${EXPECTED_VERSION}, got: $body"
      echo "OK: $label $body"
      return 0
    fi
    sleep 2
  done
  fail "$label: /healthz did not return 200 within 60s"
}

systemctl is-active --quiet "${APP_SLUG}" || fail "${APP_SLUG}.service is not active"
check_health "origin" --unix-socket "/run/${APP_SLUG}/${APP_SLUG}.sock" http://localhost/healthz
if [ -n "$HOSTNAME_PUBLIC" ]; then
  check_health "public" "https://${HOSTNAME_PUBLIC}/healthz"
fi

recent_log=$(journalctl -u "${APP_SLUG}" --since "-10min" --no-pager)
if grep -q "CRITICAL ERROR" <<<"$recent_log"; then
  fail "migration errors in the journal (journalctl -u ${APP_SLUG})"
fi
echo "Deploy of ${APP_SLUG} ${EXPECTED_VERSION} verified."
