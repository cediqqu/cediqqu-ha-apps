# openGym Documentation

This App packages [openGym](https://github.com/DuarteSantos8/openGym) for Home Assistant. Upstream openGym consists of two containers: `opengym-web` (nginx serving the React app and proxying `/api`) and `opengym-api` (Node API storing data as JSON). This App runs both inside one container built from the official upstream images:

- **Port 8099 (Home Assistant ingress):** serves the web UI inside Home Assistant for the **Open Web UI** button and the **Show in sidebar** panel.
- **Port 8080 (direct access):** serves the same app for the **openGym mobile app** (and direct LAN access). Home Assistant publishes it on host port `8080`.

## Requirements

- Home Assistant OS or Home Assistant Supervised.
- Host TCP port `8080` free (change the host port in the App's Network section if needed; use the new port as your server address in the mobile app).
- The `origin` option set to the exact URL you use to open Home Assistant.

## Installation and configuration

1. Add this repository to Home Assistant (**Settings → Apps → Install app → top-right menu → Repositories**) using `https://github.com/cediqqu/cediqqu-ha-apps`.
2. Install **openGym**.
3. Open the **Configuration** tab and set **Home Assistant URL (origin)** to the exact address you use to open Home Assistant:
   - Examples: `http://192.168.1.50:8123`, `http://homeassistant.local:8123`, or `https://ha.example.com`.
   - Use scheme + host + optional port, **no path and no trailing slash**.
   - If you use a Cloudflare Tunnel, put your public HTTPS address here (for example `https://ha.example.com`).
4. Save the configuration and start/restart the App.
5. Click **Open Web UI** on the App page, or enable **Show in sidebar**, and create your profile.

### Why `origin` matters

openGym uses WebAuthn passkeys and an origin check for browser requests. The API compares the browser's origin with the configured `ORIGIN` and registers passkeys for that hostname (`RP_ID`). If `origin` does not match the address in your browser, sign-in and changes are refused with a message naming the expected value. After changing `origin`, restart the App.

- **Passkeys** require a secure context: Home Assistant opened via **HTTPS** (for example through Cloudflare Tunnel) or `localhost`.
- On a plain **HTTP LAN** address browsers do not offer passkeys. Password sign-in is enabled by default (`password_login: true`) so you can create a profile and sign in with a password.

## Options

| Option | Default | Description |
| --- | --- | --- |
| `origin` | `http://homeassistant.local:8123` | Exact URL used to open Home Assistant (scheme, host, optional port; no path). `RP_ID` is derived from its hostname. |
| `password_login` | `true` | Offer name + password sign-in and password-protected profiles alongside passkeys. Recommended for HTTP LAN access. |
| `first_user_admin` | `true` | The first profile created becomes admin (admin dashboard, invite codes, password resets). |
| `allow_guest` | `true` | Show "Continue without account". Guest data stays in that browser only. |
| `invite_only` | `false` | Require an invite code from the admin dashboard to create new profiles. Create your own profile first. |
| `default_lang` | empty | Default UI language for new visitors, e.g. `es`, `en`, `de`, `fr`, `pt-BR`. Empty follows the browser language. |
| `rp_name` | `openGym` | Name shown by the browser/OS in the passkey prompt. |

## Using the openGym mobile app

The openGym iPhone/iPad and Android apps can connect to this server using a **pairing code + Bearer token**. The mobile app does not use passkeys; it pairs from a browser session:

1. Open openGym in a browser where you are already signed in (the Home Assistant sidebar panel works).
2. Go to **Settings → Account → Pair the mobile app** and confirm it is you (passkey on HTTPS, or your password when `password_login` is enabled).
3. Note the one-time code (valid 5 minutes; a new one can be generated).
4. In the mobile app choose **Connect to my server**, enter the server address and the code:
   - **Android on the local network:** `http://<HOME_ASSISTANT_IP>:8080` (plain HTTP is supported by the Android app on a LAN; it is unencrypted, use only on your own network).
   - **iPhone / iPad or access from outside:** use an **HTTPS** address that reaches port `8080`. The app pairs with the Bearer token independently of the `origin` option: `POST /api/pair/redeem` is exempt from the origin check, and authenticated requests with the Bearer token bypass it too. The API itself answers the CORS preflight for the app's WebView origin; this App does not add or rewrite CORS headers.

### Using your Cloudflare Tunnel for the mobile app

You already reach Home Assistant through the Cloudflared App. To give the mobile app an HTTPS address for openGym:

1. In the Cloudflared App configuration, add an additional public hostname (for example `gym.example.com`) with service pointing to the Home Assistant host on port `8080` (for example `http://192.168.1.50:8080`, or whatever address the Cloudflared container uses to reach the Home Assistant host).
2. Keep `origin` in this App set to your Home Assistant address (for example `https://ha.example.com`), not the new `gym` hostname. The browser UI still runs through Home Assistant ingress; the mobile app uses `https://gym.example.com` for pairing and sync.
3. Use `https://gym.example.com` as the server address in the openGym mobile app.
4. Do not put a login proxy, SSO/forward-auth or extra CORS middleware in front of `https://gym.example.com/api/`: the mobile app needs the API's own CORS preflight response and its `Authorization: Bearer` header untouched. If you use Cloudflare Access, configure a service token as described in openGym's `docs/MOBILE.md` and bypass OPTIONS requests to the origin.

Do not expose plain HTTP port `8080` to the internet; the pairing code and bearer token travel in clear text without TLS. The token lasts 90 days by default and renews while the app is used; changing the session settings or using "Sign out everywhere" requires pairing the phone again.

### Direct browser access on port 8080

The port `8080` is primarily for the mobile app. In a normal browser, use the Home Assistant panel / sidebar. A browser opening `http://<HOME_ASSISTANT_IP>:8080` directly has a different origin from `origin`; on HTTPS the browser's same-origin signals may allow basic use, but passkeys are bound to the `origin` hostname/origin and password sign-in on plain HTTP checks `origin`, so use ingress for the browser.

## Data and backups

Upstream openGym stores everything under `/data` (the App's private data directory):

| Path | Contents |
| --- | --- |
| `db.json` | Profiles and public passkey data |
| `db.json.bak` | Last good copy of `db.json` |
| `state-<user>.json` | Each user's plan, workouts, body weight and settings |
| `uploads/` | Photos and videos for custom exercises |
| `secret` | Session-cookie/token signing key |
| `vapid.json` | Push notification keys |
| `audit.log` | Admin activity log |
| `coach.json`, `coach/` | Optional AI coach settings/state |
| `options.json` | Home Assistant App options (managed by Supervisor, ignored by openGym) |

`/coach-auth` is a separate, non-persistent directory for an optional AI provider login cache; it is not backed up and not needed.

Backups are **cold**: the App stops briefly while Home Assistant copies `/data`. All openGym data is included; nothing is excluded. Losing the `secret` file signs everyone out and requires re-pairing phones. Because the data includes personal workout/body data and uploads, protect your Home Assistant backups accordingly.

## Multiple users

- `first_user_admin` makes your first profile admin. The admin dashboard lets you manage users, create invite codes, reset passwords and configure the AI coach.
- Enable `invite_only` after creating your own profile if you want to restrict sign-ups.
- `allow_guest: false` removes the guest button; guest mode never talks to the server anyway.

## AI coach and MCP

- The packaged API is the upstream default image. It supports the AI coach with hosted API-key providers (Anthropic, OpenAI, Gemini, OpenRouter, local OpenAI-compatible endpoints, etc.) configured by an admin in the app. The optional upstream `coach` image target (Claude Agent SDK / Codex CLI, ~300 MB extra) is not included in this App.
- The optional `mcp` container (remote MCP over HTTPS) is not included; `/mcp` is therefore unavailable.

## Updating

- Updates are delivered through Home Assistant. When a new stable openGym release is published on GitHub, this repository's workflow verifies both `opengym-web` and `opengym-api` images for the version, builds and smoke-tests the wrapper image, then updates the App version. Enable **auto-update** on the App page to install it automatically.
- After an update, the Supervisor replaces the container image; your `/data` directory and configuration are kept.

## Security and limitations

- The web UI is adjusted only enough to be embeddable in the same-origin Home Assistant ingress iframe: nginx sends `X-Frame-Options: SAMEORIGIN` and the upstream CSP has `frame-ancestors 'self'` instead of `'none'`. The rest of the upstream security headers and CSP (including its inline-script hash) are inherited unchanged.
- Port `8080` has no Home Assistant authentication; openGym's own sign-in/pairing protects it. Use HTTPS for remote access and never forward plain HTTP port `8080` to the internet.
- The Cloudflared-side hostname for the mobile app is outside this App; configure it in your Cloudflared App.
- Passkeys work only when Home Assistant is opened via HTTPS (or localhost). On HTTP LAN use password sign-in.
- If you change the Home Assistant address (scheme/host/port), update `origin`; existing passkeys are bound to the old hostname.
- Upstream openGym is licensed under **AGPL-3.0**. The exercise media is licensed to openGym by Gym visual and is shipped inside the upstream image; this repository only packages the upstream images. The wrapper files in this repository are MIT-licensed.

## Troubleshooting

- **"This server only takes changes made at ..." / "cross-origin request refused":** `origin` does not match the address in your browser. Set it to the exact scheme + host + port you use for Home Assistant (no path) and restart the App. The API log line names the expected `ORIGIN` and `RP_ID`.
- **Passkeys fail:** passkeys require opening Home Assistant over HTTPS and an `origin` matching that hostname. On plain HTTP use password sign-in or access Home Assistant via your Cloudflare Tunnel HTTPS address.
- **Mobile app says CORS refused / login page instead of openGym:** make sure the mobile app hits port `8080` directly or the Cloudflared hostname for that port, not Home Assistant's port `8123`, and that no proxy/SSO intercepts `/api/`.
- **Port 8080 already in use:** change the host port in the App's Network configuration (container port `8080/tcp`) and use the new port as the mobile app server address.
- **App page shows unhealthy:** open the App log; the wrapper runs the Node API and nginx in one container and logs startup lines `openGym HA: origin=...` and `gym-api on :3000`.
- **Forgotten password:** an admin can generate a one-time reset code from the openGym admin dashboard.

## Support and license

- Packaging issues (Home Assistant App configuration, wrapper image, ingress, update workflow): open an issue in [cediqqu/cediqqu-ha-apps](https://github.com/cediqqu/cediqqu-ha-apps/issues).
- openGym bugs and feature requests: use the [upstream repository](https://github.com/DuarteSantos8/openGym).
- openGym is licensed under [AGPL-3.0](https://github.com/DuarteSantos8/openGym/blob/main/LICENSE). See upstream `NOTICE.md` for third-party notices, including the exercise media license.
