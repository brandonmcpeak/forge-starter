#!/usr/bin/env node
// release: core
// PostToolUse hook: Write | Edit | MultiEdit | Read
//
// WHAT IT DOES
//   After any file-touching tool call, injects a [LINK-HINT] block (agent-only,
//   via stdout additionalContext — no UI noise) that tells the agent the
//   canonical, cwd-relative href for the file it just touched, plus whether the
//   path is safe to wrap in a clickable chat link at all. This is the enforcement
//   half of the file-references discipline: clickable links resolve in the client
//   ONLY for files inside the session cwd tree, so the hook hands the agent the
//   exact href and a hard DO-NOT-link verdict for the cases that would dead-link
//   (outside-cwd, directories, nonexistent paths).
//
//   It pairs with a `file-references` rule the model reads; the hook is the
//   deterministic backstop so the agent does not have to recompute the path form.
//
// INSTALL
//   1. Copy this file to ~/.claude/hooks/link-hint.js
//   2. Register it in ~/.claude/settings.json under hooks.PostToolUse with a
//      matcher of "Write|Edit|MultiEdit|Read" pointing at:
//          node ~/.claude/hooks/link-hint.js
//   3. (Optional) edit the OBSIDIAN CONFIG block below if you use Obsidian.
//
// OPTIONAL OBSIDIAN INTEGRATION
//   If you keep your files in an Obsidian vault, the hook can also emit a
//   one-click "open" link for vault files: an "open in Obsidian" link for
//   markdown (via a tiny localhost redirect shim, because some desktop clients
//   will not hand obsidian:// URIs to the OS directly), and a browser file://
//   link for browser-renderable files (.html previews, .pdf, images). This is
//   entirely optional. Non-Obsidian users: set ENABLE_OBSIDIAN to false (or
//   delete the clearly-marked OBSIDIAN blocks below) and the hook keeps doing the
//   core file-link enforcement with zero open-link behavior. Everything
//   Obsidian-specific is fenced so it is trivial to excise; nothing outside the
//   fences depends on it.

const fs = require('fs');
const path = require('path');
const os = require('os');

const HOME = os.homedir();

// ─── OPTIONAL OBSIDIAN CONFIG (block 1 of 3) ────────────────────────────────
// Delete this block, or set ENABLE_OBSIDIAN = false, if you do not use Obsidian.
const ENABLE_OBSIDIAN = false;            // set true + set VAULT_ROOT to enable
const VAULT_ROOT = '/absolute/path/to/your/Obsidian/vault';
const OBSIDIAN_SHIM = 'http://127.0.0.1:47842/obs';   // local redirect shim
// Extensions a browser renders meaningfully (vs. download-as-garbage). The
// browser "open" sibling fires ONLY for these; other non-markdown files get no
// open-link at all (their normal editor link is the right target).
const BROWSER_RENDERABLE = new Set([
  '.html', '.htm', '.pdf', '.svg',
  '.png', '.jpg', '.jpeg', '.gif', '.webp', '.avif', '.bmp', '.ico',
  '.mp4', '.webm', '.mov', '.mp3', '.wav', '.ogg', '.m4a',
]);
// ─── END OPTIONAL OBSIDIAN CONFIG ───────────────────────────────────────────

let d = '';
process.stdin.on('data', c => (d += c));
process.stdin.on('end', () => {
  try {
    const input = d ? JSON.parse(d) : {};
    const cwd = input.cwd || process.cwd();
    const fp = input.tool_input && input.tool_input.file_path;
    if (!fp) { emit({}); return; }

    const abs = path.resolve(fp);
    const stat = safeStat(abs);
    const isFile = stat && stat.isFile();
    const isDir = stat && stat.isDirectory();
    const insideCwd = isInside(cwd, abs);
    const rel = insideCwd ? path.relative(cwd, abs) : null;
    const ext = path.extname(abs).toLowerCase();
    const isMarkdown = ext === '.md';

    // ─── OPTIONAL OBSIDIAN (block 2 of 3) ───────────────────────────────────
    const insideVault = ENABLE_OBSIDIAN && isInside(VAULT_ROOT, abs);
    const isBrowserRenderable = BROWSER_RENDERABLE.has(ext);
    // ─── END OPTIONAL OBSIDIAN ──────────────────────────────────────────────

    const lines = [
      '[LINK-HINT]',
      `cwd: ${cwd}`,
      `abs: ${abs}`,
    ];
    if (rel !== null && rel !== '') lines.push(`href: ${rel}`);
    lines.push(`inside-cwd: ${insideCwd}`);
    lines.push(`is-file: ${!!isFile}`);
    if (isDir) lines.push('is-directory: true');

    // ─── OPTIONAL OBSIDIAN (block 3 of 3) ───────────────────────────────────
    // Markdown vault files → Obsidian deep link via the shim.
    // Browser-renderable vault files (.html, .pdf, images, svg, media) → file://.
    // Any other non-markdown vault file → NO open-link (editor link suffices).
    // Delete this whole block for a no-Obsidian setup; the core verdicts below
    // (DO-NOT-link guidance) still fire.
    if (insideVault && isFile && isMarkdown) {
      lines.push(`obs: ${OBSIDIAN_SHIM}?path=${encodeURIComponent(abs)}`);
    } else if (insideVault && isFile && isBrowserRenderable) {
      lines.push(`browser: ${fileUrl(abs)}`);
    }
    // ─── END OPTIONAL OBSIDIAN ──────────────────────────────────────────────

    if (!insideCwd) lines.push('→ DO NOT link in chat. Use prose fallback with abs path in backticks.');
    if (isDir) lines.push('→ DO NOT link directories. Use prose with trailing slash in backticks.');
    if (!stat) lines.push('→ Path does not exist on disk. DO NOT link. Use prose fallback.');

    // ─── OPTIONAL OBSIDIAN (guidance lines; safe to delete with the blocks) ──
    if (insideVault && isFile && isMarkdown) {
      lines.push('→ After ANY chat reference to this file, append a CLICKABLE markdown-link sibling using the obs URL above:');
      lines.push('    [(Obsidian)](<obs URL>)   — paired with the cwd-relative file link');
      lines.push('  The URL points at a local redirect shim that bounces to obsidian://. Backticked form is FORBIDDEN.');
    } else if (insideVault && isFile && isBrowserRenderable) {
      lines.push('→ Browser-renderable vault file. After ANY chat reference, append a CLICKABLE [Open in browser](<browser URL>) sibling using the browser URL above (opens via file://). Backticked form is FORBIDDEN.');
    }
    // ─── END OPTIONAL OBSIDIAN ──────────────────────────────────────────────

    emit({
      hookSpecificOutput: {
        hookEventName: 'PostToolUse',
        additionalContext: lines.join('\n'),
      },
    });
  } catch (err) {
    process.stderr.write(`[link-hint] error: ${err.message}\n`);
    emit({});
  }
});

function emit(obj) {
  process.stdout.write(JSON.stringify(obj));
}

function safeStat(p) {
  try { return fs.statSync(p); } catch { return null; }
}

function isInside(parent, child) {
  const p = path.resolve(parent);
  const c = path.resolve(child);
  return c === p || c.startsWith(p + path.sep);
}

// Build a file:// URL with each path segment percent-encoded (handles spaces and
// other reserved chars) while preserving the "/" separators. Used for the
// optional browser-open link on browser-renderable vault files.
function fileUrl(absPath) {
  const encoded = absPath.split('/').map(encodeURIComponent).join('/');
  return `file://${encoded}`;
}
