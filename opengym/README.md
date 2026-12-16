# openGym

Home Assistant App packaging for [openGym](https://github.com/DuarteSantos8/openGym): a self-hosted gym and body-weight tracker with routines, guided workouts, progress charts, passkeys, imports and optional phone apps.

The App runs both upstream openGym containers (the nginx web frontend and the Node API) inside one Home Assistant App. The web interface opens **inside Home Assistant** (Open Web UI / sidebar), and the direct port `8080` lets the **openGym mobile app** pair and sync with your server.

[Leer en español](README.es.md)

## Features

- **Sidebar panel / integrated browser:** click **Open Web UI** or enable **Show in sidebar** on the App page.
- **Mobile app support:** pair the iPhone/Android app using the one-time code from Settings → Account → **Pair the mobile app**; Android can use `http://<HOME_ASSISTANT_IP>:8080`, iPhone/iPad needs HTTPS on that port (e.g. via your Cloudflare Tunnel).
- Plan routines, log workouts, track body weight and progress photos, import from Strong/Hevy/FitNotes, 27 languages, optional AI coach with your own provider key.
- All data stays on your server in `/data` and is included in Home Assistant backups.

## Requirements

- Home Assistant OS or Supervised.
- Port `8080` free on the Home Assistant host for direct/mobile app access.
- Set the `origin` option to the exact URL you use to open Home Assistant (scheme, host and port, no path). Passkeys require Home Assistant over HTTPS; for plain HTTP LAN access, password sign-in is enabled by default.

## Quick start

1. Install the App.
2. Open the App **Configuration** tab and set `origin` to your Home Assistant URL (for example `http://192.168.1.50:8123` or `https://ha.example.com`). Save and start/restart the App.
3. Click **Open Web UI**, or enable **Show in sidebar**, and create your profile.
4. For the mobile app: open Settings → Account → **Pair the mobile app** in the browser, then enter your server address (`http://<HOME_ASSISTANT_IP>:8080` on Android, or your HTTPS address for iPhone/iPad) and the code in the app.

See the **Documentation** tab for all options, mobile app setup including Cloudflare Tunnel, backups, security and limitations.
