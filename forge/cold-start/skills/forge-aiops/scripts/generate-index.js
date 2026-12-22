#!/usr/bin/env node
// release: core
// generate-index.js — Rebuild QUEUE_INDEX.md from entry frontmatter.
//
// This is the deterministic backend for the aiops skill's "Dashboard" operation.
//
// Why this exists: QUEUE_INDEX.md is a GENERATED artifact. Rebuilding it by hand
// lets section lists drift out of sync with per-status counts, creating silent
// duplicates and missing entries. This script makes the rebuild reproducible: every
// line is derived from an entry's frontmatter, so re-running it is idempotent.
//
// Self-location: the script resolves all paths relative to its own __dirname,
// which sits at <aiops-root>/scripts/. This means it runs correctly from any
// working directory as long as the aiops folder structure is intact:
//
//   <aiops-root>/
//     scripts/
//       generate-index.js   ← this file
//     queue/
//       OPS-001_*.md        ← scanned (archive/ subdir excluded)
//     QUEUE_INDEX.md        ← written here
//
// Another log: pass --queue "<folder>" to read entries from that folder. The index is
// then written next to it. Any "<Word>-<number>" name works (AIOPS-001_x.md, Problem-001 X.md).
//
// Source of truth for an entry's one-line summary is its `title:` field. To change
// a dashboard line, edit the entry — never hand-edit QUEUE_INDEX.md.
//
// Usage:
//   node scripts/generate-index.js           # rebuild and write QUEUE_INDEX.md
//   node scripts/generate-index.js --check   # print to stdout, do not write (preview)
//   node scripts/generate-index.js --queue "<folder>"

'use strict';

const fs   = require('fs');
const path = require('path');

// ── Path configuration ────────────────────────────────────────────────────────
// Default: resolve relative to this script's location (<aiops-root>/scripts/).

const queueArg   = process.argv.indexOf('--queue');
const QUEUE_DIR  = queueArg > -1 && process.argv[queueArg + 1]
  ? path.resolve(process.argv[queueArg + 1])
  : path.join(path.resolve(__dirname, '..'), 'queue');     // <aiops-root>/queue/
const AIOPS_ROOT = path.dirname(QUEUE_DIR);                // <aiops-root>/
const INDEX_PATH = path.join(AIOPS_ROOT, 'QUEUE_INDEX.md');

// ── Runtime flags ─────────────────────────────────────────────────────────────

const CHECK = process.argv.includes('--check');

// ── Section definitions ───────────────────────────────────────────────────────
// Sections appear in this order in the dashboard. A status not claimed by any
// section lands in a trailing "Other" section — nothing is ever dropped silently.

const SECTIONS = [
  { heading: 'Inbox',                          statuses: ['inbox'] },
  { heading: 'Open (in-progress / active)',    statuses: ['triaged', 'in-progress', 'open', 'queued'] },
  { heading: 'Shipped / Resolved',             statuses: ['shipped-mvp', 'shipped', 'resolved', 'fixed', 'closed'] },
];

// Known statuses appear first in the summary table; unknowns follow alphabetically.
const STATUS_ORDER = ['inbox', 'triaged', 'in-progress', 'open', 'queued', 'shipped-mvp', 'shipped', 'resolved', 'fixed', 'closed'];

// ── YAML frontmatter helpers ──────────────────────────────────────────────────

function extractFrontmatter(raw) {
  const m = raw.match(/^---\n([\s\S]*?)\n---/);
  return m ? m[1] : '';
}

function readField(fm, key) {
  const m = fm.match(new RegExp('^' + key + ':\\s*(.*)$', 'm'));
  if (!m) return null;
  let v = m[1].trim();
  if (v === '' || v === 'null' || v === '[]') return null;
  // Strip surrounding quotes
  if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) {
    v = v.slice(1, -1).replace(/\\"/g, '"');
  }
  return v;
}

// ── Entry parsing ─────────────────────────────────────────────────────────────

const ENTRY = /^([A-Za-z]+)-(\d+)[_ ].*\.md$/;

function parseEntry(filename) {
  const raw = fs.readFileSync(path.join(QUEUE_DIR, filename), 'utf8');
  const fm  = extractFrontmatter(raw);

  const name    = filename.match(ENTRY) || [];
  const nameNum = name[2] || '000';
  const id      = readField(fm, 'id') || `${name[1]}-${nameNum}`;
  const idNum   = parseInt((id.match(/(\d+)/) || [])[1], 10) || parseInt(nameNum, 10) || 0;
  const created = readField(fm, 'created');

  let title = readField(fm, 'title');
  if (!title) {
    // Title-less entries: fall back to the first markdown H1, stripping any leading
    // "AIOPS-NNN" style token so the display reads cleanly.
    const h1 = raw.match(/^#\s+(.+)$/m);
    title = h1 ? h1[1].replace(/^[A-Za-z]+-\d+\s*/, '').trim() : filename.replace(/\.md$/, '');
  }

  return {
    filename,
    id,
    idNum,
    type:     readField(fm, 'type') || readField(fm, 'kind') || '?',
    status:   readField(fm, 'status')   || 'unfiled',
    priority: readField(fm, 'priority'),
    title,
    created:  created ? created.slice(0, 10) : null,
  };
}

// ── Formatting ────────────────────────────────────────────────────────────────

function formatLine(entry, showStatus) {
  const parts = [`**${entry.id}**`, `[${entry.type}]`];
  if (showStatus)      parts.push(entry.status);
  if (entry.priority)  parts.push(entry.priority);
  const date = entry.created ? ` (${entry.created})` : '';
  return `- ${parts.join(' ')} — ${entry.title}${date}`;
}

// ── Dashboard builder ─────────────────────────────────────────────────────────

function build() {
  const files = fs.readdirSync(QUEUE_DIR)
    .filter(f => ENTRY.test(f));

  const entries = files
    .map(parseEntry)
    .sort((a, b) => a.idNum - b.idNum);

  const counts = {};
  for (const e of entries) {
    counts[e.status] = (counts[e.status] || 0) + 1;
  }

  const ts = new Date().toISOString().slice(0, 19);
  let out = '';

  // Header
  out += `---\ntype: generated\nlast-updated: ${ts}\n---\n\n`;
  out += '# AIOps Queue Dashboard\n\n';
  out += '_Generated from entry frontmatter by `scripts/generate-index.js`'
       + '. Do NOT hand-edit — every line is rebuilt'
       + " from source on the next regen. To change a line, edit that entry's"
       + ' `title:` field. Excludes `queue/archive/`._\n\n';

  // Summary table
  out += '## Summary\n\n| Status | Total |\n|---|---|\n';
  const seen = new Set();
  for (const s of STATUS_ORDER) {
    if (counts[s] != null) { out += `| ${s} | ${counts[s]} |\n`; seen.add(s); }
  }
  for (const s of Object.keys(counts).sort()) {
    if (!seen.has(s)) out += `| ${s} | ${counts[s]} |\n`;
  }
  out += `| **All entries** | **${entries.length}** |\n\n`;

  // Per-section lists
  const placed = new Set();
  for (const sec of SECTIONS) {
    const items = entries.filter(e => sec.statuses.includes(e.status));
    if (!items.length) continue;
    items.forEach(e => placed.add(e.filename));
    out += `---\n\n## ${sec.heading}\n\n`;
    const mixedStatuses = sec.statuses.length > 1;
    for (const e of items) out += formatLine(e, mixedStatuses) + '\n';
    out += '\n';
  }

  // Catch-all for unknown statuses
  const leftover = entries.filter(e => !placed.has(e.filename));
  if (leftover.length) {
    out += `---\n\n## Other\n\n`;
    for (const e of leftover) out += formatLine(e, true) + '\n';
    out += '\n';
  }

  return { out, entries, counts };
}

// ── Entry point ───────────────────────────────────────────────────────────────

function main() {
  // Validate queue directory exists
  if (!fs.existsSync(QUEUE_DIR)) {
    console.error(`[generate-index] ERROR: queue directory not found: ${QUEUE_DIR}`);
    console.error('  Pass the log folder with --queue.');
    process.exit(1);
  }

  const { out, entries, counts } = build();

  if (CHECK) {
    process.stdout.write(out);
    return;
  }

  fs.writeFileSync(INDEX_PATH, out);
  console.log(`[generate-index] wrote ${path.relative(AIOPS_ROOT, INDEX_PATH)} — ${entries.length} entries`);

  const ordered = [
    ...STATUS_ORDER.filter(s => counts[s] != null),
    ...Object.keys(counts).filter(s => !STATUS_ORDER.includes(s)).sort(),
  ];
  for (const s of ordered) {
    console.log(`  ${s}: ${counts[s]}`);
  }
}

main();
