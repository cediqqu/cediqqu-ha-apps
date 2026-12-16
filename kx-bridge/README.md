# KX-Bridge

Home Assistant App packaging for [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release): a Moonraker-compatible bridge between an Anycubic Kobra X (and compatible printers) and OrcaSlicer, with a complete built-in web interface.

The App runs the official upstream container image unchanged and follows its stable releases automatically.

[Leer en español](README.es.md)

## Features

- Start, pause, resume and cancel prints; control temperatures, axes, fans and print speed.
- Live status, camera stream, progress and layers.
- AMS / ACE multicolor filament management, Spoolman integration and user OrcaSlicer profiles.
- G-code browser, uploads and print history.
- Multi-printer support with one bridge instance.
- Web interface included, no extra dashboard integration needed.

## Requirements

- Home Assistant OS or Supervised (the Supervisor is required for Apps).
- The printer must be reachable from Home Assistant on the local network, with **LAN mode** enabled.

## Quick start

1. Install the App and start it.
2. Open the **KX-Bridge** web interface with the **Open Web UI** button on the App page (port `7125`).
3. Open the **Printers** tab, click **+ Add printer** and enter the printer IP. Credentials are fetched automatically.
4. In OrcaSlicer choose connection type **Moonraker** and set the host to `http://<HOME_ASSISTANT_IP>:7125`.

See the **Documentation** tab for full instructions, backups, multiple printers and troubleshooting.
