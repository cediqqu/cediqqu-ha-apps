# KX-Bridge

Home Assistant App packaging for [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release): a Moonraker-compatible bridge between an Anycubic Kobra X (and compatible printers) and OrcaSlicer, with a complete built-in web interface.

The App runs a thin wrapper around the official upstream container image that adds **Home Assistant ingress** support, so the web interface opens inside Home Assistant and can be added to the sidebar. Port `7125` remains exposed for OrcaSlicer and direct access. The wrapper follows stable upstream releases automatically.

[Leer en español](README.es.md)

## Features

- **Sidebar panel / integrated browser:** click **Open Web UI** or enable **Show in sidebar** on the App page; no separate tab or port needed for the interface.
- Start, pause, resume and cancel prints; control temperatures, axes, fans and print speed.
- Live status, camera stream, progress and layers.
- AMS / ACE multicolor filament management, Spoolman integration and user OrcaSlicer profiles.
- G-code browser, uploads and print history.
- Multi-printer support (direct access on ports `7125–7130`).
- Still exposes the Moonraker API on port `7125` for OrcaSlicer.

## Requirements

- Home Assistant OS or Supervised (the Supervisor is required for Apps).
- The printer must be reachable from Home Assistant on the local network, with **LAN mode** enabled.

## Quick start

1. Install the App and start it.
2. Click **Open Web UI** on the App page, or turn on **Show in sidebar** to open KX-Bridge from the Home Assistant sidebar.
3. Open the **Printers** tab, click **+ Add printer** and enter the printer IP. Credentials are fetched automatically.
4. In OrcaSlicer choose connection type **Moonraker** and set the host to `http://<HOME_ASSISTANT_IP>:7125`.

See the **Documentation** tab for options, backups, multiple printers and troubleshooting.
