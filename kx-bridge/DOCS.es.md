# Documentación de KX-Bridge

Esta App empaqueta la imagen oficial de [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release) para Home Assistant. KX-Bridge es un puente compatible con Moonraker que habla directamente con una Anycubic Kobra X, de modo que OrcaSlicer y otros clientes Moonraker pueden controlar la impresora sin Klipper ni una Raspberry Pi aparte.

La imagen envoltorio publicada (`ghcr.io/cediqqu/kx-bridge-ha`) añade un pequeño proxy nginx de ingress y un parche de compatibilidad a la interfaz web upstream. Así la interfaz completa funciona dentro del panel de ingress de Home Assistant y en la barra lateral, manteniendo el acceso directo y la API Moonraker en el puerto `7125`.

## Requisitos

- Home Assistant OS o Home Assistant Supervised. Las Apps necesitan el Supervisor y no están disponibles en instalaciones Container o Core.
- Un puerto TCP libre en el host de Home Assistant. El puerto `7125` se usa para la primera impresora (y para OrcaSlicer).
- La impresora debe ser accesible desde Home Assistant en su IP de red local. En la pantalla de la impresora activa **Settings → LAN mode**.
- Si Home Assistant está en otra VLAN, permite el tráfico desde el host de Home Assistant hacia la impresora (HTTP/HTTPS, puerto MQTT `9883` y los puertos del stream de cámara).

## Instalación

1. Añade este repositorio a Home Assistant (**Ajustes → Apps → Instalar app → menú superior derecho → Repositorios**) con `https://github.com/cediqqu/cediqqu-ha-apps`.
2. Instala **KX-Bridge** e iníciala.
3. En la página de la App pulsa **Open Web UI**. La interfaz se abre dentro de Home Assistant mediante ingress.
4. Para dejarla en la barra de navegación, activa **Show in sidebar** en la página de la App. La entrada lateral usa el icono de impresora y el título **KX-Bridge**.
5. En la interfaz ve a la pestaña **Printers**, pulsa **+ Add printer** e introduce la IP de la impresora. KX-Bridge obtiene y descifra las credenciales de la impresora automáticamente y las guarda en `config.ini`.
6. Pulsa **Connect** en la esquina superior derecha. El indicador de estado muestra el estado de la impresora cuando la conexión está activa.

El **acceso directo** sigue disponible en `http://<IP_DE_HOME_ASSISTANT>:7125`. Úsalo para OrcaSlicer, para cambiar entre varias impresoras o si prefieres una pestaña normal del navegador. Ingress autentica a través de Home Assistant; el puerto `7125` no tiene login y está pensado solo para tu red local.

## Conectar OrcaSlicer

En OrcaSlicer, añade o edita la impresora con:

- **Tipo de conexión:** Moonraker
- **Host:** `http://<IP_DE_HOME_ASSISTANT>:7125`

Usa la URL completa incluyendo `http://` y el puerto. No selecciones Bambu ni Klipper como tipo de conexión.

## Opciones de configuración

| Opción | Valor por defecto | Descripción |
| --- | --- | --- |
| `public_base_url` | vacío | URL opcional que la impresora puede alcanzar para descargar el G-code subido, por ejemplo `http://192.168.1.50:7125`. |

Cuando subes un G-code e inicias la impresión desde el panel de Home Assistant, el puente indica a la impresora que descargue el archivo desde `/serve/...`. Por defecto el puente usa el nombre de host con el que abriste Home Assistant, sustituyendo el puerto por `7125`. Si abriste Home Assistant mediante un dominio, un proxy inverso HTTPS o un nombre de host que la impresora no puede resolver, configura `public_base_url` con `http://<IP_LAN_DE_HOME_ASSISTANT>:7125` (el puerto directo que expone esta App). Las subidas de OrcaSlicer al puerto `7125` ya usan una dirección accesible y no necesitan esta opción.

La App no tiene más opciones en la interfaz de Home Assistant; todo lo demás se configura en la interfaz web de KX-Bridge.

## Configuración y datos

La App guarda sus datos en dos ubicaciones persistentes:

| Punto de montaje en el contenedor | Ubicación en Home Assistant | Contenido |
| --- | --- | --- |
| `/app/config` | Carpeta de configuración pública de esta App (visible para administradores desde los editores de archivos, p. ej. File editor o Samba) | `config.ini` con las credenciales y ajustes de las impresoras, `plugins/` instalados por el usuario |
| `/app/data` | Datos privados de la App | `kx-bridge.db` (historial y metadatos), `gcodes/` (archivos G-code subidos) |

Cualquier cambio hecho en la interfaz se escribe directamente en los archivos persistentes anteriores y sobrevive a reinicios y actualizaciones de la App.

Puedes migrar una instalación Docker existente copiando su `config/config.ini` y `config/plugins/` a la carpeta de configuración de la App antes de iniciarla.

## Copias de seguridad

Las copias son **en frío** (`cold`): la App se detiene brevemente durante el backup para copiar la configuración de forma consistente.

Incluido en las copias de seguridad de Home Assistant:

- `config.ini` (credenciales de impresoras, ajustes de Spoolman, etc.)
- `plugins/` instalados por el usuario

Excluido de las copias de seguridad:

- `gcodes/*` — los archivos G-code subidos pueden ser grandes y se pueden volver a subir desde OrcaSlicer.
- `kx-bridge.db*` — base de datos SQLite con metadatos de archivos, miniaturas e historial de impresión. Se excluye junto con los archivos G-code para que una restauración nunca deje entradas apuntando a archivos inexistentes.

Tras restaurar un backup en una instalación nueva, las impresoras y ajustes se restauran y el explorador de G-code empieza vacío; vuelve a subir los archivos desde OrcaSlicer cuando los necesites.

## Varias impresoras

KX-Bridge admite varias impresoras en una sola instancia de la App. La impresora 1 usa el puerto `7125`, la 2 el `7126`, la 3 el `7127`, y así hasta `7130`.

Por defecto solo está activado el puerto `7125` para evitar conflictos. Para usar más impresoras:

1. Ve a **Ajustes → Apps → KX-Bridge → Configuración** y activa los puertos adicionales que necesites (`7126/tcp` … `7130/tcp`) en la sección Red.
2. Reinicia la App si Home Assistant lo pide.
3. Añade las impresoras adicionales en la interfaz web de KX-Bridge.

El **panel lateral / ingress está conectado a la primera instancia del puente en el puerto `7125`**, que es lo que necesita una configuración de una sola impresora. Si usas varias impresoras, abre la dirección directa `http://<IP_DE_HOME_ASSISTANT>:7125` (o los demás puertos activados) en una pestaña del navegador; así el cambio entre impresoras upstream sigue funcionando por completo.

## Actualizaciones

Las actualizaciones se entregan a través de Home Assistant:

- Cuando se publica una nueva release estable de KX-Bridge upstream, el workflow de este repositorio construye la imagen envoltorio para la nueva versión y después actualiza la versión de la App. Home Assistant ofrece entonces la actualización. Activa **auto-update** en la página de la App para instalarla automáticamente.
- Para actualizar manualmente, abre **Ajustes → Apps → KX-Bridge** e instala la actualización disponible, o recarga el repositorio en la tienda de Apps.
- **No uses el botón «Update» de la interfaz web de KX-Bridge.** Ese actualizador reemplaza unos pocos archivos Python dentro de la capa del contenedor en ejecución, que se descarta al reiniciar, y upstream recomienda explícitamente actualizar las instalaciones Docker descargando la imagen completa. El mecanismo de actualización de Home Assistant sustituye la imagen completa del contenedor y conserva tu configuración y datos.

## Seguridad

- KX-Bridge está diseñado para la red local. **No** expongas el puerto `7125` a internet ni lo reenvíes en el router.
- El proxy de ingress escucha en el puerto `8099` dentro del contenedor de la App y solo acepta conexiones del Supervisor de Home Assistant (`172.30.32.2`).
- `config.ini` contiene las credenciales de tu impresora. Se guarda en la carpeta de configuración de la App, visible para los administradores de Home Assistant. No lo compartas ni publiques backups que lo contengan.
- Las credenciales no dan acceso a los servicios cloud de Anycubic.
- Los plugins instalados en `plugins/` se ejecutan como Python sin sandbox y sus widgets web se ejecutan en la misma página del navegador que el resto de la interfaz. Instala solo plugins de fuentes de confianza.
- La App se ejecuta con el modo de protección por defecto de Home Assistant y no solicita acceso privilegiado, red del host ni dispositivos de hardware.

## Solución de problemas

- **El panel lateral está en blanco o muestra un error:** comprueba que la App está en marcha y revisa su log. El envoltorio parchea la UI upstream al construir la imagen; si upstream cambia la estructura del frontend, hará falta una nueva versión del envoltorio.
- **La página de la App no muestra Open Web UI o el acceso directo al 7125 no carga:** comprueba que el puerto `7125` está libre en el host de Home Assistant y que no lo usa otra App; después revisa el log de la App.
- **Imprimir un archivo subido desde el panel de Home Assistant falla mientras que con OrcaSlicer funciona:** probablemente la impresora no puede alcanzar el nombre de host derivado de la URL de tu navegador. Configura `public_base_url` con `http://<IP_LAN_DE_HOME_ASSISTANT>:7125` en la configuración de la App e inténtalo de nuevo.
- **No se encuentra la impresora o no hay modo LAN:** verifica que el modo LAN está activado en la impresora y que Home Assistant puede llegar a su IP en la misma red local.
- **Credenciales MQTT incorrectas:** elimina la impresora y vuelve a añadirla en la pestaña Printers para que se obtengan de nuevo las credenciales, o copia un `config.ini` que funcione en la carpeta de configuración de la App.
- **OrcaSlicer no conecta:** usa el tipo de conexión Moonraker, el host completo `http://<IP_DE_HOME_ASSISTANT>:7125` y asegúrate de que el puerto `7125` no está bloqueado por un firewall.
- **El stream de la cámara no arranca:** espera unos segundos tras conectar y revisa el log de la App por si hay errores de ffmpeg.
- **Puerto ocupado:** otro servicio del host de Home Assistant está usando `7125`. Libéralo o cambia el puerto del host en la configuración de Red de la App y usa ese puerto en OrcaSlicer y en el navegador.
- **Cambiar de impresora no funciona en el panel lateral:** usa la dirección directa `http://<IP_DE_HOME_ASSISTANT>:7125` en una pestaña del navegador para configuraciones con varias impresoras.

## Soporte y licencia

- Problemas de empaquetado (configuración de la App, envoltorio de ingress, workflow de actualizaciones, documentación): abre un issue en [cediqqu/cediqqu-ha-apps](https://github.com/cediqqu/cediqqu-ha-apps/issues).
- Errores y peticiones de KX-Bridge: usa el [repositorio upstream](https://gitea.it-drui.de/viewit/KX-Bridge-Release).
- KX-Bridge tiene licencia **GPL-3.0** de viewit. Este repositorio de empaquetado tiene licencia MIT; la imagen del contenedor contiene la aplicación KX-Bridge upstream sin modificar en su núcleo, más los archivos del envoltorio de ingress de este repositorio.
