# openGym

Empaquetado como App de Home Assistant de [openGym](https://github.com/DuarteSantos8/openGym): un entrenador de gimnasio y peso corporal autoalojado con rutinas, entrenamientos guiados, gráficas de progreso, passkeys, importación de datos y apps móviles opcionales.

La App ejecuta los dos contenedores oficiales de openGym (el frontend web con nginx y la API en Node) dentro de una sola App de Home Assistant. La interfaz web se abre **dentro de Home Assistant** (Open Web UI / barra lateral), y el puerto directo `8080` permite que la **app móvil de openGym** se empareje y sincronice con tu servidor.

[Read in English](README.md)

## Características

- **Panel lateral / navegador integrado:** pulsa **Open Web UI** o activa **Show in sidebar** en la página de la App.
- **Soporte de app móvil:** empareja la app de iPhone/Android con el código de un solo uso de Ajustes → Cuenta → **Pair the mobile app**; Android puede usar `http://<IP_DE_HOME_ASSISTANT>:8080`; iPhone/iPad necesita HTTPS en ese puerto (p. ej. mediante tu Cloudflare Tunnel).
- Planifica rutinas, registra entrenamientos, sigue peso corporal y fotos de progreso, importa desde Strong/Hevy/FitNotes, 27 idiomas y coach de IA opcional con tu propia clave.
- Todos los datos se quedan en tu servidor en `/data` y se incluyen en las copias de seguridad de Home Assistant.

## Requisitos

- Home Assistant OS o Supervised.
- Puerto `8080` libre en el host de Home Assistant para el acceso directo/app móvil.
- Configura la opción `origin` con la URL exacta con la que abres Home Assistant (esquema, host y puerto, sin ruta). Las passkeys necesitan Home Assistant por HTTPS; para acceso por HTTP en la LAN, el inicio de sesión con contraseña viene activado por defecto.

## Inicio rápido

1. Instala la App.
2. Abre la pestaña **Configuración** de la App y pon `origin` con la URL de tu Home Assistant (por ejemplo `http://192.168.1.50:8123` o `https://ha.example.com`). Guarda e inicia/reinicia la App.
3. Pulsa **Open Web UI**, o activa **Show in sidebar**, y crea tu perfil.
4. Para la app móvil: abre Ajustes → Cuenta → **Pair the mobile app** en el navegador y luego introduce en la app la dirección de tu servidor (`http://<IP_DE_HOME_ASSISTANT>:8080` en Android, o tu dirección HTTPS para iPhone/iPad) y el código.

Consulta la pestaña **Documentation** para todas las opciones, configuración de la app móvil con Cloudflare Tunnel, copias de seguridad, seguridad y limitaciones.
