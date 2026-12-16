/* KX-HA-INGRESS-SHIM */
/*
 * Makes the KX-Bridge web UI work behind the Home Assistant ingress proxy
 * (/api/hassio_ingress/<token>/...) without changing direct port 7125 access.
 *
 * Home Assistant ingress forwards the path after the token unchanged, so the
 * frontend only needs to prefix root-absolute URLs (/kx/..., /api/...) with the
 * ingress base path. Direct access has no ingress base and is left untouched.
 */
(function () {
  'use strict';

  var match = window.location.pathname.match(/^\/api\/hassio_ingress\/[^\/]+/);
  var base = match ? match[0] : '';
  window.__kxIngressBase = base;

  function withBase(input) {
    if (!base) return input;
    if (typeof input === 'string') {
      if (input.charAt(0) !== '/' || input.charAt(1) === '/') return input;
      if (input === base || input.indexOf(base + '/') === 0) return input;
      return base + input;
    }
    if (typeof URL !== 'undefined' && input instanceof URL) {
      if (input.origin === window.location.origin) {
        var path = input.pathname;
        if (
          path.charAt(0) === '/' &&
          path.charAt(1) !== '/' &&
          path !== base &&
          path.indexOf(base + '/') !== 0
        ) {
          return new URL(base + path + input.search + input.hash, window.location.origin);
        }
      }
    }
    return input;
  }
  window.__kxIngressUrl = withBase;

  if (!base) return;

  if (typeof window.fetch === 'function') {
    var origFetch = window.fetch.bind(window);
    window.fetch = function (input, init) {
      if (typeof input === 'string' || (typeof URL !== 'undefined' && input instanceof URL)) {
        input = withBase(input);
      } else if (typeof Request !== 'undefined' && input instanceof Request) {
        var requestUrl = withBase(input.url);
        if (requestUrl !== input.url) input = new Request(requestUrl, input);
      }
      return origFetch(input, init);
    };
  }

  if (typeof window.EventSource === 'function') {
    var OrigEventSource = window.EventSource;
    function IngressEventSource(url, config) {
      return new OrigEventSource(withBase(String(url)), config);
    }
    IngressEventSource.prototype = OrigEventSource.prototype;
    IngressEventSource.CONNECTING = OrigEventSource.CONNECTING;
    IngressEventSource.OPEN = OrigEventSource.OPEN;
    IngressEventSource.CLOSED = OrigEventSource.CLOSED;
    window.EventSource = IngressEventSource;
  }

  if (typeof window.XMLHttpRequest === 'function') {
    var origOpen = XMLHttpRequest.prototype.open;
    XMLHttpRequest.prototype.open = function (method, url) {
      var args = Array.prototype.slice.call(arguments);
      if (typeof args[1] === 'string') args[1] = withBase(args[1]);
      return origOpen.apply(this, args);
    };
  }

  if (typeof window.WebSocket === 'function') {
    var OrigWebSocket = window.WebSocket;
    function IngressWebSocket(url, protocols) {
      var target = String(url);
      if (target.charAt(0) === '/' && target.charAt(1) !== '/') {
        var scheme = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
        target = scheme + window.location.host + withBase(target);
      }
      if (protocols !== undefined) return new OrigWebSocket(target, protocols);
      return new OrigWebSocket(target);
    }
    IngressWebSocket.prototype = OrigWebSocket.prototype;
    IngressWebSocket.CONNECTING = OrigWebSocket.CONNECTING;
    IngressWebSocket.OPEN = OrigWebSocket.OPEN;
    IngressWebSocket.CLOSING = OrigWebSocket.CLOSING;
    IngressWebSocket.CLOSED = OrigWebSocket.CLOSED;
    window.WebSocket = IngressWebSocket;
  }
})();
