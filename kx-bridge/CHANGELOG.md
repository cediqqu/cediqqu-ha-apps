# Changelog

All notable changes to this Home Assistant App packaging are documented here. Upstream KX-Bridge release notes are included with each update.

## 1.0.0-rc2 - 2026-12-12

Initial Home Assistant App release, tracking upstream [KX-Bridge v1.0.0-rc2](https://gitea.it-drui.de/viewit/KX-Bridge-Release/releases/tag/v1.0.0-rc2).

### Included

- Wraps the upstream multi-architecture image `gitea.it-drui.de/viewit/kx-bridge:1.0.0-rc2` (amd64, arm64) in a wrapper image with an nginx ingress proxy.
- Web interface available inside Home Assistant via **Open Web UI** and the **Show in sidebar** panel, while port 7125 stays available for OrcaSlicer and direct access.
- Optional `public_base_url` option for the printer-reachable G-code download URL when printing from the Home Assistant panel.
- Web interface and Moonraker API on port 7125, with optional ports 7126-7130 for additional printers.
- Persistent configuration in the App configuration folder (`/app/config`) and private data in `/app/data`.
- Cold backups include `config.ini` and `plugins/`, and exclude uploaded G-code files (`gcodes/*`) and the SQLite database (`kx-bridge.db*`).
- Automatic App version updates and wrapper image builds from stable upstream releases via GitHub Actions.
