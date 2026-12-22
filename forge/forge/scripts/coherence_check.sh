#!/usr/bin/env bash
# release: core
# coherence_check.sh — the cold-clone coherence gate for Forge.
#
# Parity with the source tree is the WRONG invariant (a faithful copy reproduces
# every unfinished thing). The right invariant is COLD-CLONE COHERENCE: run this
# against the cut (or a clean clone) ALONE and assert the properties a stranger
# depends on. This is the acceptance gate for any structural change and the
# pre-publish gate before a push (STRUCTURE.md section 5).
#
# Usage:
#   bash coherence_check.sh [TARGET_DIR]
#     TARGET_DIR defaults to the repository root two levels above this script
#     (so a shipped clone can run `bash forge/scripts/coherence_check.sh`).
#
# Exit 0 iff all six assertions pass (A1-A6). Non-zero (= number of failed
# assertions) otherwise. Designed to FAIL on the pre-migration tree and PASS on the migrated
# cut — that asymmetry is the point.
#
# A6 (documented counts == on-disk counts) is modeled on the inventory drift guard
# in Orchestra-Research/AI-Research-SKILLs@773a529 scripts/check-inventory.sh (MIT),
# paraphrased, not copied. It exists because the counts drifted twice in one week
# (2026-10-15: README said 18 agents, disk had 19; AGENTS.md said 10 verbs, disk 11).
#
# Self-reference: this file and STRUCTURE.md are the only legitimate homes for the
# literal dead-brand tokens (this file greps FOR them; STRUCTURE.md must avoid the
# literals in its rule prose so only this file self-excludes — see A1).

set -uo pipefail

# ─── Resolve target ───
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_TARGET="$(cd "$SCRIPT_DIR/../.." && pwd)"   # scripts/ -> orchestrator/ -> repo root
TARGET="${1:-$DEFAULT_TARGET}"

if [ ! -d "$TARGET" ]; then
  echo "FATAL: target dir not found: $TARGET" >&2
  exit 99
fi
TARGET="$(cd "$TARGET" && pwd)"

# Dead-brand tokens, assembled so the literals are still greppable but documented.
DEAD_BRAND_A="harness""lab"
DEAD_BRAND_B="skill""lab"
DEAD_BRAND_RE="${DEAD_BRAND_A}|${DEAD_BRAND_B}"

# A1 self-exclusions: only files that must legitimately NAME the forbidden tokens.
#   coherence_check.sh — implements the rule (greps for them).
# STRUCTURE.md is expected to phrase its rule WITHOUT the literals (so it is NOT
# excluded); if it still carries them, A1 will (correctly) flag it.
A1_EXCLUDE_BASENAMES=("coherence_check.sh")

# Build-only fossils excluded from the cut + the source project-folder path. A
# shipped doc must not reference any of these (it would point a stranger at a path
# that is not in their clone). NOTE: `staging/` and `_workspace/` are intentionally
# NOT listed — they are tool-created working dirs (the builder writes scaffolds to
# `staging/<layer>/`; the handoff skill writes to `_workspace/`), like `dist/` in a
# normal repo: referenced before they exist, not a broken link.
# NOTE: tokens are ERE regexes (A4 greps with -E). The upstream-eval token uses a
# negative prefix so it matches the build-only dir `upstream-eval/` but NOT the
# legitimate shipped skill dir `forge-upstream-eval/`.
ABSENT_PATH_TOKENS=(
  "projects/${DEAD_BRAND_A}"   # source project-folder path (absent in a standalone clone)
  "(^|[^-])upstream-eval/"
  "iteration-logs/"
  "dist/${DEAD_BRAND_A}-public"
  "dist/forge-public"
  "_UPSTREAM\.md"   # old filename (renamed to UPSTREAM.md); any ref is dangling
)

# Allowed top-level non-dot directories (STRUCTURE.md section 2).
ALLOWED_TOP_DIRS=("forge" "skills" "agents" "cold-start" "examples")

PASS_MARK="PASS"
FAIL_MARK="FAIL"
FAILURES=0
TOTAL_ASSERTIONS=6

hr() { printf '%s\n' "------------------------------------------------------------"; }
section() { printf '\n%s\n%s\n' "$1" "------------------------------------------------------------"; }

echo "============================================================"
echo "  Forge — cold-clone coherence gate"
echo "  target: $TARGET"
echo "============================================================"

# Compose the find/grep prune for .git
GIT_PRUNE=( -path "$TARGET/.git" -prune -o )

# ─────────────────────────────────────────────────────────────
# A1. Zero dead-brand strings.
# ─────────────────────────────────────────────────────────────
section "A1  Zero dead-brand strings (no ${DEAD_BRAND_A} / ${DEAD_BRAND_B})"
a1_hits=""
# Iterate text files; skip .git and the self-exclusion basenames.
while IFS= read -r f; do
  base="$(basename "$f")"
  skip=0
  for ex in "${A1_EXCLUDE_BASENAMES[@]}"; do
    [ "$base" = "$ex" ] && skip=1 && break
  done
  [ "$skip" -eq 1 ] && continue
  if grep -Iiq -E "$DEAD_BRAND_RE" "$f" 2>/dev/null; then
    n=$(grep -Iio -E "$DEAD_BRAND_RE" "$f" 2>/dev/null | wc -l | tr -d ' ')
    a1_hits+="  $f  (${n})"$'\n'
  fi
done < <(find "$TARGET" "${GIT_PRUNE[@]}" -type f -print 2>/dev/null)

if [ -n "$a1_hits" ]; then
  nfiles=$(printf '%s' "$a1_hits" | grep -c .)
  echo "$FAIL_MARK — $nfiles file(s) still contain dead-brand tokens:"
  printf '%s' "$a1_hits" | head -40
  [ "$nfiles" -gt 40 ] && echo "  ... (${nfiles} total)"
  echo "  (self-excluded: ${A1_EXCLUDE_BASENAMES[*]})"
  FAILURES=$((FAILURES + 1))
else
  echo "$PASS_MARK — no dead-brand tokens (self-excluded: ${A1_EXCLUDE_BASENAMES[*]})"
fi

# ─────────────────────────────────────────────────────────────
# A2. Every shipped SKILL.md has an install path.
#   Allowed homes: forge/SKILL.md (orchestrator), skills/forge-*/ (verb),
#   cold-start/skills/*/ (adopter kit), examples/*/ (fixture).
# ─────────────────────────────────────────────────────────────
section "A2  Every shipped SKILL.md has an install path"
a2_orphans=""
while IFS= read -r sk; do
  rel="${sk#$TARGET/}"
  case "$rel" in
    forge/SKILL.md) ;;
    skills/forge-*/SKILL.md) ;;
    cold-start/skills/*/SKILL.md) ;;
    examples/*/SKILL.md) ;;
    *) a2_orphans+="  $rel"$'\n' ;;
  esac
done < <(find "$TARGET" "${GIT_PRUNE[@]}" -name SKILL.md -print 2>/dev/null)

if [ -n "$a2_orphans" ]; then
  echo "$FAIL_MARK — SKILL.md without a recognized install path (orphan):"
  printf '%s' "$a2_orphans"
  FAILURES=$((FAILURES + 1))
else
  echo "$PASS_MARK — every SKILL.md sits in an installable/adoptable/example location"
fi

# ─────────────────────────────────────────────────────────────
# A3. Every install.sh promise resolves.
#   - the orchestrator dir install.sh links exists
#   - each cold-start dir the wizard loop names exists
#   - the verb-skill and agent globs match >= 1
# ─────────────────────────────────────────────────────────────
section "A3  Every install.sh promise resolves"
INSTALL="$TARGET/install.sh"
a3_fail=0
if [ ! -f "$INSTALL" ]; then
  echo "$FAIL_MARK — install.sh not found at target root"
  a3_fail=1
else
  # Orchestrator: expect forge/ to exist (post-migration name).
  if [ -d "$TARGET/forge" ]; then
    echo "  ok: orchestrator dir forge/ exists"
  else
    echo "  miss: orchestrator dir forge/ absent"
    a3_fail=1
  fi

  # Cold-start wizard auto-link list: parse `for cs in <names>; do` and the
  # cold-start base path install.sh uses, then assert each named dir exists.
  cs_line="$(grep -E 'for cs in ' "$INSTALL" | head -1)"
  cs_names="$(printf '%s' "$cs_line" | sed -E 's/.*for cs in //; s/;.*//')"
  # Determine the base install.sh uses for cold-start skills.
  if grep -q 'cold-start/skills/\$cs' "$INSTALL"; then
    cs_base="cold-start/skills"
  else
    cs_base="cold-start"
  fi
  if [ -n "$cs_names" ]; then
    for cs in $cs_names; do
      if [ -d "$TARGET/$cs_base/$cs" ]; then
        echo "  ok: wizard auto-link $cs_base/$cs exists"
      else
        echo "  miss: install.sh promises $cs_base/$cs but it is absent"
        a3_fail=1
      fi
    done
  else
    echo "  warn: could not parse cold-start wizard loop from install.sh"
  fi

  # Verb-skill glob and agent glob must match >= 1.
  nverb=$(find "$TARGET/skills" -maxdepth 1 -type d -name 'forge-*' 2>/dev/null | wc -l | tr -d ' ')
  nagent=$(find "$TARGET/agents" -maxdepth 1 -type f -name 'forge-*.md' 2>/dev/null | wc -l | tr -d ' ')
  if [ "${nverb:-0}" -ge 1 ]; then echo "  ok: skills/forge-*/ matches $nverb"; else echo "  miss: no skills/forge-*/"; a3_fail=1; fi
  if [ "${nagent:-0}" -ge 1 ]; then echo "  ok: agents/forge-*.md matches $nagent"; else echo "  miss: no agents/forge-*.md"; a3_fail=1; fi
fi

if [ "$a3_fail" -eq 1 ]; then
  echo "$FAIL_MARK — at least one install.sh promise does not resolve"
  FAILURES=$((FAILURES + 1))
else
  echo "$PASS_MARK — install.sh promises resolve"
fi

# ─────────────────────────────────────────────────────────────
# A4. No shipped doc references an absent path.
#   (excluded build-only dirs + the source project-folder path)
# ─────────────────────────────────────────────────────────────
section "A4  No doc references an absent path"
a4_hits=""
for tok in "${ABSENT_PATH_TOKENS[@]}"; do
  while IFS= read -r f; do
    base="$(basename "$f")"
    # The gate documents these tokens, and STRUCTURE.md's job is to document the
    # build-only dirs that are excluded from the cut. Both legitimately name them.
    [ "$base" = "coherence_check.sh" ] && continue
    [ "$base" = "STRUCTURE.md" ] && continue
    a4_hits+="  ${f#$TARGET/}  →  refs '$tok'"$'\n'
  done < <(grep -rIlE -- "$tok" "$TARGET" --exclude-dir=.git 2>/dev/null)
done

# A4b: any file of ours that a shipped file names must be in the cut, whatever its type (script, reference, schema,
# template). MAY_BE_ABSENT lists the few that a command reads only "if it exists": a maintainer's own local files.
MAY_BE_ABSENT=(
  "forge/assets/local-setup.txt"
  "forge/references/decision-graduation/estate-overlay.md"
  "forge/references/loop-design/estate-overlay.md"
  "forge/references/patterns-estate-overlay.md"
)
while IFS= read -r ref; do
  [ -z "$ref" ] && continue
  { [ -e "$TARGET/$ref" ] || [ -e "$TARGET/cold-start/$ref" ]; } && continue      # pages in cold-start/ name their own neighbours
  for ok in "${MAY_BE_ABSENT[@]}"; do [ "$ref" = "$ok" ] && continue 2; done
  a4_hits+="  (names a missing file) $ref"$'\n'
done < <(grep -rhoE '(forge/(scripts|references|assets)|skills/forge-[a-z-]+)/[A-Za-z0-9_./-]*[A-Za-z0-9_-]\.[A-Za-z0-9]+' "$TARGET" --exclude-dir=.git 2>/dev/null | sort -u)

if [ -n "$a4_hits" ]; then
  nh=$(printf '%s' "$a4_hits" | grep -c .)
  echo "$FAIL_MARK — $nh reference(s) to absent/excluded paths:"
  printf '%s' "$a4_hits" | head -40
  [ "$nh" -gt 40 ] && echo "  ... (${nh} total)"
  FAILURES=$((FAILURES + 1))
else
  echo "$PASS_MARK — no references to excluded build-only or source-only paths"
fi

# ─────────────────────────────────────────────────────────────
# A5. Layout matches STRUCTURE.md section 2.
# ─────────────────────────────────────────────────────────────
section "A5  Top-level layout matches STRUCTURE.md section 2"
a5_fail=0
# Gather actual top-level non-dot dirs.
actual_dirs=()
while IFS= read -r d; do
  actual_dirs+=("$(basename "$d")")
done < <(find "$TARGET" -maxdepth 1 -mindepth 1 -type d ! -name '.*' 2>/dev/null | sort)

# Unexpected dirs?
for d in "${actual_dirs[@]}"; do
  ok=0
  for a in "${ALLOWED_TOP_DIRS[@]}"; do [ "$d" = "$a" ] && ok=1 && break; done
  if [ "$ok" -eq 0 ]; then
    echo "  unexpected top-level dir: $d/"
    a5_fail=1
  fi
done
# Missing required dirs? (forge, skills, agents, cold-start required; examples required)
for a in "${ALLOWED_TOP_DIRS[@]}"; do
  if [ ! -d "$TARGET/$a" ]; then
    echo "  missing required top-level dir: $a/"
    a5_fail=1
  fi
done

if [ "$a5_fail" -eq 1 ]; then
  echo "$FAIL_MARK — layout diverges from STRUCTURE.md section 2"
  echo "  expected exactly: ${ALLOWED_TOP_DIRS[*]}"
  echo "  found: ${actual_dirs[*]}"
  FAILURES=$((FAILURES + 1))
else
  echo "$PASS_MARK — top-level dirs == ${ALLOWED_TOP_DIRS[*]}"
fi

# ─────────────────────────────────────────────────────────────
# A6. Documented counts and listings match the disk.
#   Source of truth = the files on disk: verb sub-skills are skills/forge-*/
#   dirs, specialist agents are agents/*.md. Every doc line that states one of
#   those counts must say the disk number, and STRUCTURE.md (the layout source of
#   truth) must name every verb and every agent. A claim whose file or wording is
#   gone is reported as "not found" and skipped, so a rephrase never blocks the
#   gate; but a count with ZERO claims checked fails, so the guard cannot go
#   silently blind.
# ─────────────────────────────────────────────────────────────
section "A6  Documented counts match the disk"
a6_fail=0
n_verbs=$(find "$TARGET/skills" -mindepth 1 -maxdepth 1 -type d -name 'forge-*' 2>/dev/null | wc -l | tr -d ' ')
n_agents=$(find "$TARGET/agents" -mindepth 1 -maxdepth 1 -type f -name '*.md' 2>/dev/null | wc -l | tr -d ' ')
echo "  disk: ${n_verbs} verb sub-skills (skills/forge-*/), ${n_agents} agents (agents/*.md)"
checked_verbs=0
checked_agents=0

# claim_count <kind> <relative file> <ERE locating the claim>
#   Takes the first line matching the ERE and reads the first number in it.
claim_count() {
  local kind="$1" rel="$2" re="$3" file="$TARGET/$2" want stated
  if [ "$kind" = verbs ]; then want="$n_verbs"; else want="$n_agents"; fi
  if [ ! -f "$file" ]; then echo "  skip: $rel not found ($kind claim)"; return; fi
  stated=$(grep -oiE -- "$re" "$file" | head -1 | grep -oE '[0-9]+' | head -1)
  if [ -z "$stated" ]; then echo "  skip: $kind claim not found in $rel (wording changed?)"; return; fi
  if [ "$kind" = verbs ]; then checked_verbs=$((checked_verbs + 1)); else checked_agents=$((checked_agents + 1)); fi
  if [ "$stated" = "$want" ]; then
    echo "  ok:   $rel says $stated $kind"
  else
    echo "  DRIFT: $rel says $stated $kind, disk has $want"
    a6_fail=1
  fi
}

claim_count verbs  "STRUCTURE.md"    'the [0-9]+ verb sub-skills'
claim_count verbs  "AGENTS.md"       'The [0-9]+ verb sub-skills'
claim_count verbs  "forge/SKILL.md"  'orchestrates [0-9]+ specialized sub-skills'
claim_count agents "STRUCTURE.md"    '[0-9]+ specialist sub-agents'
claim_count agents "AGENTS.md"       'agents/ +[0-9]+ specialists'
claim_count agents "README.md"       '# [0-9]+ specialists'

if [ "$checked_verbs" -eq 0 ] || [ "$checked_agents" -eq 0 ]; then
  echo "  BLIND: no claim checked for $( [ "$checked_verbs" -eq 0 ] && echo verbs ) $( [ "$checked_agents" -eq 0 ] && echo agents ) (update the claim patterns in A6)"
  a6_fail=1
fi

# Listing check: STRUCTURE.md must name every verb dir and every agent file.
if [ -f "$TARGET/STRUCTURE.md" ]; then
  while IFS= read -r d; do
    name="$(basename "$d")"
    grep -qF -- "$name/" "$TARGET/STRUCTURE.md" || { echo "  UNLISTED: STRUCTURE.md does not name verb $name/"; a6_fail=1; }
  done < <(find "$TARGET/skills" -mindepth 1 -maxdepth 1 -type d -name 'forge-*' 2>/dev/null | sort)
  while IFS= read -r f; do
    name="$(basename "$f")"
    grep -qF -- "$name" "$TARGET/STRUCTURE.md" || { echo "  UNLISTED: STRUCTURE.md does not name agent $name"; a6_fail=1; }
  done < <(find "$TARGET/agents" -mindepth 1 -maxdepth 1 -type f -name '*.md' 2>/dev/null | sort)
fi

if [ "$a6_fail" -eq 1 ]; then
  echo "$FAIL_MARK — documented inventory drifted from the disk (fix the docs, or the disk if a file is missing)"
  FAILURES=$((FAILURES + 1))
else
  echo "$PASS_MARK — documented counts and STRUCTURE.md listings match the disk"
fi

# ─── Verdict ───
echo ""
echo "============================================================"
if [ "$FAILURES" -eq 0 ]; then
  echo "  COHERENCE GATE: PASS (${TOTAL_ASSERTIONS}/${TOTAL_ASSERTIONS} assertions)"
  echo "============================================================"
  exit 0
else
  echo "  COHERENCE GATE: FAIL ($FAILURES/${TOTAL_ASSERTIONS} assertions failed)"
  echo "============================================================"
  exit "$FAILURES"
fi
