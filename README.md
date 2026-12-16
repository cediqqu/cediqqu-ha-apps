# Cediqqu Home Assistant Apps

A public repository of [Home Assistant Apps](https://contributors.home-assistant.io/apps/) (formerly add-ons) for Home Assistant OS and Supervised installations.

Each App packages an upstream Docker image for Home Assistant. Apps can either use the upstream image directly or build a thin wrapper image from it when the upstream web UI needs help to run inside Home Assistant (for example for ingress / sidebar support). A scheduled GitHub Actions workflow checks the upstream stable releases every 6 hours, verifies the matching multi-architecture image tag exists, builds and pushes any wrapper image, and updates the App version and changelog. Home Assistant then offers the update to every user.

[Leer en español](README.es.md)

[![Open your Home Assistant instance and show the add app repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fcediqqu%2Fcediqqu-ha-apps)

## Apps

| App | Description | Web UI / sidebar | Direct / API ports |
| --- | --- | --- | --- |
| [KX-Bridge](kx-bridge/README.md) | Moonraker-compatible bridge for the Anycubic Kobra X with a built-in web UI, for use with OrcaSlicer. | Ingress panel + **Show in sidebar** | `7125/tcp`, optional `7126-7130/tcp` for additional printers |
| [openGym](opengym/README.md) | Self-hosted gym and body-weight tracker with routines, progress tracking, passkeys and mobile apps. | Ingress panel + **Show in sidebar** | `8080/tcp` for the openGym mobile app (and direct LAN access) |

## Installation

1. Make sure Home Assistant runs as **Home Assistant OS** or **Supervised** (the Supervisor is required for Apps).
2. Click the badge above, or go to **Settings → Apps → Install app**, open the top-right menu and choose **Repositories**.
3. Add `https://github.com/cediqqu/cediqqu-ha-apps`.
4. Find the App in the store, install it and start it.
5. Optionally enable **auto-update** on the App page so new upstream releases are installed automatically.

There is no need to add a repository secret or token: the repository and the referenced public images can be pulled anonymously.

## How updates work

- `.github/upstreams.json` describes, for each App, where to find the upstream releases and which container image(s) to verify (a single `registry`/`repository` or an `images` list for multi-container upstream projects such as openGym's web + api images).
- [`scripts/check_upstream.py`](scripts/check_upstream.py) checks the newest stable release, strips the configured tag prefix (for KX-Bridge, `v1.0.0-rc2` becomes image tag `1.0.0-rc2`; for openGym, `v1.4.7` becomes `1.4.7`), verifies every required upstream image tag exists with the required platforms, and updates the App `config.yaml` version plus its `CHANGELOG.md` with the upstream release notes.
- [`.github/workflows/check-upstreams.yml`](.github/workflows/check-upstreams.yml) runs the script every 6 hours and on manual dispatch. If an updated App folder contains a `Dockerfile`, it first builds and pushes the wrapper image (`<image>:<version>`, linux/amd64 + linux/arm64, build arg `BUILD_VERSION`) to GitHub Container Registry, runs `tests/smoke.sh` when the App provides one, and only then commits and pushes the version bump. That way users never see an update whose image does not exist or fails basic checks.
- [`.github/workflows/build-images.yml`](.github/workflows/build-images.yml) builds, tests and pushes wrapper images for the current `config.yaml` versions on manual dispatch (used for the first publish or after changing wrapper files and bumping the App version).

## Ingress / sidebar support in Apps

Home Assistant apps that serve a web UI under ingress must use relative URLs (or prefix absolute URLs with the ingress path), because the interface is served under `/api/hassio_ingress/<token>/`. KX-Bridge upstream uses root-absolute URLs, so its App folder contains:

- `Dockerfile` — wraps the upstream image and adds nginx;
- `rootfs/` — nginx ingress proxy (port 8099, only accepts the Supervisor address `172.30.32.2`), UI compatibility patch and entrypoint;
- `config.yaml` — `ingress: true`, `ingress_port: 8099`, `ingress_stream: true` (streamed G-code uploads), `panel_icon` and `panel_title` for the sidebar.

New apps should either use an upstream image with native ingress support or follow the same wrapper pattern.

## Adding another App to this repository

1. Create a folder with the App slug, for example `my-app/`, containing at least `config.yaml`, `README.md` and `DOCS.md`.
2. In `config.yaml`, set `image` to the registry image **without a tag** and `version` to the tag you want to pin. The Supervisor always pulls the image tag that matches `version`.
3. If the App needs a wrapper image (e.g. ingress support or extra packages), add a `Dockerfile` that takes `ARG BUILD_VERSION` and uses it as the upstream image tag, set `image` to `ghcr.io/cediqqu/<name>`, set `ingress: true`, and run the **Build wrapper images** workflow once to publish the current version.
4. Add an entry to `.github/upstreams.json`:

```json
{
  "apps": {
    "my-app": {
      "release_api": "https://example.org/api/releases?limit=20",
      "tag_prefix": "v",
      "registry": "ghcr.io",
      "repository": "owner/image",
      "upstream_image": "ghcr.io/owner/image",
      "app_image": "ghcr.io/owner/image",
      "include_prereleases": false,
      "required_platforms": ["linux/amd64", "linux/arm64"],
      "release_url_template": "https://example.org/releases/tag/{tag}"
    }
  }
}
```

5. Run `python3 scripts/check_upstream.py --app my-app --dry-run` to test the check locally, then open a pull request or dispatch the workflow manually.

## License

The packaging files in this repository are licensed under the [MIT License](LICENSE). The referenced container images are separate projects under their own licenses. In particular, [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release) is developed by viewit and licensed under GPL-3.0, and [openGym](https://github.com/DuarteSantos8/openGym) is licensed under AGPL-3.0 (its exercise media has its own upstream license and notice). This repository only packages the upstream images and uses their icons with attribution.
