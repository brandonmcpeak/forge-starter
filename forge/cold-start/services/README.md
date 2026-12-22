<!-- release: core -->

# Obsidian open-link service (optional — Obsidian users only)

This folder is the **batteries-included default** for the `link-hint` hook's one-click
"open in Obsidian" feature. You only need it if you enabled the hook's Obsidian
integration (`ENABLE_OBSIDIAN = true`). Non-Obsidian users: ignore this folder.

## Pick your open-mechanism (the hook supports any of them)

The hook emits an `obs:` URL for markdown vault files. *How* that URL opens Obsidian
is your choice — the `forge-intake` wizard (or `/forge`) can walk you through picking:

1. **The localhost shim (DEFAULT — required for the Claude Mac app).** Some desktop
   clients, including the Claude Mac app, do **not** hand `obsidian://` URIs to the OS
   when clicked from chat. They *do* open `http://` links. The shim
   (`obsidian-link-shim.js`) listens on loopback and bounces `http://127.0.0.1:47842/obs?path=...`
   to the matching `obsidian://` URI. This is what makes the feature work for most
   adopters. **Install it self-serve:**
   ```bash
   bash install-shim.sh        # macOS: launchd agent at login. Other OSes: prints guidance.
   ```
   Uninstall with `bash install-shim.sh --uninstall`. Custom port:
   `OBSIDIAN_SHIM_PORT=12345 bash install-shim.sh` (then set the same port in the hook).

2. **Direct `obsidian://` (no shim).** If your client *does* route `obsidian://` on
   click, skip the shim and change the hook's `obs:` emission to output the raw
   `obsidian://open?path=...` URI directly. Simplest, but only works on clients that
   pass the URI to the OS.

3. **Your own opener.** If you already run an Obsidian-CLI / advanced-URI opener, wire
   the hook's `obs:` line to your mechanism. The hook just needs to emit a clickable
   URL that ends up opening the file.

## Files

| File | What it is |
|---|---|
| `obsidian-link-shim.js` | The loopback redirect service (port via `OBSIDIAN_SHIM_PORT`, default 47842). |
| `install-shim.sh` | Self-serve installer: derives node/HOME/paths, installs a launchd agent on macOS, prints systemd/manual guidance elsewhere. |

## Verify

```bash
curl -s http://127.0.0.1:47842/health   # -> ok
```
