# Cediqqu Home Assistant Apps

Repositorio público de [Apps de Home Assistant](https://contributors.home-assistant.io/apps/) (antiguos add-ons) para instalaciones de Home Assistant OS y Supervised.

Cada App empaqueta una imagen Docker upstream para Home Assistant. Las Apps pueden usar la imagen upstream directamente o construir una imagen envoltorio ligera cuando la interfaz web upstream necesita ayuda para funcionar dentro de Home Assistant (por ejemplo, para ingress / barra lateral). Un workflow programado de GitHub Actions revisa cada 6 horas las releases estables upstream, comprueba que el tag multi-arquitectura existe en el registro, construye y publica la imagen envoltorio si hace falta, y actualiza la versión y el changelog de la App. Home Assistant ofrece entonces la actualización a todos los usuarios.

[Read in English](README.md)

[![Abrir tu instancia de Home Assistant y mostrar el diálogo para añadir un repositorio de Apps con una URL concreta ya rellenada.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fcediqqu%2Fcediqqu-ha-apps)

## Apps

| App | Descripción | Web UI / barra lateral | Puertos directos / API |
| --- | --- | --- | --- |
| [KX-Bridge](kx-bridge/README.es.md) | Puente compatible con Moonraker para la Anycubic Kobra X con interfaz web propia, para usar con OrcaSlicer. | Panel ingress + **Show in sidebar** | `7125/tcp`, opcionales `7126-7130/tcp` para impresoras adicionales |
| [openGym](opengym/README.es.md) | Entrenador de gimnasio y peso corporal autoalojado con rutinas, progreso, passkeys y apps móviles. | Panel ingress + **Show in sidebar** | `8080/tcp` para la app móvil de openGym (y acceso directo en LAN) |

## Instalación

1. Asegúrate de que Home Assistant funciona como **Home Assistant OS** o **Supervised** (Supervisor es necesario para las Apps).
2. Pulsa el badge de arriba, o ve a **Ajustes → Apps → Instalar app**, abre el menú de la esquina superior derecha y elige **Repositorios**.
3. Añade `https://github.com/cediqqu/cediqqu-ha-apps`.
4. Busca la App en la tienda, instálala e iníciala.
5. Opcionalmente activa **auto-update** en la página de la App para instalar automáticamente las nuevas releases upstream.

No hace falta token ni secreto: tanto el repositorio como las imágenes públicas referenciadas se descargan de forma anónima.

## Cómo funcionan las actualizaciones

- `.github/upstreams.json` describe, para cada App, dónde están las releases upstream y qué imagen o imágenes hay que verificar (un único `registry`/`repository` o una lista `images` para proyectos upstream de varios contenedores, como las imágenes web + api de openGym).
- [`scripts/check_upstream.py`](scripts/check_upstream.py) consulta la última release estable, quita el prefijo configurado del tag (para KX-Bridge, `v1.0.0-rc2` se convierte en el tag de imagen `1.0.0-rc2`; para openGym, `v1.4.7` en `1.4.7`), comprueba que existen todos los tags de imágenes upstream necesarios con las plataformas requeridas y actualiza la `version` de `config.yaml` y el `CHANGELOG.md` de la App con las notas de la release upstream.
- [`.github/workflows/check-upstreams.yml`](.github/workflows/check-upstreams.yml) ejecuta el script cada 6 horas y de forma manual. Si la carpeta de una App actualizada contiene un `Dockerfile`, primero construye y publica la imagen envoltorio (`<image>:<version>`, linux/amd64 + linux/arm64, argumento de build `BUILD_VERSION`) en GitHub Container Registry, ejecuta `tests/smoke.sh` si la App lo incluye, y solo después hace commit y push del cambio de versión. Así ningún usuario ve una actualización cuya imagen aún no existe o que falla las comprobaciones básicas.
- [`.github/workflows/build-images.yml`](.github/workflows/build-images.yml) construye, prueba y publica las imágenes envoltorio para las versiones actuales de `config.yaml` de forma manual (para la primera publicación o tras cambiar archivos del envoltorio y subir la versión de la App).

## Soporte de ingress / barra lateral en las Apps

Las apps de Home Assistant que sirven una interfaz web mediante ingress deben usar URLs relativas (o prefijar las URLs absolutas con la ruta de ingress), porque la interfaz se sirve bajo `/api/hassio_ingress/<token>/`. KX-Bridge upstream usa URLs absolutas desde la raíz, por lo que su carpeta de App contiene:

- `Dockerfile` — envuelve la imagen upstream y añade nginx;
- `rootfs/` — proxy nginx de ingress (puerto 8099, solo acepta la dirección del Supervisor `172.30.32.2`), parche de compatibilidad de la UI y entrypoint;
- `config.yaml` — `ingress: true`, `ingress_port: 8099`, `ingress_stream: true` (subidas de G-code en streaming), `panel_icon` y `panel_title` para la barra lateral.

Las nuevas apps deben usar una imagen upstream con soporte nativo de ingress o seguir el mismo patrón de envoltorio.

## Añadir otra App a este repositorio

1. Crea una carpeta con el slug de la App, por ejemplo `my-app/`, con al menos `config.yaml`, `README.md` y `DOCS.md`.
2. En `config.yaml`, pon `image` como la imagen del registro **sin tag** y `version` como el tag que quieras fijar. El Supervisor siempre descarga el tag de imagen que coincide con `version`.
3. Si la App necesita una imagen envoltorio (p. ej. soporte de ingress o paquetes extra), añade un `Dockerfile` que tome `ARG BUILD_VERSION` y lo use como tag de la imagen upstream, pon `image` a `ghcr.io/cediqqu/<nombre>`, activa `ingress: true` y ejecuta una vez el workflow **Build wrapper images** para publicar la versión actual.
4. Añade una entrada a `.github/upstreams.json`:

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

5. Ejecuta `python3 scripts/check_upstream.py --app my-app --dry-run` para probar la comprobación en local y luego abre un pull request o lanza el workflow manualmente.

## Licencia

Los archivos de empaquetado de este repositorio están bajo [licencia MIT](LICENSE). Las imágenes de contenedor referenciadas son proyectos independientes con sus propias licencias. En particular, [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release) está desarrollado por viewit y tiene licencia GPL-3.0, y [openGym](https://github.com/DuarteSantos8/openGym) tiene licencia AGPL-3.0 (sus medios de ejercicios tienen su propia licencia y aviso upstream). Este repositorio solo empaqueta las imágenes upstream y usa sus iconos con atribución.
