#!/usr/bin/env bash
# release: core
# Forge — symlink-based installer
# Usage: bash install.sh [--target claude|codex|both] [--uninstall] [--dry-run] [--no-cold-start]
#
# Creates symlinks from your AI coding environment's skill directory into this
# repository. The canonical source stays here, so edits are immediately live.
#
# Environment targets:
#
#   --target claude   (default)   ~/.claude/skills/ + ~/.claude/agents/
#   --target codex                ~/.codex/skills/            (skills only)
#   --target both                 both of the above
#
# Run with no --target in an interactive terminal and you are asked which you
# use. In a non-interactive context (CI, piped script) it defaults to claude,
# which is the behaviour this installer has always had.
#
#   <skill root>/forge          -> <repo>/forge/              (orchestrator)
#   <skill root>/forge-*        -> <repo>/skills/forge-*/      (verb sub-skills)
#   <skill root>/forge-intake             -> <repo>/cold-start/skills/forge-intake/
#   <skill root>/visual-decision-surface  -> <repo>/cold-start/skills/visual-decision-surface/
#
# This is the installer for someone who works in a terminal and wants the skills linked to a clone.
# For everyone else there is the starter: a folder they open in the Claude app and say "set me up".
# On Windows, use the starter: it needs no symlinks. See STRUCTURE.md section 6.
#   ~/.claude/agents/forge-*.md -> <repo>/agents/forge-*.md    (Claude Code only)
#
# CODEX IS SKILLS-ONLY, DELIBERATELY. Forge's 19 specialist sub-agents
# are Claude Code format (markdown with YAML frontmatter). Codex sub-agents are
# TOML files in ~/.codex/agents/. They do not port, so the Codex branch installs
# none and says so rather than silently skipping them.
#
# ONE CODEX ROOT, DELIBERATELY. Codex reads BOTH ~/.codex/skills and
# ~/.agents/skills, and the two stack into a single 2% description budget. Past
# that budget Codex silently drops ALL skill descriptions, which kills
# auto-activation without any visible error. This installer therefore writes
# ~/.codex/skills ONLY and never touches ~/.agents/skills. Do not "helpfully"
# add the second root.
#
#   Verified 2026-08-06 against an isolated HOME: linking this repo's skills
#   individually yields exactly 12 skills, namespaced forge:*, with
#   no budget warning. Symlinking the repo ROOT as one bundle instead pulls in
#   every SKILL.md under the build, staging, and upstream checkout dirs — 85 skills — and
#   trips the budget warning on a brand new machine. Hence per-skill links.
#
# The forge-intake wizard offers the rest of the adopter kit (handoff, forge-aiops, fix-this,
# rules, templates) for consent-gated adoption — those are NOT auto-symlinked here,
# so the installer never clobbers a same-named skill you already run.
#
# SAFETY: _link()/_unlink() only ever remove or replace a symlink whose target
# resolves INTO this repository. A foreign or real-file target at the same name is
# skipped with a warning, never clobbered. This holds identically for every skill
# root, Claude or Codex. So an adopter running this can never repoint or tear down
# a same-named skill they own, and a setup already linked to a working source can
# never be silently repointed at a frozen cut.

set -euo pipefail

CLAUDE_SKILL_DIR="$HOME/.claude/skills"
CLAUDE_AGENT_DIR="$HOME/.claude/agents"
# Codex honours CODEX_HOME; mirror that so an isolated/test HOME resolves correctly.
CODEX_SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

DRY_RUN=false
DO_UNINSTALL=false
COLD_START=true
TARGET=""           # empty = not specified on the command line

_bad_target() {
    echo "  [ERR] --target must be one of: claude, codex, both (got: ${1:-<empty>})"
    exit 1
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --dry-run) DRY_RUN=true ;;
        --uninstall) DO_UNINSTALL=true ;;
        --cold-start) COLD_START=true ;;
        --no-cold-start) COLD_START=false ;;
        --target)
            shift
            [ "$#" -gt 0 ] || _bad_target ""
            case "$1" in
                claude|codex|both) TARGET="$1" ;;
                *) _bad_target "$1" ;;
            esac
            ;;
        --target=*)
            case "${1#--target=}" in
                claude|codex|both) TARGET="${1#--target=}" ;;
                *) _bad_target "${1#--target=}" ;;
            esac
            ;;
        *) echo "  [WARN] unknown argument: $1 (ignored)" ;;
    esac
    shift
done

# Ask which environment(s) when we have a human and no explicit flag.
_prompt_target() {
    echo "========================================="
    echo "  Forge Installer"
    echo "========================================="
    echo ""
    echo "  Which AI coding environment do you use?"
    echo ""
    echo "    1) Claude Code   -> ~/.claude/skills + ~/.claude/agents"
    echo "    2) Codex         -> ~/.codex/skills   (skills only; see note below)"
    echo "    3) Both"
    echo ""
    echo "  Note: the 19 Forge specialist sub-agents are Claude Code format and"
    echo "  do not exist for Codex. A Codex install is skills-only."
    echo ""
    printf "  Choose [1/2/3] (default 1): "
    local reply=""
    read -r reply || reply=""
    echo ""
    case "$reply" in
        2|codex|Codex|CODEX)  TARGET="codex" ;;
        3|both|Both|BOTH)     TARGET="both" ;;
        1|claude|Claude|"")   TARGET="claude" ;;
        *) echo "  [WARN] unrecognized choice '$reply'; defaulting to Claude Code"
           TARGET="claude" ;;
    esac
}

if [ -z "$TARGET" ]; then
    if [ "$DO_UNINSTALL" = true ]; then
        # Uninstalling with no --target sweeps every root. _unlink only ever
        # removes links that resolve into this repo, so sweeping a root you
        # never installed into is a harmless no-op.
        TARGET="both"
    elif [ -t 0 ]; then
        _prompt_target
    else
        TARGET="claude"
    fi
fi

WANT_CLAUDE=false
WANT_CODEX=false
case "$TARGET" in
    claude) WANT_CLAUDE=true ;;
    codex)  WANT_CODEX=true ;;
    both)   WANT_CLAUDE=true; WANT_CODEX=true ;;
esac

# Return 0 iff $1 is a symlink whose target resolves INTO this repo ($SCRIPT_DIR).
# Root-agnostic by construction: it tests the link TARGET, not the link location,
# so it protects the Codex root exactly as it protects the Claude root.
# Works for dangling links too (readlink returns the target string regardless of
# whether it currently exists), so it also recognizes our own stale links.
_ours() {
    local dst="$1" tgt
    [ -L "$dst" ] || return 1
    tgt="$(readlink "$dst")"
    case "$tgt" in
        "$SCRIPT_DIR"/*|"$SCRIPT_DIR") return 0 ;;
        *) return 1 ;;
    esac
}

# _link / _unlink return 0 only when the link was actually created / removed, and
# 1 when the target was left alone because it is not ours. Callers MUST gate their
# "[OK]" line and their counter on that status: reporting a skip as a success is
# the same lie as clobbering, just quieter — the adopter walks away believing a
# skill is installed when their own same-named one is still in place.
SKIPPED=0

_link() {
    local src="$1" dst="$2"
    if [ "$DRY_RUN" = true ]; then
        if [ -e "$dst" ] || [ -L "$dst" ]; then
            if _ours "$dst"; then
                echo "  [DRY] relink (ours) $dst -> $src"
            elif [ -L "$dst" ]; then
                echo "  [DRY] SKIP foreign symlink $dst -> $(readlink "$dst") (would NOT clobber)"
                SKIPPED=$((SKIPPED + 1))
                return 1
            else
                echo "  [DRY] SKIP non-symlink $dst (would NOT clobber)"
                SKIPPED=$((SKIPPED + 1))
                return 1
            fi
        else
            echo "  [DRY] ln -s $src -> $dst"
        fi
        return 0
    fi
    if [ -L "$dst" ]; then
        if _ours "$dst"; then
            rm "$dst"
        else
            echo "  [WARN] $dst is a foreign symlink (-> $(readlink "$dst")); skipping (not ours)"
            SKIPPED=$((SKIPPED + 1))
            return 1
        fi
    elif [ -e "$dst" ]; then
        echo "  [WARN] $dst exists and is not a symlink; skipping (remove manually if intended)"
        SKIPPED=$((SKIPPED + 1))
        return 1
    fi
    ln -s "$src" "$dst"
}

_unlink() {
    local dst="$1"
    if [ "$DRY_RUN" = true ]; then
        if _ours "$dst"; then
            echo "  [DRY] rm (ours) $dst"
            return 0
        elif [ -L "$dst" ]; then
            echo "  [DRY] SKIP foreign symlink $dst (not ours)"
            SKIPPED=$((SKIPPED + 1))
        fi
        return 1
    fi
    if _ours "$dst"; then
        rm "$dst"
        return 0
    elif [ -L "$dst" ]; then
        echo "  [WARN] $dst is a foreign symlink; skipping (not ours)"
        SKIPPED=$((SKIPPED + 1))
    fi
    return 1
}

# ---------------------------------------------------------------- uninstall --

REMOVED=0

uninstall_skills_from() {
    local root="$1" label="$2"
    [ -d "$root" ] || { echo "  [--] $label: $root does not exist; nothing to remove"; return; }
    echo "  $label: $root"

    if _unlink "$root/forge"; then
        echo "  [OK] removed: forge"
        REMOVED=$((REMOVED + 1))
    fi

    local skill_dir skill_name cs
    for skill_dir in "$SCRIPT_DIR/skills"/forge-*/; do
        [ -d "$skill_dir" ] || continue
        skill_name=$(basename "$skill_dir")
        if _unlink "$root/$skill_name"; then
            echo "  [OK] removed: $skill_name"
            REMOVED=$((REMOVED + 1))
        fi
    done

    # Gated in an `if`, not called bare: _unlink returns 1 for "not ours", and
    # under `set -e` a bare failing call here aborts the whole uninstall on the
    # spot — silently leaving the other root fully installed. Every _link/_unlink
    # call site must sit in a condition context for this reason.
    for cs in forge-intake visual-decision-surface; do
        if _unlink "$root/$cs"; then
            echo "  [OK] removed: $cs"
            REMOVED=$((REMOVED + 1))
        fi
    done
    echo ""
}

uninstall() {
    echo "========================================="
    echo "  Forge Uninstaller (symlink mode)"
    echo "========================================="
    echo ""

    [ "$WANT_CLAUDE" = true ] && uninstall_skills_from "$CLAUDE_SKILL_DIR" "Claude Code"
    [ "$WANT_CODEX" = true ]  && uninstall_skills_from "$CODEX_SKILL_DIR"  "Codex"

    if [ "$WANT_CLAUDE" = true ] && [ -d "$CLAUDE_AGENT_DIR" ]; then
        local agent_file agent_name
        for agent_file in "$SCRIPT_DIR/agents"/forge-*.md; do
            [ -f "$agent_file" ] || continue
            agent_name=$(basename "$agent_file")
            if _unlink "$CLAUDE_AGENT_DIR/$agent_name"; then
                echo "  [OK] removed: agent $agent_name"
                REMOVED=$((REMOVED + 1))
            fi
        done
        echo ""
    fi

    # Folders this installer may have made. rmdir only ever removes an empty one.
    if [ "$DRY_RUN" = false ]; then
        if [ "$WANT_CLAUDE" = true ]; then rmdir "$CLAUDE_AGENT_DIR" "$CLAUDE_SKILL_DIR" "$HOME/.claude" 2>/dev/null || true; fi
        if [ "$WANT_CODEX" = true ]; then rmdir "$CODEX_SKILL_DIR" "$(dirname "$CODEX_SKILL_DIR")" 2>/dev/null || true; fi
    fi

    echo "  Removed $REMOVED Forge symlink(s)."
    [ "$SKIPPED" -gt 0 ] && echo "  Left $SKIPPED foreign entr(y/ies) untouched (not ours)."
    echo "  Repository source remains at $SCRIPT_DIR"
    echo ""
}

# ------------------------------------------------------------------ install --

INSTALLED_SKILLS=0
INSTALLED_COLDSTART=0
INSTALLED_AGENTS=0

install_skills_into() {
    local root="$1" label="$2"
    echo "  $label: $root"
    [ "$DRY_RUN" = true ] || mkdir -p "$root"

    if _link "$SCRIPT_DIR/forge" "$root/forge"; then
        echo "  [OK] forge (orchestrator)"
    fi

    local skill_dir skill_name cs cs_dir
    for skill_dir in "$SCRIPT_DIR/skills"/forge-*/; do
        [ -d "$skill_dir" ] || continue
        skill_name=$(basename "$skill_dir")
        if _link "$skill_dir" "$root/$skill_name"; then
            echo "  [OK] $skill_name"
            INSTALLED_SKILLS=$((INSTALLED_SKILLS + 1))
        fi
    done

    # Cold-start wizard skills (forge-intake + its visual decision surface). The
    # wizard offers the rest of the kit for consent-gated adoption; not auto-linked.
    if [ "$COLD_START" = true ] && [ -d "$SCRIPT_DIR/cold-start/skills" ]; then
        for cs in forge-intake visual-decision-surface; do
            cs_dir="$SCRIPT_DIR/cold-start/skills/$cs"
            [ -d "$cs_dir" ] || continue
            if _link "$cs_dir" "$root/$cs"; then
                echo "  [OK] cold-start skill: $cs"
                INSTALLED_COLDSTART=$((INSTALLED_COLDSTART + 1))
            fi
        done
    fi
    echo ""
}

install() {
    echo "========================================="
    echo "  Forge Installer (symlink mode)"
    echo "========================================="
    echo "  Target: $TARGET"
    [ "$DRY_RUN" = true ] && echo "  [DRY RUN: no changes will be made]"
    echo ""

    if [ ! -d "$SCRIPT_DIR/forge" ]; then
        echo "  [ERR] forge/ orchestrator directory not found at $SCRIPT_DIR"
        exit 1
    fi

    [ "$WANT_CLAUDE" = true ] && install_skills_into "$CLAUDE_SKILL_DIR" "Claude Code skills"
    [ "$WANT_CODEX" = true ]  && install_skills_into "$CODEX_SKILL_DIR"  "Codex skills"

    # Specialist agents — Claude Code only (uniform forge- prefix, single pass).
    local agent_file agent_name agent_count
    if [ "$WANT_CLAUDE" = true ] && [ -d "$SCRIPT_DIR/agents" ]; then
        echo "  Claude Code agents: $CLAUDE_AGENT_DIR"
        [ "$DRY_RUN" = true ] || mkdir -p "$CLAUDE_AGENT_DIR"
        for agent_file in "$SCRIPT_DIR/agents"/forge-*.md; do
            [ -f "$agent_file" ] || continue
            agent_name=$(basename "$agent_file")
            if _link "$agent_file" "$CLAUDE_AGENT_DIR/$agent_name"; then
                echo "  [OK] agent: $agent_name"
                INSTALLED_AGENTS=$((INSTALLED_AGENTS + 1))
            fi
        done
        echo ""
    fi

    if [ "$WANT_CODEX" = true ]; then
        agent_count=0
        for agent_file in "$SCRIPT_DIR/agents"/*.md; do
            [ -f "$agent_file" ] && agent_count=$((agent_count + 1))
        done
        echo "  [NOTE] Codex install is skills-only, on purpose."
        echo "         The $agent_count Forge specialist sub-agents are Claude Code"
        echo "         format (.md); Codex sub-agents are .toml in ~/.codex/agents/."
        echo "         They do not port, so none were installed for Codex."
        if [ "$WANT_CLAUDE" = false ]; then
            echo "         Everything else (the orchestrator, all verb sub-skills, and the"
            echo "         cold-start wizard) is installed and works."
        fi
        echo ""
    fi

    if [ "$DRY_RUN" = true ]; then
        echo "  [DRY RUN complete: no symlinks created]"
    else
        echo "  Verifying..."
        verify_ok=true
        if [ "$WANT_CLAUDE" = true ]; then
            if _ours "$CLAUDE_SKILL_DIR/forge" && [ -d "$CLAUDE_SKILL_DIR/forge" ]; then
                echo "  [OK] Claude Code: symlinks valid."
            elif [ -e "$CLAUDE_SKILL_DIR/forge" ]; then
                echo "  [SKIPPED] Claude Code: you already have a different 'forge', so this one was not linked."
                verify_ok=false
            else
                echo "  [ERR] Claude Code: forge orchestrator symlink broken"
                verify_ok=false
            fi
        fi
        if [ "$WANT_CODEX" = true ]; then
            if _ours "$CODEX_SKILL_DIR/forge" && [ -d "$CODEX_SKILL_DIR/forge" ]; then
                echo "  [OK] Codex: symlinks valid."
            elif [ -e "$CODEX_SKILL_DIR/forge" ]; then
                echo "  [SKIPPED] Codex: you already have a different 'forge', so this one was not linked."
                verify_ok=false
            else
                echo "  [ERR] Codex: forge orchestrator symlink broken"
                verify_ok=false
            fi
        fi
        [ "$verify_ok" = true ] || echo "  [WARN] see the skipped-link warnings above; nothing of yours was clobbered."
    fi

    echo ""
    echo "========================================="
    echo "  Installation Complete"
    echo "========================================="
    echo "  Linked: $INSTALLED_SKILLS sub-skill(s), $INSTALLED_AGENTS agent(s)"
    [ "$COLD_START" = true ] && echo "  Cold-start:   $INSTALLED_COLDSTART wizard skill(s)"
    if [ "$SKIPPED" -gt 0 ]; then
        echo ""
        echo "  [!] $SKIPPED name(s) already in use by something that is not ours and were"
        echo "      LEFT ALONE; see the [WARN] lines above. Those Forge skills are NOT"
        echo "      installed. Nothing of yours was modified or removed."
    fi
    echo ""
    echo "  Build a component (start here):"
    echo "    /forge triage <intent>    Phase-0 6-bucket Harness-Advisor: which layer?"
    echo "    /forge                    Interactive wizard (runs triage first)"
    echo "    /forge plan <domain>      Design a new harness component"
    echo "    /forge build              Scaffold any layer (--layer hook|rule|skill|agent|mcp|memory)"
    echo "    /forge review <path>      Audit any harness component"
    echo "    /forge eval <path>        Run the eval pipeline"
    echo ""
    echo "  Setting up a whole harness on a fresh machine?"
    echo "    /forge-intake             Say \"merge Forge into my setup\": safety copy, audit,"
    echo "                              recommend, and adopt only what you approve"
    echo ""
    if [ "$WANT_CODEX" = true ]; then
        echo "  In Codex the skills are namespaced by the plugin, e.g."
        echo "    forge:forge, forge:forge-triage"
        echo ""
    fi
    echo "  Uninstall: bash install.sh --uninstall          (sweeps every root)"
    echo "             bash install.sh --uninstall --target codex"
    echo ""
}

if [ "$DO_UNINSTALL" = true ]; then
    uninstall
else
    install
fi
