# syntax=docker/dockerfile:1
# Home Assistant wrapper image for KX-Bridge.
# Adds nginx ingress support (sidebar panel) and a small UI compatibility
# patch on top of the official upstream image.
ARG BUILD_VERSION=1.0.0-rc2
FROM gitea.it-drui.de/viewit/kx-bridge:${BUILD_VERSION}

USER root

RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /var/lib/nginx/body /var/lib/nginx/proxy /var/lib/nginx/fastcgi /var/lib/nginx/uwsgi /var/lib/nginx/scgi \
    && chown -R www-data:www-data /var/lib/nginx

COPY rootfs/ /

RUN chmod 755 /usr/local/bin/kx-ha-entrypoint.py /usr/local/lib/kx-ha/patch_ui.py \
    && python3 /usr/local/lib/kx-ha/patch_ui.py \
    && nginx -t -c /etc/nginx/nginx.conf

ENV KX_HA_WRAPPER=1

EXPOSE 7125 8099

ENTRYPOINT ["/usr/local/bin/kx-ha-entrypoint.py"]
