# syntax=docker/dockerfile:1
# Home Assistant wrapper image for openGym.
# Combines the official upstream web (nginx + frontend) and api (Node) images
# into one container, adds a second listen port for the mobile app and makes
# the web UI embeddable in the Home Assistant ingress panel.
ARG BUILD_VERSION=1.4.7

FROM ghcr.io/duartesantos8/opengym-api:${BUILD_VERSION} AS api
FROM ghcr.io/duartesantos8/opengym-web:${BUILD_VERSION}

USER root

# Runtime libraries for the Node binary copied from the api image.
RUN apk add --no-cache libstdc++ libgcc libatomic ca-certificates \
    && mkdir -p /coach-auth

COPY --from=api /usr/local/bin/node /usr/local/bin/node
COPY --from=api /app /app
COPY rootfs/ /

RUN chmod 755 /usr/local/bin/opengym-ha-entrypoint.cjs /usr/local/lib/opengym-ha/patch-nginx.cjs \
    && /usr/local/lib/opengym-ha/patch-nginx.cjs

ENV NGINX_PORT=8099 \
    DIRECT_PORT=8080 \
    BACKEND=127.0.0.1 \
    PORT=3000

EXPOSE 8080 8099

ENTRYPOINT ["/usr/local/bin/opengym-ha-entrypoint.cjs"]
