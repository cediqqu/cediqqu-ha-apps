# Cediqqu Home Assistant Apps

Repositorio público de [Apps de Home Assistant](https://contributors.home-assistant.io/apps/) (antiguos add-ons) para instalaciones de Home Assistant OS y Supervised.

Cada App envuelve una imagen Docker upstream sin reconstruirla. Un workflow programado de GitHub Actions revisa cada 6 horas las releases estables upstream, comprueba que el tag multi-arquitectura correspondiente existe en el registro y actualiza la versión y el changelog de la App. Home Assistant ofrece entonces la actualización a todos los usuarios.

[Read in English](README.md)

[![Abrir tu instancia de Home Assistant y mostrar el diálogo para añadir un repositorio de Apps con una URL concreta ya rellenada.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fcediqqu%2Fcediqqu-ha-apps)

## Apps

| App | Descripción | Web UI / API | Puertos opcionales |
| --- | --- | --- | --- |
| [KX-Bridge](kx-bridge/README.es.md) | Puente compatible con Moonraker para la Anycubic Kobra X con interfaz web propia, para usar con OrcaSlicer. | `7125/tcp` | `7126-7130/tcp` para impresoras adicionales |

## Instalación

1. Asegúrate de que Home Assistant funciona como **Home Assistant OS** o **Supervised** (Supervisor es necesario para las Apps).
2. Pulsa el badge de arriba, o ve a **Ajustes → Apps → Instalar app**, abre el menú de la esquina superior derecha y elige **Repositorios**.
3. Añade `https://github.com/cediqqu/cediqqu-ha-apps`.
4. Busca la App en la tienda, instálala e iníciala.
5. Opcionalmente activa **auto-update** en la página de la App para instalar automáticamente las nuevas releases upstream.

No hace falta token ni secreto: tanto el repositorio como las imágenes públicas referenciadas se descargan de forma anónima.

## Cómo funcionan las actualizaciones

- `.github/upstreams.json` describe, para cada App, dónde están las releases upstream y qué imagen hay que verificar.
- [`scripts/check_upstream.py`](scripts/check_upstream.py) consulta la última release estable, quita el prefijo configurado del tag (para KX-Bridge, `v1.0.0-rc2` se convierte en el tag de imagen `1.0.0-rc2`), comprueba que el tag existe en el registro con las plataformas necesarias y actualiza la `version` de `config.yaml` y el `CHANGELOG.md` de la App con las notas de la release upstream.
- [`.github/workflows/check-upstreams.yml`](.github/workflows/check-upstreams.yml) ejecuta el script cada 6 horas y de forma manual, y hace commit y push de los cambios.

## Añadir otra App a este repositorio

1. Crea una carpeta con el slug de la App, por ejemplo `my-app/`, con al menos `config.yaml`, `README.md` y `DOCS.md`.
2. En `config.yaml`, pon `image` como la imagen del registro **sin tag** y `version` como el tag que quieras fijar. El Supervisor siempre descarga el tag de imagen que coincide con `version`.
3. Añade una entrada a `.github/upstreams.json`:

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

4. Ejecuta `python3 scripts/check_upstream.py --app my-app --dry-run` para probar la comprobación en local y luego abre un pull request o lanza el workflow manualmente.

## Licencia

Los archivos de empaquetado de este repositorio están bajo [licencia MIT](LICENSE). Las imágenes de contenedor referenciadas son proyectos independientes con sus propias licencias. En particular, [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release) está desarrollado por viewit y tiene licencia GPL-3.0; este repositorio solo empaqueta la imagen upstream y usa su logo con atribución.
