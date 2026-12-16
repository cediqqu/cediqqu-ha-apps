# Cediqqu Home Assistant Apps

A public repository of [Home Assistant Apps](https://contributors.home-assistant.io/apps/) (formerly add-ons) for Home Assistant OS and Supervised installations.

Each App wraps an upstream Docker image without rebuilding it. A scheduled GitHub Actions workflow checks the upstream stable releases every 6 hours, verifies the matching multi-architecture image tag exists, and updates the App version and changelog. Home Assistant then offers the update to every user.

[Leer en español](README.es.md)

[![Open your Home Assistant instance and show the add app repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fcediqqu%2Fcediqqu-ha-apps)

## Apps

| App | Description | Web UI / API | Optional ports |
| --- | --- | --- | --- |
| [KX-Bridge](kx-bridge/README.md) | Moonraker-compatible bridge for the Anycubic Kobra X with a built-in web UI, for use with OrcaSlicer. | `7125/tcp` | `7126-7130/tcp` for additional printers |

## Installation

1. Make sure Home Assistant runs as **Home Assistant OS** or **Supervised** (the Supervisor is required for Apps).
2. Click the badge above, or go to **Settings → Apps → Install app**, open the top-right menu and choose **Repositories**.
3. Add `https://github.com/cediqqu/cediqqu-ha-apps`.
4. Find the App in the store, install it and start it.
5. Optionally enable **auto-update** on the App page so new upstream releases are installed automatically.

There is no need to add a repository secret or token: the repository and the referenced public images can be pulled anonymously.

## How updates work

- `.github/upstreams.json` describes, for each App, where to find the upstream releases and the container image to verify.
- [`scripts/check_upstream.py`](scripts/check_upstream.py) checks the newest stable release, strips the configured tag prefix (for KX-Bridge, `v1.0.0-rc2` becomes image tag `1.0.0-rc2`), verifies the tag exists in the registry with the required platforms, and updates the App `config.yaml` version plus its `CHANGELOG.md` with the upstream release notes.
- [`.github/workflows/check-upstreams.yml`](.github/workflows/check-upstreams.yml) runs the script every 6 hours and on manual dispatch, then commits and pushes any changes.

## Adding another App to this repository

1. Create a folder with the App slug, for example `my-app/`, containing at least `config.yaml`, `README.md` and `DOCS.md`.
2. In `config.yaml`, set `image` to the registry image **without a tag** and `version` to the tag you want to pin. The Supervisor always pulls the image tag that matches `version`.
3. Add an entry to `.github/upstreams.json`:

```json
{
  "apps": {
    "my-app": {
      "release_api": "https://example.org/api/releases?limit=20",
      "tag_prefix": "v",
      "registry": "ghcr.io",
      "repository": "owner/image",
      "image": "ghcr.io/owner/image",
      "include_prereleases": false,
      "required_platforms": ["linux/amd64", "linux/arm64"],
      "release_url_template": "https://example.org/releases/tag/{tag}"
    }
  }
}
```

4. Run `python3 scripts/check_upstream.py --app my-app --dry-run` to test the check locally, then open a pull request or dispatch the workflow manually.

## License

The packaging files in this repository are licensed under the [MIT License](LICENSE). The referenced container images are separate projects under their own licenses. In particular, [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release) is developed by viewit and licensed under GPL-3.0; this repository only packages the upstream image and uses its logo with attribution.
