#!/usr/local/bin/node
'use strict';

/*
 * Entrypoint of the openGym Home Assistant App wrapper image.
 *
 * Runs the upstream openGym API and the upstream web container's nginx in the
 * same container. The nginx template is patched at build time to listen on
 * 8099 (Home Assistant ingress / sidebar) and 8080 (direct access for the
 * openGym mobile app). This script maps Home Assistant App options to the
 * environment variables the upstream API expects and makes the web UI
 * embeddable in the Home Assistant panel (same-origin frame only).
 */

const fs = require('fs');
const { spawn } = require('child_process');

const APP_DIR = '/app';
const OPTIONS_FILES = ['/data/options.json', '/app/data/options.json'];
const DEFAULT_ORIGIN = 'http://homeassistant.local:8123';

function readOptions() {
  for (const file of OPTIONS_FILES) {
    try {
      const raw = fs.readFileSync(file, 'utf8');
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) return parsed;
    } catch (err) {
      if (err && err.code !== 'ENOENT') {
        console.error(`openGym HA: could not read ${file}: ${err.message}`);
      }
    }
  }
  return {};
}

function asBool(value, fallback) {
  if (value === undefined || value === null) return fallback;
  if (typeof value === 'boolean') return value;
  const text = String(value).trim().toLowerCase();
  if (['1', 'true', 'yes', 'on'].includes(text)) return true;
  if (['0', 'false', 'no', 'off', ''].includes(text)) return false;
  return fallback;
}

function normalizeOrigin(input) {
  const raw = String(input || '').trim() || DEFAULT_ORIGIN;
  try {
    const url = new URL(raw);
    if (url.protocol !== 'http:' && url.protocol !== 'https:') {
      throw new Error('scheme must be http or https');
    }
    if (!url.hostname) throw new Error('missing host name');
    const origin = `${url.protocol}//${url.host}`;
    if (raw.replace(/\/+$/, '') !== origin) {
      console.error(`openGym HA: normalized origin ${JSON.stringify(raw)} to ${origin}`);
    }
    return { origin, rpId: url.hostname.replace(/^\[|\]$/g, '') };
  } catch (err) {
    console.error(
      `openGym HA: invalid origin ${JSON.stringify(raw)} (${err.message}); ` +
        `falling back to ${DEFAULT_ORIGIN}`
    );
    const fallback = new URL(DEFAULT_ORIGIN);
    return { origin: `${fallback.protocol}//${fallback.host}`, rpId: fallback.hostname };
  }
}

function main() {
  const options = readOptions();
  const { origin, rpId } = normalizeOrigin(options.origin);
  const rpName = String(options.rp_name || 'openGym').trim() || 'openGym';
  const passwordLogin = asBool(options.password_login, true);
  const firstUserAdmin = asBool(options.first_user_admin, true);
  const allowGuest = asBool(options.allow_guest, true);
  const inviteOnly = asBool(options.invite_only, false);
  const defaultLang = String(options.default_lang || '').trim();

  const env = Object.assign({}, process.env, {
    DATA_DIR: '/data',
    PORT: '3000',
    TRUST_PROXY: '1',
    ORIGIN: origin,
    RP_ID: rpId,
    RP_NAME: rpName,
    PASSWORD_LOGIN: passwordLogin ? '1' : '0',
    FIRST_USER_ADMIN: firstUserAdmin ? '1' : '0',
    ALLOW_GUEST: allowGuest ? '1' : '0',
    INVITE_ONLY: inviteOnly ? '1' : '0',
    // nginx template (rendered by the upstream web entrypoint)
    NGINX_PORT: '8099',
    DIRECT_PORT: '8080',
    BACKEND: '127.0.0.1',
    RESOLVER: '127.0.0.1',
    REAL_IP_FROM: '172.30.32.2',
    CF_CONNECTING_IP: '',
    BASE_PATH: '',
    MEDIA_UPLOAD_MAX: '112m',
    MCP_BACKEND: '127.0.0.1',
    MCP_PORT: '3000',
  });
  if (defaultLang) env.DEFAULT_LANG = defaultLang;
  else delete env.DEFAULT_LANG;

  // The upstream CSP allows framing nowhere; Home Assistant ingress shows apps
  // in a same-origin iframe, so relax only frame-ancestors from 'none' to 'self'.
  // Everything else (including the inline script hash) is inherited unchanged
  // from the upstream web image.
  const csp = String(env.CONTENT_SECURITY_POLICY || '');
  if (/frame-ancestors\s+'none'/.test(csp)) {
    env.CONTENT_SECURITY_POLICY = csp.replace(
      /frame-ancestors\s+'none'/g,
      "frame-ancestors 'self'"
    );
  } else if (!/frame-ancestors\b/.test(csp)) {
    env.CONTENT_SECURITY_POLICY = csp
      ? `${csp}; frame-ancestors 'self'`
      : "frame-ancestors 'self'";
  }

  try {
    fs.mkdirSync('/data', { recursive: true });
    fs.mkdirSync('/coach-auth', { recursive: true });
  } catch (err) {
    console.error(`openGym HA: could not create data directories: ${err.message}`);
  }

  console.log(
    `openGym HA: origin=${origin} rp_id=${rpId} password_login=${passwordLogin ? 'on' : 'off'} ` +
      `first_user_admin=${firstUserAdmin ? 'on' : 'off'} allow_guest=${allowGuest ? 'on' : 'off'} ` +
      `invite_only=${inviteOnly ? 'on' : 'off'}`
  );

  const children = new Set();
  let stopping = false;
  let exitCode = 0;

  function stop(code) {
    if (stopping) return;
    stopping = true;
    exitCode = code;
    if (children.size === 0) process.exit(exitCode);
    for (const child of children) {
      try {
        child.kill('SIGTERM');
      } catch (_) {}
    }
    setTimeout(() => {
      for (const child of children) {
        try {
          child.kill('SIGKILL');
        } catch (_) {}
      }
      process.exit(exitCode || 1);
    }, 5000).unref();
  }

  function start(name, command, args, options) {
    const child = spawn(command, args, Object.assign({ stdio: 'inherit' }, options));
    children.add(child);
    child.on('error', (err) => {
      console.error(`openGym HA: failed to start ${name}: ${err.message}`);
      stop(1);
    });
    child.on('exit', (code, signal) => {
      children.delete(child);
      if (!stopping) {
        console.error(
          `openGym HA: ${name} exited unexpectedly (code=${code}, signal=${signal})`
        );
        stop(code && code !== 0 ? code : 1);
      } else if (children.size === 0) {
        process.exit(exitCode);
      }
    });
    return child;
  }

  process.on('SIGTERM', () => stop(0));
  process.on('SIGINT', () => stop(0));

  start('api', process.execPath, ['/app/server.js'], { cwd: APP_DIR, env });
  start('web', '/docker-entrypoint.sh', ['nginx', '-g', 'daemon off;'], {
    cwd: '/',
    env,
  });
}

main();
