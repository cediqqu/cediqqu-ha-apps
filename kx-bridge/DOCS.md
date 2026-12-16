# KX-Bridge Documentation

This App packages the official [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release) container image for Home Assistant. KX-Bridge is a Moonraker-compatible bridge that talks directly to an Anycubic Kobra X, so OrcaSlicer and other Moonraker clients can control the printer without Klipper or a separate Raspberry Pi.

## Requirements

- Home Assistant OS or Home Assistant Supervised. Apps require the Supervisor and are not available on Home Assistant Container or Core installations.
- A free TCP port on the Home Assistant host. Port `7125` is used for the first printer.
- The printer must be reachable from Home Assistant at its LAN IP address. On the printer display, enable **Settings → LAN mode**.
- If Home Assistant runs on a separate VLAN, allow traffic from the Home Assistant host to the printer (HTTP/HTTPS, MQTT port `9883` and the camera stream ports).

## Installation

1. Add this repository to Home Assistant (**Settings → Apps → Install app → top-right menu → Repositories**) using `https://github.com/cediqqu/cediqqu-ha-apps`.
2. Install **KX-Bridge** and start it.
3. On the App page, click **Open Web UI**. It opens `http://<HOME_ASSISTANT_HOST>:7125`.
4. In the web interface open the **Printers** tab, click **+ Add printer** and enter the printer IP address. KX-Bridge fetches and decrypts the credentials from the printer automatically and stores them in `config.ini`.
5. Click **Connect** in the top-right corner. The status badge shows the printer state when the connection is active.

## Connecting OrcaSlicer

In OrcaSlicer, add or edit the printer with:

- **Connection type:** Moonraker
- **Host:** `http://<HOME_ASSISTANT_IP>:7125`

Use the full URL including `http://` and the port. Do not select Bambu or Klipper as the connection type.

## Configuration and data

The App stores its data in two persistent locations:

| Mount point in container | Location on Home Assistant | Contents |
| --- | --- | --- |
| `/app/config` | Public configuration folder of this App (visible to administrators through the file editors, e.g. File editor or Samba) | `config.ini` with printer credentials and settings, user-installed `plugins/` |
| `/app/data` | Private App data | `kx-bridge.db` (history and metadata), `gcodes/` (uploaded G-code files) |

The App has no configuration options in the Home Assistant UI; everything is configured in the KX-Bridge web interface. Any change in the UI is written directly to the persistent files above and survives App restarts and updates.

You can migrate an existing Docker installation by copying its `config/config.ini` and `config/plugins/` into the App's configuration folder before starting it.

## Backups

Backups are **cold**: the App is stopped briefly while the backup runs, so the configuration files are copied consistently.

Included in Home Assistant backups:

- `config.ini` (printer credentials, Spoolman settings, etc.)
- user-installed `plugins/`

Excluded from backups:

- `gcodes/*` — uploaded G-code files can be large and can be uploaded again from OrcaSlicer.
- `kx-bridge.db*` — SQLite database with file metadata, thumbnails and print history. It is excluded together with the G-code files so a restore never leaves entries pointing to missing files.

After restoring a backup in a new installation, the printers and settings are restored and the G-code browser starts empty; upload files again from OrcaSlicer when needed.

## Multiple printers

KX-Bridge supports several printers in one App instance. Printer 1 uses port `7125`, printer 2 uses `7126`, printer 3 uses `7127`, and so on up to `7130`.

Only port `7125` is enabled by default to avoid conflicts. To use more printers:

1. Go to **Settings → Apps → KX-Bridge → Configuration** and enable the extra ports you need (`7126/tcp` … `7130/tcp`) in the Network section.
2. Restart the App if Home Assistant asks you to.
3. Add the additional printers in the KX-Bridge web interface. Each one gets its own port and can be selected from the printer dropdown.

## Updating

Updates are delivered through Home Assistant:

- When a new stable KX-Bridge release is published upstream, this repository's workflow updates the App version. Home Assistant then offers the update. Enable **auto-update** on the App page to install it automatically.
- To update manually, open **Settings → Apps → KX-Bridge** and install the available update, or reload the repository in the App store.
- **Do not use the “Update” button inside the KX-Bridge web interface.** That updater replaces a few Python files inside the running container layer, which is discarded on restart, and upstream explicitly recommends updating Docker installations by pulling the full image. The Home Assistant update mechanism replaces the complete container image and keeps your configuration and data.

## Security

- KX-Bridge is designed for the local network. Do **not** expose port `7125` to the internet or forward it on your router.
- `config.ini` contains credentials for your printer. It is stored in the App's configuration folder, visible to Home Assistant administrators. Do not share it or publish backups containing it.
- The credentials do not grant access to Anycubic cloud services.
- Plugins installed in the `plugins/` folder run as unsandboxed Python and their web widgets run in the same browser page as the rest of the interface. Only install plugins from sources you trust.
- The App runs with the default Home Assistant protection mode and does not request privileged access, host networking or hardware devices.

## Troubleshooting

- **The App page has no Open Web UI button or the page does not load:** check that port `7125` is free on the Home Assistant host and not used by another App, then check the App log.
- **Printer not found / no LAN mode:** verify that LAN mode is enabled on the printer and that Home Assistant can reach the printer IP on the same local network.
- **Wrong MQTT credentials:** remove the printer and add it again in the Printers tab so the credentials are fetched again, or copy a working `config.ini` into the App configuration folder.
- **OrcaSlicer cannot connect:** use connection type Moonraker, the full host `http://<HOME_ASSISTANT_IP>:7125`, and make sure port `7125` is not blocked by a firewall.
- **Camera stream does not start:** wait a few seconds after connecting; check the App log for ffmpeg errors.
- **Port already in use:** another service on the Home Assistant host is using `7125`. Free it or change the host port in the App Network configuration and use that port in OrcaSlicer and the browser.

## Support and license

- Packaging issues (Home Assistant App configuration, update workflow, documentation): open an issue in [cediqqu/cediqqu-ha-apps](https://github.com/cediqqu/cediqqu-ha-apps/issues).
- KX-Bridge bugs and feature requests: use the [upstream repository](https://gitea.it-drui.de/viewit/KX-Bridge-Release).
- KX-Bridge is licensed under **GPL-3.0** by viewit. This packaging repository is licensed under MIT; the container image is distributed unchanged by its upstream project.
