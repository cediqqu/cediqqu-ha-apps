#!/usr/bin/env python3
"""Keep Home Assistant Apps in this repository in sync with upstream releases.

For every App listed in .github/upstreams.json this script:

1. Reads the newest matching release from the upstream release API.
2. Derives the container image tag/version (for example ``v1.0.0`` -> ``1.0.0``).
3. Verifies the tag exists in the container registry and contains every
   required platform (for example linux/amd64 and linux/arm64).
4. Updates ``<app>/config.yaml`` (the ``version`` field) and prepends the
   upstream release notes to ``<app>/CHANGELOG.md``.

The script only uses the Python standard library. By default it modifies files
but does not create git commits; pass ``--commit`` to commit each App update
(the CI workflow pushes the commits afterwards) or ``--dry-run`` to only report
what would change.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
UPSTREAMS_FILE = ROOT / ".github" / "upstreams.json"
USER_AGENT = "cediqqu-ha-apps-updater/1.0 (+https://github.com/cediqqu/cediqqu-ha-apps)"
DOCKER_TAG_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,127}$")
MANIFEST_ACCEPT = ", ".join(
    [
        "application/vnd.oci.image.index.v1+json",
        "application/vnd.docker.distribution.manifest.list.v2+json",
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.v2+json",
    ]
)


class UpdateError(RuntimeError):
    """Raised when an App cannot be checked or updated safely."""


def http_get(
    url: str, headers: dict[str, str] | None = None, timeout: int = 30
) -> tuple[int, dict[str, str], bytes]:
    """Perform a GET request and return (status, lowercase headers, body)."""
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, **(headers or {})}
    )
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                response_headers = {
                    key.lower(): value for key, value in response.headers.items()
                }
                return response.status, response_headers, response.read()
        except urllib.error.HTTPError as exc:
            response_headers = {
                key.lower(): value for key, value in (exc.headers or {}).items()
            }
            return exc.code, response_headers, exc.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    raise UpdateError(f"GET {url} failed: {last_error}")


def fetch_json(url: str, headers: dict[str, str] | None = None) -> Any:
    request_headers = {"Accept": "application/json"}
    if urllib.parse.urlsplit(url).hostname == "api.github.com":
        request_headers["Accept"] = "application/vnd.github+json"
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if token:
            request_headers["Authorization"] = f"Bearer {token}"
    if headers:
        request_headers.update(headers)
    status, _, body = http_get(url, headers=request_headers)
    if status != 200:
        snippet = body.decode("utf-8", "replace")[:300].strip()
        raise UpdateError(f"GET {url} returned HTTP {status}: {snippet}")
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UpdateError(f"GET {url} returned invalid JSON: {exc}") from exc


def parse_bearer_challenge(header: str) -> dict[str, str] | None:
    """Parse a WWW-Authenticate Bearer challenge into a parameter dict."""
    if not header.lower().startswith("bearer "):
        return None
    params: dict[str, str] = {}
    for key, quoted, unquoted in re.findall(
        r'(\w+)=(?:"([^"]*)"|([^,\s]+))', header[len("bearer ") :]
    ):
        params[key.lower()] = quoted or unquoted
    return params


def fetch_registry_token(
    challenge: dict[str, str], repository: str
) -> str:
    realm = challenge.get("realm")
    if not realm:
        raise UpdateError("Registry authentication challenge has no realm")
    query: dict[str, str] = {}
    if challenge.get("service"):
        query["service"] = challenge["service"]
    scope = challenge.get("scope")
    if not scope or scope == "*":
        scope = f"repository:{repository}:pull"
    query["scope"] = scope
    separator = "&" if "?" in realm else "?"
    url = f"{realm}{separator}{urllib.parse.urlencode(query)}"
    status, _, body = http_get(url, headers={"Accept": "application/json"})
    if status != 200:
        snippet = body.decode("utf-8", "replace")[:300].strip()
        raise UpdateError(f"Registry token request failed (HTTP {status}): {snippet}")
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UpdateError(f"Registry token response is not JSON: {exc}") from exc
    token = payload.get("token") or payload.get("access_token")
    if not token:
        raise UpdateError("Registry token response contained no token")
    return str(token)


def registry_get(
    cfg: dict[str, Any],
    path: str,
    accept: str | None = None,
    timeout: int = 30,
) -> tuple[int, dict[str, str], bytes]:
    """GET a registry API path, handling anonymous Bearer authentication."""
    registry = cfg["registry"]
    repository = cfg["repository"]
    url = f"https://{registry}{path}"
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    status, response_headers, body = http_get(url, headers=headers, timeout=timeout)
    if status != 401:
        return status, response_headers, body

    challenge = parse_bearer_challenge(
        response_headers.get("www-authenticate", "")
    )
    if not challenge:
        raise UpdateError(
            f"Registry {registry} requires authentication for {repository}"
        )
    token = fetch_registry_token(challenge, repository)
    headers["Authorization"] = f"Bearer {token}"
    return http_get(url, headers=headers, timeout=timeout)


def manifest_platforms(
    cfg: dict[str, Any], manifest: dict[str, Any]
) -> set[str]:
    """Return supported platforms from an image index or single manifest."""
    platforms: set[str] = set()
    if isinstance(manifest.get("manifests"), list):
        for entry in manifest["manifests"]:
            platform = entry.get("platform") or {}
            os_name = platform.get("os")
            arch = platform.get("architecture") or platform.get("arch")
            if not os_name or not arch or os_name == "unknown" or arch == "unknown":
                continue
            base = f"{os_name}/{arch}"
            platforms.add(base)
            if platform.get("variant"):
                platforms.add(f"{base}/{platform['variant']}")
        return platforms

    config_digest = (manifest.get("config") or {}).get("digest")
    if not config_digest:
        return platforms
    status, _, body = registry_get(
        cfg, f"/v2/{cfg['repository']}/blobs/{config_digest}"
    )
    if status != 200:
        raise UpdateError(
            f"Could not read image config blob {config_digest} (HTTP {status})"
        )
    try:
        image_config = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UpdateError(f"Image config blob is not JSON: {exc}") from exc
    os_name = image_config.get("os")
    arch = image_config.get("architecture")
    if os_name and arch:
        base = f"{os_name}/{arch}"
        platforms.add(base)
        if image_config.get("variant"):
            platforms.add(f"{base}/{image_config['variant']}")
    return platforms


def registry_targets(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the upstream image(s) whose tags must exist for a release."""
    images = cfg.get("images")
    if isinstance(images, list) and images:
        targets: list[dict[str, Any]] = []
        for image in images:
            if not isinstance(image, dict):
                raise UpdateError("invalid entry in 'images'")
            if not image.get("registry") or not image.get("repository"):
                raise UpdateError(
                    f"entry in 'images' needs registry and repository: {image!r}"
                )
            target = dict(image)
            target.setdefault(
                "required_platforms", cfg.get("required_platforms") or []
            )
            targets.append(target)
        return targets
    if cfg.get("registry") and cfg.get("repository"):
        return [dict(cfg)]
    raise UpdateError("no registry/repository or images configured")


def verify_single_registry_tag(target: dict[str, Any], tag: str) -> None:
    repository = target["repository"]
    status, _, body = registry_get(
        target,
        f"/v2/{repository}/manifests/{urllib.parse.quote(tag, safe='')}",
        accept=MANIFEST_ACCEPT,
    )
    label = (
        target.get("upstream_image")
        or target.get("image")
        or f"{target['registry']}/{repository}"
    )
    if status != 200:
        snippet = body.decode("utf-8", "replace")[:200].strip()
        raise UpdateError(
            f"Image tag {label}:{tag} is not available in the registry "
            f"(HTTP {status}): {snippet}"
        )
    try:
        manifest = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UpdateError(f"Manifest for {label}:{tag} is not JSON: {exc}") from exc

    platforms = manifest_platforms(target, manifest)
    required = set(target.get("required_platforms") or [])
    missing = sorted(required - platforms)
    if missing:
        raise UpdateError(
            f"Image tag {label}:{tag} is missing required platforms: "
            f"{', '.join(missing)} (found: {', '.join(sorted(platforms)) or 'none'})"
        )


def verify_registry_tag(cfg: dict[str, Any], tag: str) -> None:
    for target in registry_targets(cfg):
        verify_single_registry_tag(target, tag)


def select_release(cfg: dict[str, Any]) -> dict[str, Any]:
    releases = fetch_json(cfg["release_api"])
    if not isinstance(releases, list):
        raise UpdateError("Release API did not return a list")
    candidates = [
        release
        for release in releases
        if isinstance(release, dict) and not release.get("draft")
    ]
    if not cfg.get("include_prereleases", False):
        candidates = [
            release for release in candidates if not release.get("prerelease")
        ]
    tag_regex = cfg.get("release_tag_regex")
    if tag_regex:
        candidates = [
            release
            for release in candidates
            if re.search(tag_regex, str(release.get("tag_name", "")))
        ]
    if not candidates:
        raise UpdateError("No matching upstream releases found")
    candidates.sort(
        key=lambda release: str(
            release.get("published_at") or release.get("created_at") or ""
        ),
        reverse=True,
    )
    return candidates[0]


def version_from_tag(tag: str, cfg: dict[str, Any]) -> str:
    prefix = str(cfg.get("tag_prefix") or "")
    if prefix:
        if not tag.startswith(prefix):
            raise UpdateError(
                f"Release tag {tag!r} does not start with expected prefix {prefix!r}"
            )
        version = tag[len(prefix) :]
    else:
        version = tag
    if not DOCKER_TAG_RE.match(version):
        raise UpdateError(f"Release tag {tag!r} yields invalid image tag {version!r}")
    return version


def read_yaml_scalar(text: str, field: str) -> str | None:
    match = re.search(rf"(?m)^{re.escape(field)}:[ \t]*(.+?)[ \t]*$", text)
    if not match:
        return None
    value = match.group(1).strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        value = value[1:-1]
    return value


def update_config_version(text: str, version: str) -> str:
    updated, count = re.subn(
        r"(?m)^version:.*$", f'version: "{version}"', text, count=1
    )
    if count != 1:
        raise UpdateError("config.yaml has no unique 'version:' line")
    return updated


def build_changelog_entry(
    version: str, release: dict[str, Any], cfg: dict[str, Any]
) -> str:
    tag = str(release.get("tag_name") or version)
    date = str(release.get("published_at") or release.get("created_at") or "")[:10]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
        date = dt.date.today().isoformat()

    parts = [f"## {version} - {date}"]
    template = cfg.get("release_url_template")
    if template:
        url = str(template).format(tag=urllib.parse.quote(tag, safe=""))
        parts.append(f"Upstream release: [{tag}]({url})")
    else:
        parts.append(f"Upstream release: {tag}")

    body = str(release.get("body") or "").replace("\r\n", "\n").strip()
    if body:
        parts.append(body)
    return "\n\n".join(parts) + "\n"


def update_changelog(
    path: Path, version: str, release: dict[str, Any], cfg: dict[str, Any]
) -> str:
    entry = build_changelog_entry(version, release, cfg)
    if not path.exists():
        return f"# Changelog\n\n{entry}"

    text = path.read_text(encoding="utf-8")
    if re.search(rf"(?m)^##[ \t]+{re.escape(version)}(?:[ \t]|$)", text):
        return text

    match = re.search(r"(?m)^##[ \t]", text)
    if match:
        before = text[: match.start()].rstrip("\n")
        after = text[match.start() :]
        return f"{before}\n\n{entry}\n{after}"
    return f"{text.rstrip()}\n\n{entry}"


def git_run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args],
        check=True,
        text=True,
        capture_output=True,
    )


def commit_changes(app: str, version: str, files: list[Path]) -> None:
    relative = [str(path.relative_to(ROOT)) for path in files]
    git_run("add", "--", *relative)
    staged = subprocess.run(
        ["git", "-C", str(ROOT), "diff", "--cached", "--quiet"],
        check=False,
        text=True,
        capture_output=True,
    )
    if staged.returncode == 0:
        print(f"{app}: no staged changes to commit")
        return
    git_run("commit", "-m", f"chore({app}): update to {version}")
    print(f"{app}: committed chore({app}): update to {version}")


def process_app(
    app: str,
    cfg: dict[str, Any],
    commit: bool,
    dry_run: bool,
) -> tuple[str, str]:
    """Check and update one App. Returns (status, summary line)."""
    app_dir = ROOT / app
    config_path = app_dir / "config.yaml"
    changelog_path = app_dir / "CHANGELOG.md"
    if not config_path.is_file():
        raise UpdateError(f"Missing {config_path.relative_to(ROOT)}")

    config_text = config_path.read_text(encoding="utf-8")
    current_version = read_yaml_scalar(config_text, "version")
    if not current_version:
        raise UpdateError(f"{config_path.relative_to(ROOT)} has no 'version'")
    configured_image = read_yaml_scalar(config_text, "image")
    expected_image = (
        cfg.get("app_image") or cfg.get("upstream_image") or cfg.get("image")
    )
    if expected_image and configured_image != expected_image:
        raise UpdateError(
            f"{app}: config.yaml image {configured_image!r} does not match "
            f"upstreams.json image {expected_image!r}"
        )

    release = select_release(cfg)
    tag = str(release.get("tag_name") or "").strip()
    if not tag:
        raise UpdateError(f"{app}: upstream release has no tag_name")
    version = version_from_tag(tag, cfg)

    if version == current_version:
        print(f"{app}: up to date ({version})")
        return "up_to_date", f"- `{app}`: up to date (`{version}`)"

    verify_registry_tag(cfg, version)

    new_config = update_config_version(config_text, version)
    new_changelog = update_changelog(changelog_path, version, release, cfg)
    print(f"{app}: update available {current_version} -> {version} (tag {tag})")

    if dry_run:
        print(f"{app}: dry run, no files written")
        return "updated", (
            f"- `{app}`: would update `{current_version}` -> `{version}` (dry run)"
        )

    config_path.write_text(new_config, encoding="utf-8")
    changelog_path.write_text(new_changelog, encoding="utf-8")
    if commit:
        commit_changes(app, version, [config_path, changelog_path])
    return "updated", f"- `{app}`: updated `{current_version}` -> `{version}`"


def commit_pending_app(app: str) -> str:
    """Commit config.yaml/CHANGELOG.md changes already written for one App."""
    config_path = ROOT / app / "config.yaml"
    changelog_path = ROOT / app / "CHANGELOG.md"
    if not config_path.is_file():
        raise UpdateError(f"Missing {config_path.relative_to(ROOT)}")
    version = read_yaml_scalar(config_path.read_text(encoding="utf-8"), "version")
    if not version:
        raise UpdateError(f"{config_path.relative_to(ROOT)} has no 'version'")
    files = [config_path]
    if changelog_path.is_file():
        files.append(changelog_path)
    relative = [str(path.relative_to(ROOT)) for path in files]
    status = subprocess.run(
        ["git", "-C", str(ROOT), "diff", "--quiet", "--", *relative],
        check=False,
        text=True,
        capture_output=True,
    )
    if status.returncode == 0:
        print(f"{app}: no changes to commit")
        return f"- `{app}`: no changes to commit"
    commit_changes(app, version, files)
    return f"- `{app}`: committed update to `{version}`"


def write_step_summary(lines: list[str]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    try:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write("## Upstream app check\n\n")
            handle.write("\n".join(lines) + "\n")
    except OSError as exc:
        print(f"warning: could not write step summary: {exc}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--app",
        help="Only check this App slug (key in .github/upstreams.json)",
    )
    parser.add_argument(
        "--commit",
        action="store_true",
        help="Create a git commit for each updated App",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report what would change without writing files or committing",
    )
    parser.add_argument(
        "--commit-only",
        action="store_true",
        help="Commit config.yaml/CHANGELOG.md changes already written for each App",
    )
    args = parser.parse_args()

    if args.commit and args.dry_run:
        parser.error("--commit and --dry-run cannot be used together")
    if args.commit_only and (args.commit or args.dry_run):
        parser.error("--commit-only cannot be combined with --commit or --dry-run")

    try:
        config = json.loads(UPSTREAMS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read {UPSTREAMS_FILE}: {exc}", file=sys.stderr)
        return 1

    apps = config.get("apps")
    if not isinstance(apps, dict) or not apps:
        print("error: .github/upstreams.json has no 'apps'", file=sys.stderr)
        return 1

    selected = list(apps)
    if args.app:
        if args.app not in apps:
            print(
                f"error: unknown app {args.app!r}; known apps: {', '.join(selected)}",
                file=sys.stderr,
            )
            return 1
        selected = [args.app]

    failed = False
    summary: list[str] = []
    if args.commit_only:
        for app in selected:
            try:
                line = commit_pending_app(app)
            except UpdateError as exc:
                print(f"error: {app}: {exc}", file=sys.stderr)
                failed = True
                summary.append(f"- `{app}`: failed ({exc})")
            else:
                summary.append(line)
        write_step_summary(summary)
        return 1 if failed else 0

    for app in selected:
        cfg = apps[app]
        if not isinstance(cfg, dict):
            print(f"error: invalid configuration for app {app!r}", file=sys.stderr)
            failed = True
            summary.append(f"- `{app}`: failed (invalid configuration)")
            continue
        try:
            _, line = process_app(app, cfg, args.commit, args.dry_run)
        except UpdateError as exc:
            print(f"error: {app}: {exc}", file=sys.stderr)
            failed = True
            summary.append(f"- `{app}`: failed ({exc})")
        else:
            summary.append(line)

    write_step_summary(summary)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
