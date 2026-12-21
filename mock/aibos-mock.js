/* aibos-mock.js — Attrappe der Host-API des AIBOS-Plugin-Interface (api: 1).
 *
 * Stellt im Browser ein window.aibos bereit, damit eine Ansicht ohne Host läuft.
 * Kein Teil des Interface: Ein Host liefert window.aibos selbst; diese Datei ist
 * nur zum Entwickeln. Sie muss vor den Skripten der Ansicht geladen werden
 * (klassisches <script>, kein Modul). `plugin-preview` fügt sie selbst ein.
 *
 * Datenquellen, in dieser Reihenfolge:
 *   1. ein Vorschau-Server (`plugin-preview`) unter /__aibos/ mit echten Daten eines Ordners;
 *   2. window.AIBOS_MOCK = { tree, files, target, capabilities, … } vor dieser Datei;
 *   3. ein eingebauter Beispielbaum.
 * Werkzeuge zum Ausprobieren: aibos.mock.emit(ereignis, daten), aibos.mock.setScheme('dark').
 */
(function () {
  'use strict';
  if (window.aibos && !window.aibos.mock) return; // ein echter Host gewinnt

  var API = 1;
  var RIGHT_OF = {
    'storage.get': 'storage', 'storage.set': 'storage', 'storage.remove': 'storage',
    'fs.list': 'fs.read', 'fs.tree': 'fs.read', 'fs.readText': 'fs.read', 'fs.thumbnail': 'fs.read',
    'viewer.open': 'viewer.open', 'chat.new': 'chat.new', 'chat.send': 'chat.send'
  };
  var IMAGE = /\.(png|jpe?g|gif|webp)$/i;
  var VIDEO = /\.(mp4|mov|m4v)$/i;
  var cfg = window.AIBOS_MOCK || {};

  function err(code, message) { var e = new Error(message || code); e.code = code; return e; }

  var SAMPLE = {
    name: 'Beispiel', kind: 'folder', children: [
      { name: '@Memo', kind: 'folder', children: [
        { name: '01 Einstieg.md', kind: 'file', size: 2048, text: '# Einstieg\n\nBeispieltext der Attrappe.\n' },
        { name: '02 Konzept.md', kind: 'file', size: 4096, text: '# Konzept\n' }
      ] },
      { name: '@Image', kind: 'folder', children: [
        { name: 'bild.png', kind: 'file', size: 180000 }
      ] },
      { name: 'README.md', kind: 'file', size: 512, text: '# Beispiel\n' }
    ]
  };

  var listeners = {};
  var state = {
    server: false,
    plugin: { id: 'mock', permissions: null },
    tree: null,
    target: cfg.target || { kind: 'folder', name: 'Beispiel', path: '/mock/Beispiel' },
    scheme: cfg.scheme || (matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
    capabilities: cfg.capabilities || ['fs', 'fs.thumbnail', 'fs.thumbnail.video', 'viewer', 'chat']
  };

  /* ---- Aussehen ---- */
  var PALETTE = {
    light: { bg: '#ffffff', fg: '#1d1d1f', muted: '#6e6e73', accent: '#0a84ff', border: '#d2d2d7' },
    dark:  { bg: '#1e1e1e', fg: '#f5f5f7', muted: '#98989d', accent: '#0a84ff', border: '#3a3a3c' }
  };
  function applyScheme() {
    var p = PALETTE[state.scheme] || PALETTE.light, s = document.documentElement.style;
    s.setProperty('--aibos-bg', p.bg); s.setProperty('--aibos-fg', p.fg);
    s.setProperty('--aibos-muted', p.muted); s.setProperty('--aibos-accent', p.accent);
    s.setProperty('--aibos-border', p.border);
    s.setProperty('--aibos-font', '-apple-system, system-ui, sans-serif');
    s.setProperty('--aibos-font-size', '13px');
    s.setProperty('color-scheme', state.scheme);
  }
  applyScheme();

  /* ---- Pfade und Baum ---- */
  function normalize(path) {
    if (path == null) path = '';
    if (typeof path !== 'string') throw err('invalid-params', 'path muss ein Text sein');
    var out = [];
    path.split('/').forEach(function (part) {
      if (part === '' || part === '.') return;
      if (part === '..') { if (!out.length) throw err('outside-target', path); out.pop(); return; }
      out.push(part);
    });
    return out;
  }
  function hidden(name) { return name.charAt(0) === '.' || name === '@Secret'; }
  function findNode(parts) {
    var node = state.tree;
    for (var i = 0; i < parts.length; i++) {
      if (!node || node.kind !== 'folder' || hidden(parts[i])) throw err('not-found', parts.join('/'));
      node = (node.children || []).filter(function (c) { return c.name === parts[i]; })[0];
    }
    if (!node) throw err('not-found', parts.join('/'));
    return node;
  }
  function sizeOf(node) {
    if (node.kind === 'file') return node.size || 0;
    return (node.children || []).reduce(function (s, c) { return s + sizeOf(c); }, 0);
  }
  function copyTree(node, depth) {
    var out = { name: node.name, kind: node.kind, size: sizeOf(node) };
    if (node.kind === 'folder') {
      var kids = (node.children || []).filter(function (c) { return !hidden(c.name); });
      out.truncated = !!node.truncated || (depth <= 0 && kids.length > 0);
      out.children = depth > 0 ? kids.map(function (c) { return copyTree(c, depth - 1); }) : [];
    }
    return out;
  }

  /* ---- Server des Vorschau-Befehls ---- */
  function fetchJSON(url) {
    return fetch(url).then(function (r) {
      return r.json().then(function (body) {
        if (!r.ok) throw err(body.code || 'internal', body.message);
        return body;
      });
    });
  }

  /* ---- Bilder verkleinern ---- */
  function scaled(w, h, size) {
    var f = Math.min(1, size / Math.max(w, h));
    return { w: Math.max(1, Math.round(w * f)), h: Math.max(1, Math.round(h * f)) };
  }
  function drawToUrl(source, w, h, size, type) {
    var d = scaled(w, h, size), c = document.createElement('canvas');
    c.width = d.w; c.height = d.h;
    c.getContext('2d').drawImage(source, 0, 0, d.w, d.h);
    return { url: c.toDataURL(type, 0.85), width: d.w, height: d.h };
  }
  function placeholder(name, size) {
    var c = document.createElement('canvas'); c.width = size; c.height = Math.round(size * 0.75);
    var g = c.getContext('2d'); g.fillStyle = '#8e8e93'; g.fillRect(0, 0, c.width, c.height);
    g.fillStyle = '#ffffff'; g.font = Math.round(size / 10) + 'px sans-serif'; g.fillText(name, 8, c.height / 2);
    return { url: c.toDataURL('image/png'), width: c.width, height: c.height };
  }
  function imageThumb(src, size) {
    return new Promise(function (ok, bad) {
      var img = new Image();
      img.onload = function () { ok(drawToUrl(img, img.naturalWidth, img.naturalHeight, size, 'image/png')); };
      img.onerror = function () { bad(err('unsupported', 'Bild nicht lesbar')); };
      img.src = src;
    });
  }
  function videoThumb(src, size, at) {
    return new Promise(function (ok, bad) {
      var v = document.createElement('video');
      v.muted = true; v.preload = 'auto';
      v.onloadedmetadata = function () { v.currentTime = Math.min(v.duration * at, Math.max(0, v.duration - 0.05)); };
      v.onseeked = function () {
        var r = drawToUrl(v, v.videoWidth, v.videoHeight, size, 'image/jpeg');
        r.duration = v.duration; ok(r);
      };
      v.onerror = function () { bad(err('unsupported', 'Video nicht lesbar')); };
      v.src = src;
    });
  }

  /* ---- Methoden ---- */
  function needCap(cap) { if (state.capabilities.indexOf(cap) < 0) throw err('unsupported', cap); }
  function storageKey(params) {
    var scope = params.scope === 'target' ? '|' + state.target.path : '';
    return 'aibos-mock|' + state.plugin.id + scope + '|' + params.key;
  }
  var methods = {
    'host.info': function () {
      return { name: 'aibos-mock', version: '0.4.0', api: API, capabilities: state.capabilities.slice(),
               platform: /Mac/.test(navigator.platform) ? 'macos' : /Win/.test(navigator.platform) ? 'windows' : 'linux',
               locale: navigator.language || 'de', scheme: state.scheme };
    },
    'view.context': function () {
      return { plugin: state.plugin.id, view: 'main', target: state.target, fragment: location.hash.slice(1) };
    },
    'view.close': function () { console.info('[aibos-mock] view.close'); return {}; },
    'storage.get': function (p) {
      if (!p.key) throw err('invalid-params', 'key fehlt');
      var raw = localStorage.getItem(storageKey(p));
      return { value: raw == null ? null : JSON.parse(raw) };
    },
    'storage.set': function (p) {
      if (!p.key) throw err('invalid-params', 'key fehlt');
      localStorage.setItem(storageKey(p), JSON.stringify(p.value === undefined ? null : p.value)); return {};
    },
    'storage.remove': function (p) { localStorage.removeItem(storageKey(p)); return {}; },
    'fs.list': function (p) {
      needCap('fs');
      var parts = normalize(p.path);
      if (state.server) return fetchJSON('/__aibos/list?path=' + encodeURIComponent(parts.join('/')));
      var node = findNode(parts);
      if (node.kind !== 'folder') throw err('invalid-params', 'kein Ordner');
      return { entries: (node.children || []).filter(function (c) { return !hidden(c.name); }).map(function (c) {
        return { name: c.name, kind: c.kind, size: sizeOf(c), modified: c.modified || null,
                 project: !!c.project, drawer: c.name.charAt(0) === '@' };
      }) };
    },
    'fs.tree': function (p) {
      needCap('fs');
      var depth = p.depth == null ? 3 : p.depth;
      if (typeof depth !== 'number' || depth < 0 || depth > 8) throw err('invalid-params', 'depth 0 bis 8');
      var parts = normalize(p.path);
      if (state.server) return fetchJSON('/__aibos/tree?depth=' + depth + '&path=' + encodeURIComponent(parts.join('/')));
      return copyTree(findNode(parts), depth);
    },
    'fs.readText': function (p) {
      needCap('fs');
      var max = p.maxBytes == null ? 1048576 : p.maxBytes;
      if (typeof max !== 'number' || max < 1 || max > 1048576) throw err('invalid-params', 'maxBytes 1 bis 1 MiB');
      var parts = normalize(p.path);
      if (state.server) return fetchJSON('/__aibos/text?max=' + max + '&path=' + encodeURIComponent(parts.join('/')));
      var node = findNode(parts);
      if (node.kind !== 'file' || typeof node.text !== 'string') throw err('unsupported', 'keine Textdatei');
      return { text: node.text.slice(0, max), truncated: node.text.length > max };
    },
    'fs.thumbnail': function (p) {
      needCap('fs.thumbnail');
      var size = p.size == null ? 256 : p.size, at = p.at == null ? 0.5 : p.at;
      if (typeof size !== 'number' || size < 1 || size > 1024) throw err('invalid-params', 'size 1 bis 1024');
      if (typeof at !== 'number' || at < 0 || at > 1) throw err('invalid-params', 'at 0 bis 1');
      var parts = normalize(p.path), name = parts[parts.length - 1] || '';
      var isVideo = VIDEO.test(name);
      if (!IMAGE.test(name) && !isVideo) throw err('unsupported', 'kein Bild');
      if (isVideo) needCap('fs.thumbnail.video');
      if (!state.server) { findNode(parts); return placeholder(name, size); }
      var src = '/__aibos/raw?path=' + encodeURIComponent(parts.join('/'));
      return isVideo ? videoThumb(src, size, at) : imageThumb(src, size);
    },
    'viewer.open': function (p) { needCap('viewer'); console.info('[aibos-mock] viewer.open', p.path); return {}; },
    'chat.new': function (p) { needCap('chat'); console.info('[aibos-mock] chat.new', p.path); return {}; },
    'chat.send': function (p) { needCap('chat'); console.info('[aibos-mock] chat.send', p.text); return {}; }
  };

  /* ---- Start ---- */
  var ready = fetch('./plugin.json').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })
    .then(function (desc) {
      if (desc) state.plugin = { id: desc.id || 'mock', permissions: desc.permissions || [] };
      return fetch('/__aibos/context').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
    }).then(function (ctx) {
      if (ctx) { state.server = true; state.target = ctx.target; if (ctx.capabilities) state.capabilities = ctx.capabilities; }
      else state.tree = cfg.tree || SAMPLE;
      if (!ctx && cfg.target) state.target = cfg.target;
      console.info('[aibos-mock] bereit:', state.server ? 'Vorschau-Server' : 'Beispieldaten', state.target.path);
      return methods['host.info']();
    });

  function call(method, params) {
    params = params || {};
    return ready.then(function () {
      var fn = methods[method];
      if (!fn) throw err('method-not-found', method);
      var right = RIGHT_OF[method];
      if (right && state.plugin.permissions && state.plugin.permissions.indexOf(right) < 0)
        throw err('permission-denied', method + ' braucht das Recht ' + right);
      return fn(params);
    });
  }
  function on(event, handler) {
    (listeners[event] = listeners[event] || []).push(handler);
    return function () { listeners[event] = (listeners[event] || []).filter(function (h) { return h !== handler; }); };
  }
  function emit(event, data) { (listeners[event] || []).forEach(function (h) { try { h(data); } catch (e) { console.error(e); } }); }

  window.aibos = {
    api: API, ready: ready, call: call, on: on,
    mock: {
      emit: emit,
      setScheme: function (s) { state.scheme = s; applyScheme(); emit('host.scheme', { scheme: s }); },
      setTarget: function (t) { state.target = t; emit('view.target', t); }
    }
  };
})();
