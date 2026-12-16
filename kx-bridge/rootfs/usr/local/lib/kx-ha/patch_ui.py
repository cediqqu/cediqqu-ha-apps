#!/usr/bin/env python3
"""Patch the upstream KX-Bridge container for Home Assistant ingress.

The upstream web UI uses root-absolute URLs (/kx/..., /api/...), which break
when Home Assistant serves it under /api/hassio_ingress/<token>/. This script
is executed while building the wrapper image. Every replacement is strict: if
upstream changes the affected code, the image build fails loudly instead of
silently shipping a broken sidebar UI.

The patch is backwards compatible with direct access on port 7125: the ingress
shim does nothing when the page is not served under /api/hassio_ingress/.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR = Path(os.environ.get("KX_APP_DIR", "/app"))
LIB_DIR = Path(__file__).resolve().parent
SHIM_FILE = LIB_DIR / "ingress-shim.js"
MARKER = "/* KX-HA-INGRESS-SHIM */"

PUBLIC_BASE_HELPER = (
    '_ha_base = os.environ.get("KX_PUBLIC_BASE_URL", "").strip().rstrip("/") '
    'or f"http://{request.host}"'
)


def fail(message: str) -> None:
    print(f"KX-HA patch error: {message}", file=sys.stderr)
    raise SystemExit(1)


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        fail(
            f"{label}: expected exactly 1 match in {path}, found {count}. "
            "Upstream code changed; update patch_ui.py."
        )
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    app_js = APP_DIR / "web/themes/default/app.js"
    index_html = APP_DIR / "web/themes/default/index.html"
    mqtt_console = APP_DIR / "plugins/mqtt_debug/console.html"
    endpoints_py = APP_DIR / "bridge_endpoints.py"
    moonraker_py = APP_DIR / "bridge_moonraker.py"

    for path in (app_js, index_html, mqtt_console, endpoints_py, moonraker_py, SHIM_FILE):
        if not path.is_file():
            fail(f"required file missing: {path}")

    if MARKER in app_js.read_text(encoding="utf-8"):
        print("KX-HA ingress patch already applied")
        return

    # 1. Prepend the ingress shim to the web UI JavaScript.
    shim = SHIM_FILE.read_text(encoding="utf-8")
    app_js.write_text(f"{MARKER}\n{shim}\n{app_js.read_text(encoding='utf-8')}", encoding="utf-8")

    # 2. Route API URLs through the ingress-aware helper.
    replace_once(
        app_js,
        "function _apiUrl(path){\n"
        "  if(_activePrinter&&_activePrinter.bridge_url){\n"
        "    return _activePrinter.bridge_url.replace(/\\/+$/,'')+path;\n"
        "  }\n"
        "  return path;\n"
        "}",
        "function _apiUrl(path){\n"
        "  if(_activePrinter&&_activePrinter.bridge_url){\n"
        "    return _activePrinter.bridge_url.replace(/\\/+$/,'')+path;\n"
        "  }\n"
        "  return (window.__kxIngressUrl?window.__kxIngressUrl(path):path);\n"
        "}",
        "app.js _apiUrl",
    )

    # 3. Read /printerN from the path also when an ingress prefix is present.
    replace_once(
        app_js,
        "  var path=window.location.pathname.replace(/\\/+$/,'');\n"
        "  var m=path.match(/^\\/printer(\\d+)$/);",
        "  var path=window.location.pathname.replace(/\\/+$/,'');\n"
        "  var _mIngress=path.match(/^\\/api\\/hassio_ingress\\/[^\\/]+/);\n"
        "  if(_mIngress)path=path.slice(_mIngress[0].length);\n"
        "  var m=path.match(/^\\/printer(\\d+)$/);",
        "app.js printer index parser",
    )

    # 4. Camera images bypass fetch() and need the ingress-aware URL too.
    replace_once(
        app_js,
        "img.src='/api/camera/snapshot?t='+Date.now();",
        "img.src=_apiUrl('/api/camera/snapshot?t='+Date.now());",
        "app.js camera snapshot URL",
    )
    replace_once(
        app_js,
        "img.src='/api/camera/stream?t='+Date.now();",
        "img.src=_apiUrl('/api/camera/stream?t='+Date.now());",
        "app.js camera stream URL",
    )

    # 5. Keep navigation links inside the ingress path.
    replace_once(
        app_js,
        "setTimeout(function(){location.href='/printer1';},2000);",
        "setTimeout(function(){location.href=(window.__kxIngressBase||'')+'/printer1';},2000);",
        "app.js printer1 redirect",
    )
    replace_once(
        app_js,
        "return '<a href=\"'+((p.bridge_url||'').replace(/\\/+$/,''))+'/printer'+num+'\"",
        "return '<a href=\"'+(((p.bridge_url||'').replace(/\\/+$/,''))||(window.__kxIngressBase||''))+'/printer'+num+'\"",
        "app.js printer dropdown link",
    )
    replace_once(
        app_js,
        "\n      var url=(p.bridge_url||'').replace(/\\/+$/,'');\n",
        "\n      var url=(p.bridge_url||'').replace(/\\/+$/,'')||(window.__kxIngressBase||'');\n",
        "app.js printer tab status URL",
    )
    replace_once(
        app_js,
        "\n        var url=(p.bridge_url||'').replace(/\\/+$/,'');\n",
        "\n        var url=(p.bridge_url||'').replace(/\\/+$/,'')||(window.__kxIngressBase||'');\n",
        "app.js printer tab switch link",
    )

    # 6. Static HTML resources that are not inlined by handle_index, plus the
    #    log download link.
    replace_once(
        index_html,
        'href="/kx/ui/lib/pickr-nano.min.css"',
        'href="kx/ui/lib/pickr-nano.min.css"',
        "index.html pickr CSS",
    )
    replace_once(
        index_html,
        'src="/kx/ui/lib/pickr.min.js"',
        'src="kx/ui/lib/pickr.min.js"',
        "index.html pickr JS",
    )
    replace_once(
        index_html,
        'id="btn-log-dl" href="/api/log/download"',
        'id="btn-log-dl" href="api/log/download"',
        "index.html log download link",
    )

    # 7. The MQTT debug console is a standalone plugin page with its own API
    #    base calculation.
    replace_once(
        mqtt_console,
        "var API = window.location.origin;",
        "var API = (window.location.pathname.match(/^\\/api\\/hassio_ingress\\/[^\\/]+/)||[''])[0];",
        "mqtt_debug console API base",
    )

    # 8. Let the printer download uploaded G-code from a configurable URL. The
    #    App option public_base_url sets KX_PUBLIC_BASE_URL; without it the
    #    upstream Host-header behaviour is kept unchanged.
    replace_once(
        endpoints_py,
        '        serve_url = f"http://{request.host}/serve/{remote_filename}"',
        "        _ha_base = os.environ.get(\"KX_PUBLIC_BASE_URL\", \"\").strip().rstrip(\"/\") or f\"http://{request.host}\"\n"
        '        serve_url = f"{_ha_base}/serve/{remote_filename}"',
        "bridge_endpoints.py serve_url",
    )
    replace_once(
        endpoints_py,
        '    @staticmethod\n'
        '    def _octoprint_upload_response(request, remote_filename: str, extra: dict | None = None):\n'
        '        """OctoPrint-compatible upload response (OrcaSlicer evaluates refs)."""\n'
        '        body = {',
        '    @staticmethod\n'
        '    def _octoprint_upload_response(request, remote_filename: str, extra: dict | None = None):\n'
        '        """OctoPrint-compatible upload response (OrcaSlicer evaluates refs)."""\n'
        "        _ha_base = os.environ.get(\"KX_PUBLIC_BASE_URL\", \"\").strip().rstrip(\"/\") or f\"http://{request.host}\"\n"
        '        body = {',
        "bridge_endpoints.py octoprint response base",
    )
    replace_once(
        endpoints_py,
        '                        "download": f"http://{request.host}/api/files/local/{remote_filename}",\n'
        '                        "resource":  f"http://{request.host}/api/files/local/{remote_filename}",',
        '                        "download": f"{_ha_base}/api/files/local/{remote_filename}",\n'
        '                        "resource":  f"{_ha_base}/api/files/local/{remote_filename}",',
        "bridge_endpoints.py octoprint refs",
    )

    # 9. Use the configured public base URL for Moonraker webcam URLs too.
    replace_once(
        moonraker_py,
        "import sys\nimport time\nimport logging",
        "import os\nimport sys\nimport time\nimport logging",
        "bridge_moonraker.py os import",
    )
    replace_once(
        moonraker_py,
        '        host_hdr = request.headers.get("Host", "") if request else ""\n'
        '        host_name = (host_hdr or "").split(":")[0]\n'
        '        port_part = f":{host_hdr.split(\':\')[1]}" if ":" in (host_hdr or "") else f":{self._args.port}"\n'
        '        local_ip  = getattr(self, "_local_ip", None) or host_name\n'
        '        if host_name in ("localhost", "127.0.0.1", ""):\n'
        '            host_name = local_ip\n'
        '        base         = f"http://{host_name}{port_part}"',
        '        _ha_base = os.environ.get("KX_PUBLIC_BASE_URL", "").strip().rstrip("/")\n'
        '        if _ha_base:\n'
        '            base = _ha_base\n'
        '        else:\n'
        '            host_hdr = request.headers.get("Host", "") if request else ""\n'
        '            host_name = (host_hdr or "").split(":")[0]\n'
        '            port_part = f":{host_hdr.split(\':\')[1]}" if ":" in (host_hdr or "") else f":{self._args.port}"\n'
        '            local_ip  = getattr(self, "_local_ip", None) or host_name\n'
        '            if host_name in ("localhost", "127.0.0.1", ""):\n'
        '                host_name = local_ip\n'
        '            base         = f"http://{host_name}{port_part}"',
        "bridge_moonraker.py webcams base",
    )

    print("KX-HA ingress patch applied successfully")


if __name__ == "__main__":
    main()
