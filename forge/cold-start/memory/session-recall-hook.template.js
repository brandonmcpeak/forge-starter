#!/usr/bin/env node
// release: core
//
// session-recall-hook.template.js - OPTIONAL SessionStart hook for automatic recall.
//
// What it does: walks up from the working directory to find the nearest WORKING-CONTEXT.md, injects
// the most important sections (within a token budget), and names where MEMORY.md lives so the agent
// knows to consult it. The rest of the memory system works WITHOUT this hook; add it only when you
// want recall to be automatic instead of a habit.
//
// Install: copy to ~/.claude/hooks/session-recall.js, then register it in ~/.claude/settings.json:
//   "hooks": { "SessionStart": [ { "hooks": [
//     { "type": "command", "command": "node ~/.claude/hooks/session-recall.js" } ] } ] }
// Adapt what it injects with /forge build --layer hook. Tune BUDGET and PRIORITY below.

const fs = require("fs");
const path = require("path");
const os = require("os");

const BUDGET = 2000; // max characters of WORKING-CONTEXT to inject
const FILENAME = "WORKING-CONTEXT.md";

// Section headings kept first when the file is larger than the budget (most useful at the top).
const PRIORITY = [
  /failed\s+approaches/i,
  /next\s+actions/i,
  /active\s+projects/i,
  /active\s+decisions/i,
  /constraints/i,
  /sprint\s+focus/i,
  /current\s+state/i,
];

function findWorkingContext(startDir) {
  let dir = startDir;
  const home = os.homedir();
  // Walk up until HOME; never cross above it.
  while (dir && dir.startsWith(home)) {
    const candidate = path.join(dir, FILENAME);
    if (fs.existsSync(candidate)) return candidate;
    const parent = path.dirname(dir);
    if (parent === dir) break;
    dir = parent;
  }
  return null;
}

function selectSections(content, budget) {
  if (content.length <= budget) return content;
  // Split on H2 headings, keep priority-matching sections first until the budget is spent.
  const blocks = content.split(/(?=^##\s)/m);
  const scored = blocks.map((b) => {
    const idx = PRIORITY.findIndex((re) => re.test(b));
    return { b, rank: idx === -1 ? PRIORITY.length : idx };
  });
  scored.sort((a, z) => a.rank - z.rank);
  let out = "";
  for (const { b } of scored) {
    if (out.length + b.length > budget) break;
    out += b;
  }
  return out.trim() || content.slice(0, budget);
}

function main() {
  let input = "";
  try {
    input = fs.readFileSync(0, "utf8");
  } catch (_) {}
  let cwd = process.cwd();
  try {
    const parsed = JSON.parse(input || "{}");
    if (parsed.cwd) cwd = parsed.cwd;
  } catch (_) {}

  const lines = [];
  lines.push("Memory stores available to you:");
  lines.push("- WORKING-CONTEXT.md at the current project/subtree level (injected below if found)");
  lines.push("- memory/MEMORY.md (the long-term index; open it when the task may have been solved before)");
  lines.push("");

  const wc = findWorkingContext(cwd);
  if (wc) {
    const content = fs.readFileSync(wc, "utf8");
    lines.push("[WORKING-CONTEXT] " + wc);
    lines.push("");
    lines.push(selectSections(content, BUDGET));
  } else {
    lines.push("(no WORKING-CONTEXT.md found walking up from the working directory)");
  }

  const out = {
    hookSpecificOutput: {
      hookEventName: "SessionStart",
      additionalContext: lines.join("\n"),
    },
  };
  process.stdout.write(JSON.stringify(out));
}

main();
