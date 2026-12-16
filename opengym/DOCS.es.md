# Documentación de openGym

Esta App empaqueta [openGym](https://github.com/DuarteSantos8/openGym) para Home Assistant. Upstream openGym son dos contenedores: `opengym-web` (nginx que sirve la app React y hace proxy de `/api`) y `opengym-api` (API Node que guarda los datos en JSON). Esta App ejecuta ambos dentro de un solo contenedor construido a partir de las imágenes oficiales:

- **Puerto 8099 (ingress de Home Assistant):** sirve la interfaz web dentro de Home Assistant para el botón **Open Web UI** y el panel **Show in sidebar**.
- **Puerto 8080 (acceso directo):** sirve la misma app para la **app móvil de openGym** (y acceso directo en la LAN). Home Assistant lo publica en el puerto `8080` del host.

## Requisitos

- Home Assistant OS o Home Assistant Supervised.
- Puerto TCP `8080` libre en el host (si lo cambias en la sección Red de la App, usa el nuevo puerto como dirección del servidor en la app móvil).
- Opción `origin` configurada con la URL exacta con la que abres Home Assistant.

## Instalación y configuración

1. Añade este repositorio a Home Assistant (**Ajustes → Apps → Instalar app → menú superior derecho → Repositorios**) con `https://github.com/cediqqu/cediqqu-ha-apps`.
2. Instala **openGym**.
3. Abre la pestaña **Configuración** y pon **URL de Home Assistant (origin)** con la dirección exacta con la que abres Home Assistant:
   - Ejemplos: `http://192.168.1.50:8123`, `http://homeassistant.local:8123` o `https://ha.example.com`.
   - Esquema + host + puerto opcional, **sin ruta y sin barra final**.
   - Si usas Cloudflare Tunnel, pon aquí tu dirección pública HTTPS (por ejemplo `https://ha.example.com`).
4. Guarda la configuración e inicia/reinicia la App.
5. Pulsa **Open Web UI** en la página de la App, o activa **Show in sidebar**, y crea tu perfil.

### Por qué importa `origin`

openGym usa passkeys WebAuthn y una comprobación de origen para las peticiones del navegador. La API compara el origen del navegador con `ORIGIN` y registra las passkeys para ese hostname (`RP_ID`). Si `origin` no coincide con la dirección del navegador, el inicio de sesión y los cambios se rechazan con un mensaje que indica el valor esperado. Después de cambiar `origin`, reinicia la App.

- Las **passkeys** requieren un contexto seguro: Home Assistant abierto por **HTTPS** (por ejemplo mediante Cloudflare Tunnel) o `localhost`.
- En una dirección **HTTP local** los navegadores no ofrecen passkeys. El inicio de sesión con contraseña viene activado por defecto (`password_login: true`) para poder crear un perfil e iniciar sesión con contraseña.

## Opciones

| Opción | Por defecto | Descripción |
| --- | --- | --- |
| `origin` | `http://homeassistant.local:8123` | URL exacta con la que se abre Home Assistant (esquema, host, puerto opcional; sin ruta). `RP_ID` se deriva de su hostname. |
| `password_login` | `true` | Ofrece inicio de sesión con nombre + contraseña y perfiles con contraseña además de passkeys. Recomendado para HTTP en LAN. |
| `first_user_admin` | `true` | El primer perfil creado se convierte en administrador (panel de administración, códigos de invitación, restablecer contraseñas). |
| `allow_guest` | `true` | Muestra «Continuar sin cuenta». Los datos de invitado solo se guardan en ese navegador. |
| `invite_only` | `false` | Exige un código de invitación del panel de administración para crear perfiles nuevos. Crea tu propio perfil primero. |
| `default_lang` | vacío | Idioma por defecto para visitantes nuevos, p. ej. `es`, `en`, `de`, `fr`, `pt-BR`. Vacío sigue el idioma del navegador. |
| `rp_name` | `openGym` | Nombre que muestra el navegador/sistema en el diálogo de la passkey. |

## Usar la app móvil de openGym

Las apps de iPhone/iPad y Android de openGym pueden conectarse a este servidor mediante un **código de emparejamiento + Bearer token**. La app móvil no usa passkeys; se empareja desde una sesión del navegador:

1. Abre openGym en un navegador con sesión iniciada (el panel lateral de Home Assistant sirve).
2. Ve a **Ajustes → Cuenta → Pair the mobile app** y confirma que eres tú (passkey en HTTPS, o tu contraseña si `password_login` está activado).
3. Anota el código de un solo uso (vale 5 minutos; puedes generar otro).
4. En la app móvil elige **Connect to my server**, introduce la dirección del servidor y el código:
   - **Android en la red local:** `http://<IP_DE_HOME_ASSISTANT>:8080` (la app Android admite HTTP sin cifrar en LAN; úsalo solo en tu propia red).
   - **iPhone/iPad o acceso desde fuera:** usa una dirección **HTTPS** que llegue al puerto `8080`. La app se empareja con el Bearer token independientemente de la opción `origin`: `POST /api/pair/redeem` está exento de la comprobación de origen, y las peticiones autenticadas con Bearer también la saltan. La propia API responde el preflight CORS para el origen del WebView de la app; esta App no añade ni reescribe cabeceras CORS.

### Usar tu Cloudflare Tunnel para la app móvil

Ya accedes a Home Assistant desde fuera mediante la App Cloudflared. Para dar a la app móvil una dirección HTTPS de openGym:

1. En la configuración de la App Cloudflared, añade un hostname público adicional (por ejemplo `gym.example.com`) con servicio apuntando al host de Home Assistant en el puerto `8080` (por ejemplo `http://192.168.1.50:8080`, o la dirección que use el contenedor Cloudflared para llegar al host de Home Assistant).
2. Mantén `origin` en esta App con tu dirección de Home Assistant (por ejemplo `https://ha.example.com`), no con el nuevo hostname `gym`. La interfaz del navegador sigue yendo por el ingress de Home Assistant; la app móvil usa `https://gym.example.com` para emparejarse y sincronizar.
3. Usa `https://gym.example.com` como dirección del servidor en la app móvil de openGym.
4. No pongas un proxy de login, SSO/forward-auth ni otro middleware CORS delante de `https://gym.example.com/api/`: la app móvil necesita la respuesta del preflight CORS de la propia API y la cabecera `Authorization: Bearer` sin tocar. Si usas Cloudflare Access, configura un service token como explica `docs/MOBILE.md` de openGym y permite las peticiones OPTIONS al origen.

No expongas el puerto HTTP `8080` a internet sin cifrar; el código de emparejamiento y el bearer token viajarían en claro sin TLS. El token dura 90 días por defecto y se renueva mientras la app se usa; cambiar la sesión o usar «Sign out everywhere» obliga a emparejar de nuevo el teléfono.

### Acceso directo con navegador en el puerto 8080

El puerto `8080` está pensado principalmente para la app móvil. En un navegador normal usa el panel lateral de Home Assistant. Un navegador que abra `http://<IP_DE_HOME_ASSISTANT>:8080` directamente tiene un origen distinto de `origin`; en HTTPS las señales same-origin del navegador pueden permitir uso básico, pero las passkeys están ligadas al origen/hostname de `origin` y el inicio de sesión con contraseña en HTTP comprueba `origin`, así que usa ingress para el navegador.

## Datos y copias de seguridad

openGym guarda todo en `/data` (directorio de datos privados de la App):

| Ruta | Contenido |
| --- | --- |
| `db.json` | Perfiles y datos públicos de passkeys |
| `db.json.bak` | Última copia buena de `db.json` |
| `state-<usuario>.json` | Plan, entrenamientos, peso corporal y ajustes de cada usuario |
| `uploads/` | Fotos y vídeos de ejercicios personalizados |
| `secret` | Clave de firma de cookies/tokens de sesión |
| `vapid.json` | Claves de notificaciones push |
| `audit.log` | Registro de actividad de administración |
| `coach.json`, `coach/` | Ajustes/estado opcionales del coach de IA |
| `options.json` | Opciones de la App de Home Assistant (gestionado por Supervisor, ignorado por openGym) |

`/coach-auth` es un directorio aparte no persistente para la caché de login opcional de un proveedor de IA; no se respalda y no es necesario.

Las copias son **en frío**: la App se detiene brevemente mientras Home Assistant copia `/data`. Se incluyen todos los datos de openGym; no se excluye nada. Perder `secret` cierra todas las sesiones y obliga a volver a emparejar los teléfonos. Como los datos incluyen información personal de entrenamientos y peso corporal y subidas, protege tus backups de Home Assistant en consecuencia.

## Varios usuarios

- `first_user_admin` hace administrador a tu primer perfil. El panel de administración permite gestionar usuarios, crear códigos de invitación, restablecer contraseñas y configurar el coach de IA.
- Activa `invite_only` después de crear tu propio perfil si quieres restringir los registros.
- `allow_guest: false` quita el botón de invitado; el modo invitado nunca habla con el servidor de todos modos.

## Coach de IA y MCP

- La API empaquetada es la imagen upstream por defecto. Admite el coach de IA con proveedores de API con clave (Anthropic, OpenAI, Gemini, OpenRouter, endpoints locales compatibles con OpenAI, etc.) configurados por un administrador en la app. El target opcional `coach` de upstream (Claude Agent SDK / Codex CLI, ~300 MB extra) no está incluido en esta App.
- El contenedor opcional `mcp` (MCP remoto por HTTPS) no está incluido; por tanto `/mcp` no está disponible.

## Actualizaciones

- Las actualizaciones se entregan a través de Home Assistant. Cuando se publica una nueva release estable de openGym en GitHub, el workflow de este repositorio comprueba las imágenes `opengym-web` y `opengym-api` de esa versión, construye y hace smoke-test de la imagen envoltorio y después actualiza la versión de la App. Activa **auto-update** en la página de la App para instalarla automáticamente.
- Tras una actualización, el Supervisor sustituye la imagen del contenedor; tu directorio `/data` y tu configuración se conservan.

## Seguridad y limitaciones

- La interfaz web solo se ajusta lo necesario para poder incrustarse en el iframe same-origin del ingress de Home Assistant: nginx envía `X-Frame-Options: SAMEORIGIN` y el CSP de upstream tiene `frame-ancestors 'self'` en vez de `'none'`. El resto de cabeceras de seguridad y el CSP de upstream (incluido el hash del script inline) se heredan sin cambios.
- El puerto `8080` no tiene la autenticación de Home Assistant; lo protege el propio inicio de sesión/emparejamiento de openGym. Usa HTTPS para acceso remoto y nunca reenvíes el puerto HTTP `8080` a internet.
- El hostname de Cloudflared para la app móvil queda fuera de esta App; configúralo en tu App Cloudflared.
- Las passkeys solo funcionan si Home Assistant se abre por HTTPS (o localhost). En HTTP local usa inicio de sesión con contraseña.
- Si cambias la dirección de Home Assistant (esquema/host/puerto), actualiza `origin`; las passkeys existentes quedan ligadas al hostname anterior.
- openGym upstream tiene licencia **AGPL-3.0**. Los medios de ejercicios tienen licencia de Gym visual para openGym y vienen dentro de la imagen upstream; este repositorio solo empaqueta las imágenes upstream. Los archivos del envoltorio de este repositorio son MIT.

## Solución de problemas

- **«This server only takes changes made at ...» / «cross-origin request refused»:** `origin` no coincide con la dirección de tu navegador. Pon el esquema + host + puerto exactos con los que abres Home Assistant (sin ruta) y reinicia la App. La línea de log de la API indica el `ORIGIN` y `RP_ID` esperados.
- **Fallan las passkeys:** requieren abrir Home Assistant por HTTPS y un `origin` que coincida con ese hostname. En HTTP usa inicio de sesión con contraseña o accede a Home Assistant por tu dirección HTTPS de Cloudflare Tunnel.
- **La app móvil dice CORS rechazado o recibe una página de login en vez de openGym:** asegúrate de que la app móvil llega al puerto `8080` directo o al hostname de Cloudflared para ese puerto, no al puerto `8123` de Home Assistant, y de que ningún proxy/SSO intercepta `/api/`.
- **Puerto 8080 ocupado:** cambia el puerto del host en la configuración de Red de la App (puerto de contenedor `8080/tcp`) y usa el nuevo puerto como dirección del servidor en la app móvil.
- **La App aparece unhealthy:** revisa el log de la App; el envoltorio ejecuta la API Node y nginx en un solo contenedor y registra `openGym HA: origin=...` y `gym-api on :3000`.
- **Contraseña olvidada:** un administrador puede generar un código de restablecimiento de un solo uso desde el panel de administración de openGym.

## Soporte y licencia

- Problemas de empaquetado (configuración de la App, imagen envoltorio, ingress, workflow): abre un issue en [cediqqu/cediqqu-ha-apps](https://github.com/cediqqu/cediqqu-ha-apps/issues).
- Errores y peticiones de openGym: usa el [repositorio upstream](https://github.com/DuarteSantos8/openGym).
- openGym tiene licencia [AGPL-3.0](https://github.com/DuarteSantos8/openGym/blob/main/LICENSE). Consulta `NOTICE.md` upstream para avisos de terceros, incluida la licencia de los medios de ejercicios.
