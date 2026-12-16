# KX-Bridge

Empaquetado como App de Home Assistant de [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release): un puente compatible con Moonraker entre una Anycubic Kobra X (y impresoras compatibles) y OrcaSlicer, con una interfaz web completa integrada.

La App ejecuta un envoltorio ligero sobre la imagen oficial upstream que añade soporte de **ingress de Home Assistant**, por lo que la interfaz web se abre dentro de Home Assistant y se puede añadir a la barra lateral. El puerto `7125` sigue expuesto para OrcaSlicer y el acceso directo. El envoltorio sigue automáticamente las releases estables upstream.

[Read in English](README.md)

## Características

- **Panel lateral / navegador integrado:** pulsa **Open Web UI** o activa **Show in sidebar** en la página de la App; no hace falta abrir otra pestaña ni puerto para la interfaz.
- Iniciar, pausar, reanudar y cancelar impresiones; controlar temperaturas, ejes, ventiladores y velocidad.
- Estado en vivo, cámara, progreso y capas.
- Gestión de filamento multicolor AMS / ACE, integración con Spoolman y perfiles de OrcaSlicer del usuario.
- Explorador de G-code, subidas e historial de impresión.
- Soporte multi-impresora (acceso directo en los puertos `7125–7130`).
- Sigue exponiendo la API Moonraker en el puerto `7125` para OrcaSlicer.

## Requisitos

- Home Assistant OS o Supervised (Supervisor es necesario para las Apps).
- La impresora debe ser accesible desde Home Assistant en la red local, con el **modo LAN** activado.

## Inicio rápido

1. Instala la App e iníciala.
2. Pulsa **Open Web UI** en la página de la App, o activa **Show in sidebar** para abrir KX-Bridge desde la barra lateral de Home Assistant.
3. Ve a la pestaña **Printers**, pulsa **+ Add printer** e introduce la IP de la impresora. Las credenciales se obtienen automáticamente.
4. En OrcaSlicer elige el tipo de conexión **Moonraker** y pon como host `http://<IP_DE_HOME_ASSISTANT>:7125`.

Consulta la pestaña **Documentation** para las opciones, copias de seguridad, varias impresoras y solución de problemas.
