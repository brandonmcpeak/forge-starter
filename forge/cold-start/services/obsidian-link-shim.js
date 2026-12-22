#!/usr/bin/env node
// release: core
// Obsidian link redirect shim — the batteries-included default for opening vault
// markdown files in one click from chat.
//
// WHY THIS EXISTS
//   Some desktop clients (notably the Claude Mac app) do NOT hand `obsidian://`
//   URIs to the OS when you click them from chat — so a raw `obsidian://open?...`
//   link looks clickable but does nothing. Those same clients DO open `http://`
//   links in your default browser. This shim listens on loopback, accepts
//   `/obs?path=<URL-encoded-absolute-path>`, and serves a tiny page that bounces
//   to the matching `obsidian://` URI, which the browser hands to the OS. One
//   click → Obsidian opens the file.
//
//   The `link-hint` hook emits `obs:` URLs in exactly this shim's format. If your
//   client already routes `obsidian://` directly (or you run your own opener),
//   you don't need this shim — point the hook at your mechanism instead. For
//   everyone on the Claude Mac app, this is the default that makes the feature work.
//
// CONFIG
//   Port via env OBSIDIAN_SHIM_PORT (default 47842). If you change it, set the
//   same value where the hook builds its OBSIDIAN_SHIM URL.
//
// RUN
//   Foreground:  node obsidian-link-shim.js
//   Persistent:  use install-shim.sh (macOS launchd) — see this folder's README.
//   Health:      GET /health -> 200 ok
//   Bind:        127.0.0.1 only (loopback; not reachable from the network).

'use strict';

const http = require('http');
const url = require('url');

const PORT = process.env.OBSIDIAN_SHIM_PORT ? Number(process.env.OBSIDIAN_SHIM_PORT) : 47842;
const HOST = '127.0.0.1';

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, ch => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[ch]));
}

const server = http.createServer((req, res) => {
  const parsed = url.parse(req.url, true);

  if (parsed.pathname === '/health') {
    res.writeHead(200, { 'Content-Type': 'text/plain' });
    res.end('ok\n');
    return;
  }

  if (parsed.pathname !== '/obs') {
    res.writeHead(404, { 'Content-Type': 'text/plain' });
    res.end('Not found. Use /obs?path=<URL-encoded-absolute-path>\n');
    return;
  }

  const p = parsed.query.path;
  if (!p || typeof p !== 'string') {
    res.writeHead(400, { 'Content-Type': 'text/plain' });
    res.end('Missing path query param.\n');
    return;
  }

  // parsed.query.path is already URL-decoded by url.parse(true). Re-encode for
  // the obsidian:// URI.
  const obsURI = `obsidian://open?path=${encodeURIComponent(p)}`;
  const obsHtml = escapeHtml(obsURI);

  // JS hands the obsidian:// URI to the OS handler via location.href (an external
  // protocol, so the page itself stays alive), then makes a BEST-EFFORT attempt
  // to self-close after a short countdown so these interstitial tabs do not pile
  // up. Caveat: most browsers block window.close() on a tab they opened from an
  // external app, so the close often no-ops — the countdown then just flips to a
  // "you can close this tab" hint. The visible link is the no-JS fallback.
  const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Opening in Obsidian…</title>
<style>
  body { font: 14px -apple-system, system-ui, sans-serif; padding: 2rem; color: #333; }
  a { color: #6c5ce7; }
  code { font: 12px ui-monospace, Menlo, monospace; background: #f4f4f4; padding: 0.1em 0.3em; border-radius: 3px; word-break: break-all; }
  #hint { color: #777; }
</style>
</head>
<body>
<p>Opening in Obsidian…</p>
<p id="hint">This tab will try to close itself.</p>
<p>If Obsidian didn't open, click here: <a href="${obsHtml}">${obsHtml}</a></p>
<p style="margin-top:2rem;color:#777"><small>Path: <code>${escapeHtml(p)}</code></small></p>
<script>
(function () {
  var obs = ${JSON.stringify(obsURI)};
  window.location.href = obs;
  var secs = 3;
  var hint = document.getElementById('hint');
  var tick = setInterval(function () {
    secs -= 1;
    if (hint) hint.textContent = 'This tab will try to close in ' + secs + 's…';
    if (secs <= 0) {
      clearInterval(tick);
      try { window.close(); } catch (e) {}
      try { window.open('', '_self'); window.close(); } catch (e) {}
      if (hint) hint.textContent = 'You can close this tab.';
    }
  }, 1000);
})();
</script>
</body>
</html>
`;

  res.writeHead(200, {
    'Content-Type': 'text/html; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(html);
});

server.on('error', err => {
  process.stderr.write(`[obsidian-link-shim] error: ${err.message}\n`);
  if (err.code === 'EADDRINUSE') {
    process.stderr.write(`[obsidian-link-shim] port ${PORT} already in use; another instance running?\n`);
    process.exit(2);
  }
  process.exit(1);
});

server.listen(PORT, HOST, () => {
  process.stderr.write(`[obsidian-link-shim] listening on http://${HOST}:${PORT}/obs (health: /health)\n`);
});

process.on('SIGTERM', () => { server.close(() => process.exit(0)); });
process.on('SIGINT', () => { server.close(() => process.exit(0)); });
