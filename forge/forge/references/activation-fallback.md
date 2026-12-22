---
release: core
---
# Activation Fallback Pattern

Pattern for skills that need reliable activation when the standard description-matching
approach produces false negatives. Derived from the ChrisWiles/claude-code-showcase
(MIT) UserPromptSubmit hook pattern, adapted as a template-output pattern for Forge.

**Important:** This pattern is NOT part of Forge's own runtime. It is a pattern
that Forge can generate INTO skills it builds — a template section and optional
hook snippet for the generated skill to include.

---

## When to Use This Pattern

Standard description matching works well for 80%+ of skills. Add the activation-fallback
pattern when:

1. **Activation miss rate is observed** — user tries the skill, it doesn't fire
2. **Domain has many near-synonyms** — "analyze" vs "review" vs "audit" vs "check"
3. **Trigger phrases are ambiguous** — the skill competes with built-in Claude behavior
4. **Skill is Tier 3–4 with high-value workflows** — false negatives are expensive

Do NOT use this pattern for simple Tier 1 skills — the overhead is not worth it.

---

## The Pattern

The activation-fallback pattern uses a `UserPromptSubmit` hook to run a lightweight
scoring function before each user message. If the score exceeds a threshold, the hook
prepends the skill's activation context to the message.

### Hook Snippet (for generated skills)

Include this section in the generated skill's `SKILL.md` when the pattern is requested:

```yaml
hooks:
  - event: UserPromptSubmit
    script: |
      #!/bin/bash
      # Activation fallback scorer for [skill-name]
      # Prepends activation context if intent score exceeds threshold
      SCORE=0
      MSG="${USER_PROMPT_TEXT,,}"  # lowercase

      # Primary triggers (weight: 2)
      for kw in [PRIMARY_KEYWORDS]; do
        [[ "$MSG" == *"$kw"* ]] && SCORE=$((SCORE + 2))
      done

      # Secondary triggers (weight: 1)
      for kw in [SECONDARY_KEYWORDS]; do
        [[ "$MSG" == *"$kw"* ]] && SCORE=$((SCORE + 1))
      done

      # Emit activation context if score >= threshold
      if [ "$SCORE" -ge [THRESHOLD] ]; then
        echo "PREPEND:[skill-name] skill is active. Follow [skill-name] instructions."
      fi
```

**Placeholders to fill during skill generation:**
- `[skill-name]` — the skill's kebab-case name
- `[PRIMARY_KEYWORDS]` — space-separated list, e.g., `"audit" "review" "check"`
- `[SECONDARY_KEYWORDS]` — broader terms, e.g., `"analyze" "assess" "evaluate"`
- `[THRESHOLD]` — integer score (typically 2–4 depending on keyword specificity)

### Scoring Calibration

| Keyword specificity | Primary weight | Secondary weight | Threshold |
|---|---|---|---|
| Highly specific domain terms | 3 | 1 | 3 |
| Moderately specific | 2 | 1 | 2 |
| Generic with context signals | 2 | 1 | 4 |

**Testing the score:** Before shipping, run the hook script manually against 10 should-trigger
and 10 should-not-trigger phrases. Adjust weights/threshold until precision ≥ 90%.

---

## Template Section (for workflow.md and ecosystem.md templates)

When generating a Tier 2+ skill that requests the activation-fallback pattern, append
this section to the generated `SKILL.md`:

```markdown
## Activation Fallback Hook

> **Include this section only if activation miss rate is observed or the skill domain
> has high synonym density.**

This skill includes a `UserPromptSubmit` hook that scores incoming messages against
the skill's keyword set. If the score exceeds the threshold, the hook prepends an
activation context signal to help the skill activate reliably.

**To enable:** Add the hook snippet from `references/activation-fallback.md` to
this skill's frontmatter `hooks:` section. Fill in the keyword placeholders based
on the trigger phrases in the description.

**To tune:** Run the hook script against test phrases using:
```bash
USER_PROMPT_TEXT="[test phrase]" bash .claude/hooks/[skill-name]-fallback.sh
```

**Deactivate** by removing the `hooks:` entry. The skill will rely purely on
description matching without the fallback.
```

---

## Claude.ai Variant Behavior

The hook approach is Claude Code-only (hooks require filesystem). For Claude.ai variants:
- Strip the `hooks:` frontmatter block during `export_variant.py`
- Document in the variant's comment block: "Activation fallback hook stripped (Claude.ai has no hooks)"
- The Claude.ai variant relies on description matching only — ensure trigger phrases
  are comprehensive to compensate

---

## Integration with Forge Build

When `forge-build` detects the user wants the activation-fallback pattern:

1. Ask: "What's the primary action verb your users will use?" (e.g., "audit", "convert")
2. Ask: "What secondary terms should also catch it?" (e.g., "check", "review", "analyze")
3. Generate the hook snippet with filled placeholders
4. Add it to the skill's frontmatter
5. Include the `## Activation Fallback Hook` section in SKILL.md body
6. Add to the validation checklist: test hook against 10 positive and 10 negative phrases

This is requested with `--activation-fallback` at build time or by including
"activation fallback" in the build description.

---

## Security Note

The hook script only reads `$USER_PROMPT_TEXT` and writes to stdout. It does not:
- Execute user-controlled input as code
- Write to files
- Make network requests
- Access environment variables beyond `USER_PROMPT_TEXT`

The `security_scan.py` MEDIUM flag for `--no-verify` does NOT apply here — this pattern
uses no verification-bypass flags. If the scanner flags the hook snippet itself, document
the false-positive in a `## Security Notes` section per `references/security-scan.md`.
