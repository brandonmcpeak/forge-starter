---
release: core
name: forge-publish
description: "Makes a clean copy of a skill to share with someone, checked for private details first."
---

# Harness Component Publishing & Distribution

> **Forge folder:** `${CLAUDE_SKILL_DIR}/../..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

## Start here: share it with someone (no Git needed)

Use this path when the person wants to give a skill, rule or agent to someone ("share this with my brother", "send this to
my coworker"). It needs no Git, GitHub account, install script or repository. Use the Git path (`## Process` below) only when
they ask for a repository, a public release or a plugin.

1. **Find it.** A skill is the folder `~/.claude/skills/<name>/`. A rule is one file in the rule home (see
   `forge/references/per-layer/build-rule.md`). An agent is one file in `~/.claude/agents/`. A single file can be sent as it
   is: do step 2, skip steps 3 and 4.
2. **Read every file in it for private things**: passwords and keys, client or family names, email addresses, phone numbers,
   and folder paths with the person's own name in them. Show what you found. Take it out of a copy, never out of the original.
   Never zip a password or key.
3. **Make the zip on their Desktop** with the computer's own tools. If that zip name is taken, add today's date.
   - Mac: `ditto -c -k --keepParent --norsrc "$HOME/.claude/skills/<name>" "$HOME/Desktop/<name>.zip"`. If the skill folder is a
     link, use the real folder it points to.
   - Windows (PowerShell):
     `Compress-Archive -Path "$HOME\.claude\skills\<name>" -DestinationPath "$([Environment]::GetFolderPath('Desktop'))\<name>.zip"`
4. **Check the zip.** List what is inside (`unzip -l` on a Mac, `tar -tf` on Windows) and confirm `<name>/SKILL.md` is there.
5. **Give the person a short note to send with it**, in plain words. They attach the zip and send it themselves:

   > Here is a Claude skill I use for <what it does>. Unzip it, open Claude Code, and say: "Install the skill in this
   > folder", with the folder attached or its location. Then start a new chat and type `/<name>`, or just ask for
   > <what it does>.

   Add what it needs to work, if anything (a connected app, a certain file). For someone who uses only claude.ai, the note
   says: upload the zip in Settings > Capabilities > Skills.

That is the whole job. Offer the Git path only if they ask for more.

## Layer Awareness

This sub-skill is the **most layer-divergent** of the 10 sub-skills. Each layer has a distinct deployment pipeline; the per-layer references carry most of the load.

### How to dispatch

1. Resolve the layer from the source path (`staging/hooks/` → hook, `staging/rules/` → rule, etc.) or from `--layer <name>`.
2. Load `forge/references/per-layer/publish-<layer>.md` — this is the **load-bearing per-layer file** for publishing. Each describes its full deployment pipeline:
   - **hook** → `staging/hooks/<name>.js` → `~/.claude/hooks/<name>.js` + `~/.claude/settings.json` registration. Where `~/.claude/hooks/governance-protector.js` exists, this goes through `deploy_hook.sh` (verifies governance-pause marker fresh <30min). Otherwise show the person the change, and write it on their yes. No Node: a `"type": "prompt"` hook in `settings.json`, with no script
   - **rule** → `staging/rules/<topic>.md` → the rule home: `~/.claude/rules/my-claude/<topic>.md`, or `~/.claude/rules-conditional/<topic>.md` where a rule router exists (plus a trigger pointer in its index)
   - **skill** → for the person's own use, `~/.claude/skills/<name>/`; inside a plugin, plugin manifest registration + skill-router; Claude.ai variant via `forge-convert --target claude-ai` first
   - **agent** → `staging/agents/<name>.md` → `~/.claude/agents/<name>.md` or `<plugin>/agents/<name>.md`
   - **mcp** → wrapper skill that lists the MCP server in `allowed-tools`; install MCP server in `~/.claude.json` if not present
   - **memory** → frontmatter edit on existing files OR new section in `~/.claude/AGENTS.md` / subtree `AGENTS.md` / `MEMORY.md`
3. See also: `forge/references/publish-pipelines.md` for the consolidated cross-layer reference.

### Layer applicability for this sub-skill

Full coverage on all 6 layers (✅ hook / ✅ rule / ✅ skill / ✅ agent / ✅ mcp / ✅ memory) — but each is its own pipeline.

## Process

This is the Git path: a repository, an install script, a public release. To hand something to one person, use "Start here"
above instead.

### Step 1: Pre-Publish Validation

Run the full review before publishing:
1. Execute `/forge review <path>` and ensure score >= 80/100
2. Fix any critical or high-priority issues
3. Test with at least 5 trigger queries
4. Verify all cross-references resolve

### Step 2: Create Install Script

Generate `install.sh` that handles:

```bash
#!/usr/bin/env bash
# Install script for [skill-name]
# Usage: bash install.sh

set -euo pipefail

SKILL_DIR="$HOME/.claude/skills"
AGENT_DIR="$HOME/.claude/agents"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Installing [skill-name] skill..."

# Create directories
mkdir -p "$SKILL_DIR" "$AGENT_DIR"

# Copy main skill
cp -r "$SCRIPT_DIR/skill-name" "$SKILL_DIR/"
echo "  Installed: skill-name"

# Copy sub-skills
for skill in "$SCRIPT_DIR/skills"/skill-name-*/; do
    if [ -d "$skill" ]; then
        skill_basename=$(basename "$skill")
        cp -r "$skill" "$SKILL_DIR/"
        echo "  Installed: $skill_basename"
    fi
done

# Copy agents (if any)
if [ -d "$SCRIPT_DIR/agents" ]; then
    cp "$SCRIPT_DIR/agents"/*.md "$AGENT_DIR/" 2>/dev/null || true
    echo "  Installed agents"
fi

echo ""
echo "Installation complete!"
echo "Test with: /skill-name"
```

### Step 3: Create README.md (repo-level, NOT inside skill folder)

```markdown
# [Skill Name]

[1-2 sentence description focusing on outcomes, not features]

## What it does

[Bullet list of key capabilities]

## Installation

### Claude Code
```
git clone https://github.com/[user]/[repo]
cd [repo]
bash install.sh
```

### Claude.ai
1. Download the latest release (.zip)
2. Go to Settings > Capabilities > Skills
3. Click "Upload skill"
4. Select the downloaded .zip file

## Commands

| Command | Description |
|---------|-------------|
| `/skill-name` | [description] |
| `/skill-name cmd` | [description] |

## Examples

### [Example 1 title]
```
User: "[example input]"
```
[Description of what happens and expected output]

## Architecture

```
[file tree diagram]
```

## License

[License type]
```

### Step 4: Package for Distribution

**For Claude.ai upload:**
Run `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/package_component.py" <path> <output-dir>` to create a `.skill` zip file.

**For GitHub:**

**Carve-out target discipline (do this BEFORE `git init` or `git clone`; only where the global `~/.claude/AGENTS.md` points to a map of repositories, usually an `ARCHITECTURE.md`).** No map: use any normal folder the person picks, and skip to "Then". With a map, it governs the on-disk parent directory of a new carve-out repo:

- **Default target:** the folder the map uses for shared or published work (`carve_out_default=` in `forge/assets/local-setup.txt`, where that file exists).
- **Allowlisted standalone:** only paths the global AGENTS.md "Canonical Paths" section lists. Add new standalone paths to that allowlist *before* using them — don't squat first and document later.
- **Forbidden:** the root of the tree the map covers (`<root>/<carved-name>/`).

If a non-default placement is genuinely unavoidable, add a row to the map's "Anomalous placement" subsection *in the same commit that creates the carve-out* and surface the deviation in the handoff chat.

**Then:**

1. Create repository at the chosen on-disk path with README.md at root
2. Skill folder(s) at root level
3. install.sh at root level
4. Add LICENSE file
5. Add .gitignore (exclude .tmp/, __pycache__/, *.pyc)
6. **Post-build (skip unless you maintain a cross-repo repository map):** human-add a row for the new repo. **Never auto-commit the map** — ratification is a human step by design. If the map has its own drift-check script, run that first.

**For team deployment (Claude.ai admin):**
- Skills can be deployed workspace-wide by admins
- Package as .skill zip and upload through admin console

### Step 5: Create .gitignore

```
__pycache__/
*.pyc
*.pyo
.tmp/
*.egg-info/
dist/
build/
.env
*.skill
```

### Step 6: Release Checklist

- [ ] All files validated (score >= 80)
- [ ] install.sh tested on clean system
- [ ] README.md covers installation, usage, and examples
- [ ] LICENSE file included
- [ ] .gitignore configured
- [ ] No secrets or API keys in any file
- [ ] Test queries documented
- [ ] Version tagged (if using git)

### Step 7: Post-Publish

After publishing:
1. Test installation from scratch on a clean environment
2. Run all trigger test queries
3. Collect initial user feedback
4. Plan first iteration based on feedback
5. Set up issue templates for bug reports

## Distribution Channels

| Channel | Best For | Format |
|---------|----------|--------|
| A zip you send | One person: family, a friend, a coworker | `<name>.zip` (see "Start here") |
| GitHub | Open source, community | Repository + install.sh |
| Claude.ai upload | Personal use | .skill zip |
| Team admin | Organization-wide | .skill zip via admin console |
| Claude Plugin Marketplace | Wide distribution | .claude-plugin/ manifest |
