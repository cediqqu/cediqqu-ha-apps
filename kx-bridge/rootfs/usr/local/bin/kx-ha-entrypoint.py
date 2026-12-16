#!/usr/bin/env python3
"""Entrypoint of the KX-Bridge Home Assistant App wrapper image.

Starts nginx on port 8099 for Home Assistant ingress and then hands over to
the upstream KX-Bridge process on port 7125 (still exposed for OrcaSlicer and
for direct browser access).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.parse

# The App maps its private data volume to /app/data, so Supervisor writes
# options.json there. Keep /data/options.json as fallback for normal layouts.
OPTIONS_FILES = ("/app/data/options.json", "/data/options.json")
APP_DIR = "/app"


def load_public_base_url() -> str:
    options = None
    for path in OPTIONS_FILES:
        try:
            with open(path, encoding="utf-8") as handle:
                options = json.load(handle)
            break
        except (OSError, json.JSONDecodeError):
            continue
    if not isinstance(options, dict):
        return ""
    raw = str(options.get("public_base_url") or "").strip()
    if not raw:
        return ""
    parsed = urllib.parse.urlsplit(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        print(
            f"KX-HA: ignoring invalid public_base_url {raw!r} "
            "(expected e.g. http://192.168.1.50:7125)",
            file=sys.stderr,
        )
        return ""
    # Keep scheme://netloc only; a path is not meaningful for the bridge URL.
    return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")


def main() -> None:
    public_base_url = load_public_base_url()
    if public_base_url:
        os.environ["KX_PUBLIC_BASE_URL"] = public_base_url
        parsed = urllib.parse.urlsplit(public_base_url)
        if parsed.hostname and not os.environ.get("BRIDGE_HOST_IP"):
            os.environ["BRIDGE_HOST_IP"] = parsed.hostname
        print(f"KX-HA: printer-reachable base URL: {public_base_url}")

    try:
        nginx = subprocess.Popen(["nginx", "-g", "daemon off;"])
    except OSError as exc:
        print(f"KX-HA: failed to start nginx for ingress: {exc}", file=sys.stderr)
        nginx = None

    if nginx is not None:
        time.sleep(0.2)
        return_code = nginx.poll()
        if return_code is not None:
            print(
                f"KX-HA: nginx exited early with status {return_code}; "
                "the ingress sidebar will not work",
                file=sys.stderr,
            )

    os.chdir(APP_DIR)
    os.execvp("python", ["python", "kobrax_moonraker_bridge.py"])


if __name__ == "__main__":
    main()
