#!/usr/bin/env bash
# Smoke test for the openGym wrapper image. Run on a Docker host (CI runner):
#   IMAGE=ghcr.io/cediqqu/opengym-ha:1.4.7 opengym/tests/smoke.sh
set -euo pipefail

IMAGE="${IMAGE:?IMAGE environment variable is required}"
NAME="opengym-smoke-$$"
TMPDATA="$(mktemp -d)"

cleanup() {
  docker rm -f "${NAME}" >/dev/null 2>&1 || true
  rm -rf "${TMPDATA}"
}
trap cleanup EXIT

cat > "${TMPDATA}/options.json" <<'JSON'
{
  "origin": "http://localhost:18080",
  "password_login": true,
  "first_user_admin": true,
  "allow_guest": true,
  "invite_only": false,
  "default_lang": "",
  "rp_name": "openGym"
}
JSON

docker run -d --name "${NAME}" \
  -p 18099:8099 -p 18080:8080 \
  -v "${TMPDATA}:/data" \
  "${IMAGE}" >/dev/null

fail() {
  echo "SMOKE FAIL: $*" >&2
  echo "--- container logs ---" >&2
  docker logs "${NAME}" >&2 || true
  exit 1
}

# Wait for nginx + API on both ingress port (8099) and direct port (8080).
for port in 18099 18080; do
  ready=0
  for _ in $(seq 1 40); do
    if curl -fsS --max-time 2 "http://127.0.0.1:${port}/api/health" >/dev/null 2>&1; then
      ready=1
      break
    fi
    sleep 1
  done
  [ "${ready}" = "1" ] || fail "health endpoint did not become ready on host port ${port}"
done
echo "OK health endpoints on 18099 (ingress) and 18080 (direct)"

# Web UI on the ingress port must be served and embeddable in a same-origin frame.
curl -fsS --max-time 10 "http://127.0.0.1:18099/" -o "${TMPDATA}/index.html" || fail "GET / failed on ingress port"
grep -q "openGym" "${TMPDATA}/index.html" || fail "index.html does not look like openGym"
curl -fsS --max-time 10 -D "${TMPDATA}/headers.txt" -o /dev/null "http://127.0.0.1:18099/" || fail "GET / headers failed"
if grep -qi '^x-frame-options:[[:space:]]*DENY' "${TMPDATA}/headers.txt"; then
  fail "X-Frame-Options is still DENY"
fi
grep -qi '^x-frame-options:[[:space:]]*SAMEORIGIN' "${TMPDATA}/headers.txt" || fail "missing X-Frame-Options SAMEORIGIN"
grep -qi "content-security-policy:.*frame-ancestors 'self'" "${TMPDATA}/headers.txt" || fail "CSP does not allow same-origin frames"
echo "OK ingress UI headers allow same-origin framing"

# Main JS asset referenced by index.html must load through the ingress port.
asset=$(grep -oE 'src="\./assets/[^"]+\.js"' "${TMPDATA}/index.html" | head -n1 | sed -E 's/^src="\.\///; s/"$//' || true)
if [ -n "${asset}" ]; then
  code=$(curl -sS --max-time 10 -o /dev/null -w '%{http_code}' "http://127.0.0.1:18099/${asset}")
  [ "${code}" = "200" ] || fail "asset ${asset} returned HTTP ${code}"
  echo "OK static asset ${asset}"
else
  fail "could not find main JS asset in index.html"
fi

# Direct port serves the app too.
curl -fsS --max-time 10 "http://127.0.0.1:18080/" >/dev/null || fail "GET / failed on direct port"
curl -fsS --max-time 10 "http://127.0.0.1:18080/api/config" | grep -q 'password' || fail "direct /api/config failed"
echo "OK direct port 8080 serves the app and API"

# Mobile app CORS preflight for pair/redeem must be answered by the API untouched.
curl -sS --max-time 10 -D "${TMPDATA}/cors.txt" -o /dev/null -X OPTIONS \
  "http://127.0.0.1:18080/api/pair/redeem" \
  -H 'Origin: https://localhost' \
  -H 'Access-Control-Request-Method: POST' \
  -H 'Access-Control-Request-Headers: content-type,authorization' || fail "CORS preflight request failed"
head -n1 "${TMPDATA}/cors.txt" | grep -q ' 204' || fail "CORS preflight did not return 204: $(head -n1 "${TMPDATA}/cors.txt")"
origin_count=$(grep -ci '^access-control-allow-origin:' "${TMPDATA}/cors.txt" || true)
[ "${origin_count}" = "1" ] || fail "expected exactly one Access-Control-Allow-Origin header, found ${origin_count}"
grep -qi '^access-control-allow-origin:[[:space:]]*https://localhost' "${TMPDATA}/cors.txt" || fail "CORS origin header mismatch"
grep -qi '^access-control-allow-headers:.*authorization' "${TMPDATA}/cors.txt" || fail "CORS allow-headers does not include Authorization"
echo "OK mobile app CORS preflight"

echo "openGym smoke test passed"
