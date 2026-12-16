#!/usr/local/bin/node
'use strict';

/*
 * Patch the upstream openGym nginx template while building the wrapper image.
 *
 * - Add a second listen port (8080) for direct access by the openGym mobile
 *   app, next to the Home Assistant ingress port (8099).
 * - Change X-Frame-Options from DENY to SAMEORIGIN so Home Assistant can show
 *   the web UI in its same-origin ingress iframe.
 *
 * Every change is strict: if upstream changes the template so these matches
 * disappear, the image build fails instead of shipping a broken app.
 */

const fs = require('fs');

const TEMPLATE =
  process.env.OPENGYM_NGINX_TEMPLATE || '/etc/nginx/templates/default.conf.template';

function main() {
  let text = fs.readFileSync(TEMPLATE, 'utf8');

  const listen = 'listen ${NGINX_PORT};';
  const listenParts = text.split(listen);
  if (listenParts.length !== 2) {
    throw new Error(
      `expected exactly 1 "${listen}" in ${TEMPLATE}, found ${listenParts.length - 1}`
    );
  }
  text = `${listenParts[0]}${listen}\n    listen \${DIRECT_PORT};${listenParts[1]}`;

  const deny = 'X-Frame-Options "DENY"';
  const denyCount = text.split(deny).length - 1;
  if (denyCount < 1) {
    throw new Error(`expected "${deny}" in ${TEMPLATE}, found none`);
  }
  text = text.split(deny).join('X-Frame-Options "SAMEORIGIN"');
  if (text.includes(deny)) {
    throw new Error(`failed to replace every "${deny}" in ${TEMPLATE}`);
  }

  fs.writeFileSync(TEMPLATE, text, 'utf8');
  console.log(
    `openGym HA: patched nginx template (direct port 8080, ${denyCount} frame header(s))`
  );
}

try {
  main();
} catch (err) {
  console.error(`openGym HA patch-nginx error: ${err.message}`);
  process.exit(1);
}
