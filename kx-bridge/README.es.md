# KX-Bridge

Empaquetado como App de Home Assistant de [KX-Bridge](https://gitea.it-drui.de/viewit/KX-Bridge-Release): un puente compatible con Moonraker entre una Anycubic Kobra X (y impresoras compatibles) y OrcaSlicer, con una interfaz web completa integrada.

La App ejecuta la imagen oficial upstream sin modificarla y sigue automáticamente sus releases estables.

[Read in English](README.md)

## Características

- Iniciar, pausar, reanudar y cancelar impresiones; controlar temperaturas, ejes, ventiladores y velocidad.
- Estado en vivo, cámara, progreso y capas.
- Gestión de filamento multicolor AMS / ACE, integración con Spoolman y perfiles de OrcaSlicer del usuario.
- Explorador de G-code, subidas e historial de impresión.
- Soporte multi-impresora con una sola instancia del puente.
- Interfaz web incluida, sin necesidad de integración adicional para el dashboard.

## Requisitos

- Home Assistant OS o Supervised (Supervisor es necesario para las Apps).
- La impresora debe ser accesible desde Home Assistant en la red local, con el **modo LAN** activado.

## Inicio rápido

1. Instala la App e iníciala.
2. Abre la interfaz web de **KX-Bridge** con el botón **Open Web UI** de la página de la App (puerto `7125`).
3. Ve a la pestaña **Printers**, pulsa **+ Add printer** e introduce la IP de la impresora. Las credenciales se obtienen automáticamente.
4. En OrcaSlicer elige el tipo de conexión **Moonraker** y pon como host `http://<IP_DE_HOME_ASSISTANT>:7125`.

Consulta la pestaña **Documentation** para las instrucciones completas, copias de seguridad, varias impresoras y solución de problemas.
