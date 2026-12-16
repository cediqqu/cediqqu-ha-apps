# Changelog

All notable changes to this Home Assistant App packaging are documented here. Upstream openGym release notes are included with each update.

## 1.4.7 - 2026-12-13

Initial Home Assistant App release, tracking upstream [openGym v1.4.7](https://github.com/DuarteSantos8/openGym/releases/tag/v1.4.7).

### Included

- Wraps the upstream openGym images `ghcr.io/duartesantos8/opengym-web:1.4.7` and `ghcr.io/duartesantos8/opengym-api:1.4.7` (amd64, arm64) in a single Home Assistant App container.
- Web interface available inside Home Assistant via **Open Web UI** and the **Show in sidebar** panel (ingress on port 8099), with CSP and X-Frame-Options relaxed only for same-origin framing.
- Direct access on port 8080 for the openGym mobile app, including pair/redeem and CORS handling.
- App options for the Home Assistant origin, password sign-in, first-user admin, guest mode, invite-only mode, default language and passkey display name.
- Persistent data in `/data` (profiles, workouts, uploads, session secret, push keys, audit log), backed up cold without exclusions.
- Automatic App version updates and wrapper image builds from stable upstream GitHub releases via GitHub Actions.
