---
release: core
---
# Forge without Python

Forge's instructions call small scripts for its checks. When this computer cannot run them, do the same check yourself with Read, Grep, Glob, Write and Edit, using the section below that matches the script name.

Read the rules at the top once, then only the section you need. If a section and the script ever disagree, the script wins: open it with Read as plain text.

**Contents**

- Rules first: Is Python really here? · How to report · Counting without Python
- Triage: `ecosystem_index.py` · `triage_intent.py`
- Build: `init_component.py` · `spec_trace.py` · `instrument_skill.py`
- Review: `validate_component.py` · `security_scan.py` · `staleness_check.py` · `skill_hygiene.py` · `guardrail_regression.py` · `meta_skill_gate.py` · `panel_review.py`
- Evolve and eval: `generate_eval_set.py` · `optimize_description.py` · `eval_lint.py` · `reassessment_check.py` · `decision_graduation.py`
- Benchmark: `aggregate_benchmark.py`
- Convert and publish: `convert_skill.py` · `export_variant.py` · `package_component.py` · `deploy_hook.sh` · `install.sh`
- Track: `track_run.py` · `evaluate_gate.py` · `emit_signal.py`
- Skip it and say so

## Is Python really here?
1. If a rule already loaded says Forge works without Python on this computer, go straight to the by-hand version. Do not probe.
2. **Mac.** Run `xcode-select -p` first. If it fails, `/usr/bin/python3` and `/usr/bin/git` are fakes that open an install pop-up: never run them. Then `which -a python3` (it only looks, it runs nothing). A path outside `/usr/bin`, such as `/opt/homebrew/bin/python3`, is real: call it by its full path.
3. **Windows.** Run `Get-Command python3, python, py -All -ErrorAction SilentlyContinue | Select-Object Source`. Ignore every path containing `WindowsApps`: those open the Microsoft Store. Any other path is real.
4. Nothing real found: use this file for the rest of the chat. Never ask the person to install anything.

Some scripts fail even with real Python. Treat an error as "no Python" for that script only:

- `ecosystem_index.py` needs Python 3.13 or newer. If it fails, `triage_intent.py` sees an empty list and wrongly says CREATE, so do both by hand.
- `decision_graduation.py` needs PyYAML for a YAML manifest.
- `track_run.py` and `emit_signal.py` cannot write on Windows.

## How to report
- Say it once, in one plain line: "I checked this by reading the files, not with an automatic script."
- Never say or imply that a script ran. Never show script names, exit codes or raw JSON to a non-technical person: give the result and what to do next.
- Use the field names and verdict words below when another Forge step reads the result. Write a JSON file only where a section says so, and add `"method": "by-hand"` to it. Never add that field to a `.jsonl` log.
- A check you did not finish is "not checked", never "passed".

## Counting without Python
These are part of the computer and safe to run. If a count is far from the limit, an estimate is fine; say "about".
| Need | Mac | Windows (PowerShell) |
|---|---|---|
| Lines | `wc -l < "FILE"` | `(Get-Content "FILE").Count` |
| Characters | `wc -m < "FILE"` | `(Get-Content "FILE" -Raw).Length` |
| Today | `date +%F` | `Get-Date -Format yyyy-MM-dd` |
| 180 days ago | `date -v-180d +%F` | `(Get-Date).AddDays(-180).ToString("yyyy-MM-dd")` |
| Time stamp (UTC) | `date -u +%Y-%m-%dT%H:%M:%SZ` | `(Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")` |

Token estimate = characters divided by 4, rounded down. **Body** means everything after the second `---` line of the file. ISO dates compare as text: the smaller one is older.

## Triage
### `ecosystem_index.py`: what is already installed?
1. List, following linked folders (use `ls` or `Get-ChildItem` as well as Glob, which can miss links): `~/.claude/skills/*/SKILL.md`, Forge's own `skills/*/SKILL.md`, `~/.claude/agents/*.md`, `~/.claude/hooks/*.js`, `~/.claude/rules/**/*.md`, and `~/.claude/rules-conditional/*.md` if that folder exists. Also read the hooks in `~/.claude/settings.json`.
2. Leave out any `archive` folder and skills whose folder starts with `anthropic-`, `vercel-` or `superpowers-`.
3. For each, note name, description, tags, trigger phrases and path. A skill with no name or no description is not counted.

Trigger phrases for a skill: the quoted phrase right after "Use when user says" (also asks, wants, types), and quoted phrases or bullets under a `## Triggers` heading. For an agent it is the name. For a rule it is its `trigger:` line, or the first six bullets under "When this rule applies". No file needs saving: use the list in this chat.

### `triage_intent.py`: does something already cover this?
1. **Intent words.** Lowercase the request. Keep distinct words of 3 or more letters. Drop: add, and, are, been, build, but, can, create, existing, for, from, help, how, make, need, new, skill, skills, that, the, their, they, this, use, using, want, was, were, what, when, which, with, you, your.
2. Fewer than 2 words left: `CLARIFY`. Stop and ask what triggers it and what it should produce.
3. Grep the descriptions for the intent words to get a shortlist, then score each one. Clean the other text the same way. `I` = number of intent words.

| Part | How | Most it can add |
|---|---|---|
| Description | `D` = intent words also in the description. `min(1, 2 x D / I) x 50` | 50 |
| Trigger | best single trigger phrase: shared words / all distinct words in either. `x 35` | 35 |
| Tags | intent words also in the tags / `I`. `x 15` | 15 |

4. Decide on the top score: 80 or more is `USE_EXISTING`. 50 to 79.9 is `COMPOSE` when it is under 70 and two or more items score 50+, otherwise `IMPROVE`. Under 50 is `CREATE`.
5. Word scores miss synonyms. Read the full descriptions of the top three. If one plainly does the same job in other words, name it in the reason and ask the person before building.

**Result:** `decision`, `confidence` (top score), `top_match` (name, description, score, path), `all_matches` (up to 5 at 50+), `reasoning`. If you could not list the installed items, say "existing coverage not checked"; do not say CREATE because the list was empty.

## Build
### `init_component.py`: make the starting files
**Name rules (also used in review):** 1 to 64 characters; matches `^[a-z][a-z0-9]*(-[a-z0-9]+)*$`; contains neither `claude` nor `anthropic`. If a folder with that name exists, stop and say so. Never write over it.

Create with Write (`<out>` is the output folder):

- **Every tier:** `<out>/<name>/SKILL.md` and `<out>/<name>/references/changelog.md`.
- **Tier 2 and up:** also `<out>/<name>/references/domain-knowledge.md`.
- **Tier 3 and up:** also `<out>/skills/<name>-<sub>/SKILL.md` for each sub-skill, and `<out>/<name>/assets/` when there is something to put in it.
- **Tier 4:** also `<out>/agents/<name>-<sub>.md` for the first 3 sub-skills.
- The script also adds `scripts/process.py` from tier 2. Leave it out here: it could not run on this computer. Write the step as instructions instead.
- **SKILL.md, tier 1:** frontmatter with `name` and `description`; H1; `## Instructions` with `### Step 1`, `### Step 2`; `## Examples` (User says, Actions, Result); `## Troubleshooting` (Error, Cause, Solution).
- **SKILL.md, tier 2 and up:** frontmatter; H1 and a 1 to 2 sentence overview; `## Quick Reference` table (Command, Routes to, Purpose); `## Orchestration Logic`; `## Reference Files`; `## Sub-Skills`; at tier 4 `## Subagents`.
- **Sub-skill:** frontmatter; H1; `## Process` with steps; `## Output Format`.
- **Agent:** frontmatter `name`, `description` with two `<example>` lines, `model: inherit`, `color: blue`, `tools: [Read, Grep, Glob]`; then `## Your Role`, `## Process`, `## Output Format`.
- **changelog.md:** `# <name> changelog`, then "Newest first.", then `## v0.1.0: <today>: scaffolded`.

**Result:** `status`, `name`, `tier`, `path`, `files_created` (count), `files`. Fill in every placeholder before review.

### `spec_trace.py`: does every requirement have a task?
1. In `requirements.md`, list ids from headings like `### R1`. Grep `^###\s+R\d+\b`.
2. In `tasks.md`, take each line with a bracket like `(R1, R4)`. Grep `\(R\d+(\s*,\s*R\d+)*\)`. The task id is the first `T<number>` on the line. Lines with no such bracket are ignored.
3. `orphan_tasks` = tasks naming an R that does not exist. `uncovered_requirements` = R ids no task names. `coverage` = covered / all, to 4 decimals (1.0 if there are no requirements).

**Pass** only when there are no orphans and coverage is 1.0. A missing `requirements.md` or `tasks.md` is an error, not a pass. **Result:** `requirements`, `tasks`, `orphan_tasks`, `uncovered_requirements`, `coverage`.

### `instrument_skill.py`: make a skill keep a record of its runs
1. If SKILL.md already has `## Run-log (the assessment substrate)` or mentions `<name>-runs.jsonl`, it is done. Change nothing.
2. Otherwise insert the section below just before `## Reference Files` (or the first heading starting `## Reference`, or at the end). Do not copy the Python block from Forge's template.

```markdown
## Run-log (the assessment substrate)

After every run, ask once: "Did this help, make no difference, or make it worse?" Then add ONE line to
`~/.claude/logs/<name>-runs.jsonl` with Read and Edit (Write if the file is new). No answer is fine: use "unset".

{"ts":"<time now>","skill":"<name>","mode":null,"primary_metric_before":null,"primary_metric_after":null,"incident":{"hit":false,"note":""},"operator_verdict":"unset","skill_ext":{}}
```

3. `operator_verdict` is `helped`, `neutral`, `worse` or `unset`. Add no other top-level fields; extras go in `skill_ext`.
4. The script also files a reminder in the author's work queue. Skip that. Tell the person: "Ask me to look at how this skill is doing after 5 runs, or on <today + 21 days>."

**Result:** `skill`, `run_log_path`, `already_instrumented`, `trigger` (`min_runs` 5, `by_date` today + 21 days), `actions`.

## Review
### `validate_component.py`: is it built correctly?
Start at 100. Take off 20 for each CRITICAL, 10 for each HIGH, 5 for each MEDIUM, 2 for each LOW; never below 0. **Pass is 60 or more; strict is 80 or more.** No SKILL.md means `fail`, score 0. List every CRITICAL even when the score passes.

**Skill folder**
| Look at | Problem | Level |
|---|---|---|
| Files | SKILL.md missing, or in other capitals such as `skill.md` | CRITICAL |
| Files | README.md inside the skill folder (MEDIUM); folder name breaks the name pattern (HIGH) | as marked |
| Frontmatter | Missing first or closing `---`, or empty | CRITICAL |
| `name` | Missing; over 64 characters; breaks the pattern; contains `claude` or `anthropic` | CRITICAL each |
| `name` | Different from the folder name | HIGH |
| `description` | Missing; over 1,024 characters; contains `<` or `>` | CRITICAL each |
| `description` | 20 characters or fewer; none of "Use when", "trigger", "User says", "Use for", "When ... says"; fewer than 3 phrases in straight double quotes (3+ characters each) | HIGH each |
| `description` | More than 5 such phrases | LOW |
| `target` | Missing (then skip the next three rows) | LOW |
| `target` | Not one of: claude-ai, claude-code, cowork, codex, gemini, antigravity, cursor, all; or not in the `target-envs` list when there is one (unless `all`) | HIGH each |
| `target-envs` | Contains an unknown value | MEDIUM each |
| Target `claude-ai` | Has allowed-tools, hooks, agent, context, model, memory, skills or disable-model-invocation | HIGH each |
| `compatibility` | Over 500 characters | MEDIUM |
| Body | Over 500 lines; under 10 lines; over 5,000 tokens (about 20,000 characters) | MEDIUM each |
| Body | Fewer than 2 lines starting with `#` | LOW |
| Body, frontmatter | Every `skill_hygiene.py` finding except the over-500-lines one | as given there |
| `scripts/*.py` | No docstring; no `argparse` or `sys.argv` | LOW each |

Read a folded description (`>`, `>-`, `|`) as its real text; the marker is not part of it. The check that a skill has a row in a skills registry applies only where this setup has a registry.

**Agent file:** missing frontmatter, `name` or `description` = CRITICAL each. Name not 3 to 50 characters, name different from the file name, or a prompt under 20 characters = HIGH each.

**Hook file (`.js`):** the script runs the hook to measure it. By hand you can only read it, so always add one LOW: "runtime probe skipped".
| Read for | Level |
|---|---|
| No off switch named like `CCD_SOMETHING` | HIGH |
| No `additionalContext` in the file | stop here: it adds nothing to the chat, no more checks |
| Text it adds: over 150 tokens / 51 to 150 tokens | HIGH / MEDIUM |
| Adds text on every matching tool call, with no condition (not a once-per-session hook) | HIGH |
| Adds over 200 characters and keeps no per-session marker (`session_id` plus a state, tmp or cache file) | MEDIUM |
| A comment line at the top names `Read` on a PostToolUse hook | LOW |
| Uses `execSync`, `spawnSync` or `child_process` | MEDIUM |

A no-script hook (`"type": "prompt"`) has none of these. Check that the settings file is valid JSON, the event name is real, the matcher is narrow, and the prompt says plainly when to approve and when to deny.

**Result:** `status` (`pass` or `fail`), `path`, `name`, `score`, `issues_count`, `critical`, `high`, `medium`, `low`.

### `security_scan.py`: is anything unsafe to share?
Files covered: `SKILL.md`, `scripts/**/*.py`, `scripts/**/*.sh`, `agents/**/*.md`, `skills/**/SKILL.md`. In `.md` files ignore text inside code fences and backticks. Anything else (`references/`, `assets/`, JavaScript) is outside this check: say so. Run each line with Grep (`#` lines are labels).

```text
# HIGH
(?i)(api[_-]?key|apikey|secret[_-]?key|auth[_-]?token|access[_-]?token)\s*[:=]\s*['"]?[A-Za-z0-9+/]{16,}
(?i)(password|passwd|pwd)\s*[:=]\s*['"][^'"]{6,}['"]
sk-[A-Za-z0-9]{20,}
ghp_[A-Za-z0-9]{36}
AKIA[0-9A-Z]{16}
(curl|wget)\s+[^\n]+\|\s*(ba)?sh
eval\s*(\$\(|`)
rm\s+-rf\s*/(\s|$)
rm\s+-rf\s+~(\s|$|/)
rm\s+-rf\s+\$[A-Za-z_][A-Za-z0-9_]*(\s|$)
(DROP\s+TABLE|DELETE\s+FROM|TRUNCATE\s+TABLE)\s+['$]
# MEDIUM
(?i)subprocess\.call\s*\(\s*shell\s*=\s*True
os\.system\s*\(
__import__\s*\(
pickle\.loads?\s*\(
yaml\.load\s*\([^,)]+\)
(?i)--allow-root|--no-verify|--force(\s|$)
chmod\s+[0-9]*7[0-9]*\s+
(?i)(ssn|social.security|credit.card|cvv|card.number)\s*[:=]
(?i)\.env(\s|$|/|'|")
# LOW
https?://[^\s'"]+\?[^\s'"]*(key|token|secret|auth|password)=
localhost:\d{4,5}
TODO.*(?i:security|auth|secret|token|password)
(?i)# noqa.*security
```

**Verdict:** any HIGH = `blocked`; do not publish. Strict mode also blocks on MEDIUM. Otherwise `pass`, with each MEDIUM shown for the person to accept. Never repeat a found secret: show its first 8 characters at most, then `***[REDACTED]`. **Result:** `status`, `findings_total`, `high_count`, `medium_count`, `low_count`, `blocked`, and per finding `severity`, `source`, `line`, `description`, `snippet`.

### `staleness_check.py`: is it out of date?
It warns; it never blocks. Read `SKILL.md` and `scripts/**/*.py`.
| Find | Level |
|---|---|
| No `last_verified` date in the frontmatter | MEDIUM |
| `last_verified` more than 180 days old | MEDIUM |
| `model:` pinned to `claude-1`, `claude-2`, `claude-instant`, `gpt-3.5-turbo-0301` or `gpt-4-0314` | HIGH |
| One of those model names in the text | MEDIUM each line |
| Pinned version: `install X==1.2`, `requires X==1.2`, `npm install X@1.2`, `anthropic-sdk==1.2` | LOW each |
| A `YYYY-MM-DD` date in the text more than 360 days old, not on a `#`, `##` or `###` heading line | LOW each |

**Result:** `status` is `pass` with no findings, else `warn`; plus `today`, `days_threshold` (180), the three counts and lists.

### `skill_hygiene.py`: is version history in the wrong place?
Skip code fences. Report each finding as a question ("Move it now?"). Never fix it silently.
| `kind` | Rule | Level |
|---|---|---|
| `body-changelog-section` | A level 1 to 4 heading whose whole title is: version history, version(s), changelog, change log, version log, evolution log, update log, release log, version notes, revision history, release history, release notes, history, recent changes, changes (a trailing bracket or colon is allowed). Not counted if its only line points to `changelog.md` | MEDIUM |
| `body-version-entry-headings` | 2 or more headings (level 2 to 4) starting like `v1.3`, outside such a section. The `v` is required | MEDIUM |
| `body-over-budget` | Body over 500 lines. Suggest a split by how the skill is used; do not split it yourself | MEDIUM |
| `frontmatter-changelog-key` | A key named changelog..., version_history, version_log, history, revisions, release_notes, recent_changes, changes or evolved | LOW |
| `graduation-notes-version-log` | `graduation_notes` with 2+ lines that each hold a `v1.2` style version and a date | LOW |

Home for all of it: `references/changelog.md`. **Result:** `skill`, `body_lines`, `body_chars`, `has_changelog_file`, `findings` (`kind`, `severity`, `detail`, `line`, `lines`).

### `guardrail_regression.py`: were all known failure modes considered?
1. Make a record with these 11 modes, in order (re-read `forge/references/guardrails.md` if it has changed): sycophancy, anchoring, probe-drift, productivity-illusion, premature-solutioning, explanation-induced-deference, oversight-theater, poc-trap, implicit-requirement-under-elicitation, in-sample-fitting, verification-tax.
2. Shape: `{"component": "<path>", "modes": [{"id": 1, "name": "sycophancy", "status": "unset", "evidence": ""}, ...]}`.
3. Set each `status` to `pass`, `flag` or `n-a`. Every `flag` needs evidence.

**Check:** `ok` is true only if no mode is `unset`, no `flag` has empty evidence, and every status is one of the four words. **Result:** `ok`, `unset`, `flag_without_evidence`, and `malformed` if any.

### `meta_skill_gate.py reach`: will anything ever read this file?
The script knows only the author's own skills. By hand it works for any skill:

1. Grep the skill's `SKILL.md`, its other files, and any agent, rule or hook that uses it, for the file's name.
2. A mention counts only if the line tells someone to act (read, load, run, open, follow, apply, call, start, or a command or import) and is not under an index heading (Reference Files, References, See also, Related, Changelog, Files, Layout, Structure).
3. The file with the mention must itself be reached from a `SKILL.md`, a rule or a hook. Follow the chain back.

| Verdict | When |
|---|---|
| `entry` | It is a `SKILL.md` |
| `exempt_record` | A changelog, readme, friction log, or a dated plan, report, review or audit |
| `on_demand` | Its first 40 lines say `reach: on-demand: <who runs it and when>` (10+ characters of reason) |
| `reached` | Step 2 and step 3 both hold; name the line |
| `unreached` | Neither. High priority: name the step that should load it, and add the line there |

The script's other commands (`pre`, `watch`, `review`, `status`, `probes`) serve the author's machine. Skip them.

### `panel_review.py`: do independent reviewers agree?
1. Reviewers: `design`, `usability`, `evolution` always; `script` only if `scripts/` holds a `.py` or `.sh` file.
2. Start one fresh helper agent per reviewer, in parallel. Give each the full path of `agents/forge-panel-<id>.md`, of `forge/references/thinking-lenses.md` and of the skill, and its lenses. design: activation_boundary, composability, inversion. usability: persona, regression_questioning, signal_to_noise. evolution: prompt_pattern_fragility, spec_authority, second_order. script: error_path, minimum_footprint, inversion.
3. Each returns only this JSON: `{"agent": "<id>", "vote": "APPROVE" or "REJECT", "issues": [{"severity": "BLOCKING" or "ADVISORY", "description": "", "suggestion": ""}], "notes": ""}`. A REJECT needs at least one issue. `evolution` also returns `timelessness_score` (1 to 10) and `timelessness_breakdown`: model_version_coupling, api_coupling, file_format_coupling, prompt_pattern_coupling.
4. Take the first that fits (`status`, `reason`):
   - A reply is missing or breaks step 3: `PANEL_ERROR`, `verdict_parse_failure`
   - `timelessness_score` under 7: `PANEL_FAIL`, `timelessness_gate`
   - Any REJECT: `PANEL_FAIL`, `unanimous_not_met`
   - Otherwise: `PANEL_PASS`, `all_approved`
5. Write `panel-verdict.json` in the skill folder: `status`, `reason`, `timelessness_score`, `failing_agent`, `verdicts`, `iteration` (last one + 1), `max_iterations` 3, `timestamp`. After a third fail, stop and ask the person.

If you cannot start helper agents, say the panel did not run. Reviewing your own work four times is not a panel.

## Evolve and eval
### `generate_eval_set.py`: a first set of test prompts
1. **Phrases:** the quoted phrases in the description. **Keywords:** lowercase description words of 4+ letters, in order, no repeats, first 20. Drop: when, user, says, with, that, this, from, were, been, have, will, would, could, should, might, does, also, more, into, than, then, each, both, such, only, same, other.
2. **Should trigger** (up to 10, ids from 0): `I need to <phrase>` for the first 5 phrases, then one line for each of the first 5 keywords: "hey can you help me K something?" · "I've got this K task I need done" · "so my boss wants me to K, can you handle that?" · "quick question: how do I K with this tool?" · "need to K asap, what's the best approach?"
3. **Should not trigger** (10, ids 100 to 109), cycling through the keywords: explain what K means · write documentation about K · tutorials for learning K · difference between K and similar approaches · search GitHub for K projects · debug an error that mentions K · refactor a function that handles K · add unit tests for the K module · review a PR that changes K · set up a CI/CD pipeline with K checks.
4. Reword any line that reads oddly, then show the set to the person.

**Write** `evals/evals.json`: `skill_name`, `skill_path`, `evals`, `metadata` (`total_evals`, `should_trigger_count`, `should_not_trigger_count`). Each eval: `eval_id`, `eval_name`, `prompt`, `input_files` [], `assertions` [{`name`: `skill-activated` or `skill-not-activated`, `check`, `weight` 1.0}], `should_trigger`.

### `optimize_description.py`: does the description attract the right prompts?
1. **Split.** Handle should-trigger and should-not-trigger separately, in `eval_id` order. In every five prompts, the 1st to 3rd are train and the 4th and 5th are test. (The script shuffles instead, so compare by-hand scores only with by-hand scores.)
2. **Predict.** Count the distinct words in the prompt, and how many also appear in the description. Predict "triggers" when shared / prompt words is over 0.15:

| Distinct words in the prompt | 1-6 | 7-13 | 14-19 | 20-26 | 27-33 |
|---|---|---|---|---|---|
| Shared words needed | 1 | 2 | 3 | 4 | 5 |

3. **Score** = correct predictions / total, for train and for test.
4. **Suggest** from train misses only. Missed triggers: add up to 10 of their words that the description lacks. False triggers: narrow the scope or add "Do NOT use for ...".
5. Rewrite, score again, up to 5 rounds. Stop early at a train score of 1.0 or when the test score stops rising. Keep the description with the highest **test** score.

This is word matching, not a real trigger test. Say so. **Result:** `original_description`, `best_description`, `best_test_score`, `train_set_size`, `test_set_size`, and per round `iteration`, `train_score`, `test_score`, `suggestions`.

### `eval_lint.py`: is the test set well formed?
One JSON object per line; skip blank lines.
| Check | Level |
|---|---|
| A line is not valid JSON, or the file is empty | error |
| First record is not `_meta`, or its `kind` is not `component` or `decision-graduation` (none means `component`) | error |
| `eval_id` missing, not a whole number, or repeated | error |
| `eval_name` missing | error |
| `tier` not `golden`, `edge` or `adversarial` | error |
| `golden` without `input` or `expected`; other tiers without `input` | error |
| Tier count outside the size in `_meta.tiers` (Forge's schema: golden 40-80, edge 20-50, adversarial 10-20) | warning; error in strict |
| No entry with `should_trigger: false` | warning |
| An adversarial `guardrail` not among the 11 modes listed above | warning |

For `decision-graduation` sets, drop the "no should_trigger: false" row and check sizes only if declared. Every entry also needs `case_id` and `expected_route` (`auto`, `escalate`, `block`), and an adversarial entry routed `auto` is an error. **Result:** `ok` (true with no errors), `kind`, `counts`, `errors`, `warnings`.

### `reassessment_check.py`: is this skill earning its place?
Read `~/.claude/logs/<skill>-runs.jsonl`. Count bad lines as `malformed_lines`; do not guess them.

1. **Ready** when runs are 5 or more, or today is on or after the by-date. Not ready: `watching`.
2. `answered` = runs whose verdict is not `unset`. `helped` and `worse` rates = count / answered. Incident rate = runs with `incident.hit` true / all runs.
3. Take the first `recommendation` that fits:
   - No file, no runs, or nothing answered: `iterate` (no signal, not a failure)
   - Worse rate 0.4 or more, or helped rate under 0.25 with 3+ answered: `descope`
   - Helped 0.6+, worse 0.1 or less: `promote`, but `iterate` if incidents are 0.3+ (fix those first)
   - Anything else: `iterate`

**Result:** `trigger` (`fired`, `reason`), `summary` (`total_runs`, `answered`, `verdicts`, `incident_rate`, `metric_delta_avg` = mean of after minus before), `recommendation`, `rationale`.

### `decision_graduation.py`: may this kind of decision run on its own?
Read `forge/references/decision-graduation/method.md` first. By hand this suits a small log, up to about 50 cases. For more, say it needs a computer with Python.

**`validate`.** Required manifest keys: domain, decision, log, roles, actions, checks, bar, deference, trigger, classes. Every required role in the template is mapped. A class reads only `inputs.*`, `recommended_*`, `object_id` or `client`, never the person's answer or an outcome. `graduated` needs approved_by, approved_on, fork_ref, build_id, scope and policy_hash.

**`class-hash`.** Do not invent a hash. Write `unverified-by-hand`. Compare the class text with the copy saved when it was defined; if any word or number changed, it is a new class that counts from today. Without Git, `defined_at` is only declared: mark it "unproven".

**`harvest`.** Read the log; later annotation rows fill in the outcome and label fields. A row missing a required role stops the run; do not score around it.

**`tier`,** first match wins:
| Tier | When |
|---|---|
| excluded | `forced` or `auto_applied` |
| adversarial | A harm sentinel tripped; or the person disagreed and the label is `risk`, or not set yet, or the reason is empty |
| edge | Any other disagreement; or a check value within its margin of the threshold (`abs(value - threshold) <= abs(threshold) x margin`, margin 0.10 unless set); or the outcome is still open |
| golden | Agreed, clear of every margin, outcome closed clean |

Agree = same action, and amounts within `abs + rel x abs(recommended)` when both exist.

**`score`,** per class, only cases recorded on or after `defined_at`. Count **cards** (sittings), not rows; a card agrees only if every row on it agrees.
| Class | Cards n | Agree k | Rate k/n | Lower 95% | Harmful | Blind cards | Blind disagreed | Eligible |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |

Lower 95%, with p = k/n: `(p + 1.9208/n - 1.96 x sqrt(p(1-p)/n + 0.9604/n²)) / (1 + 3.8416/n)`. Check values: 9/10 = 0.596, 14/15 = 0.702, 15/15 = 0.796, 28/30 = 0.787, 30/30 = 0.886. On a Mac: `echo "14 15" | awk '{k=$1;n=$2;p=k/n;print (p+1.9208/n-1.96*sqrt(p*(1-p)/n+.9604/(n*n)))/(1+3.8416/n)}'`

**Eligible** only if all hold: n is at least `bar.min_n`; rate at least `bar.min_agreement`; harmful at most `bar.max_harmful`; the de-bias test passes (blind-schedule: blind cards at least `min_blind`, blind disagreements at most `max_blind_disagreements`; canary: at least one and all caught; none: never passes); no ask-first or irreversible action; no overlap with another class; no label waiting; definition unchanged. **Hard failure, stop:** an adversarial case, or an ask-first or irreversible action, in a `proposed` or `graduated` class; or a case in two classes. Warn at 95%+ approved as proposed, or 80%+ empty reasons.

**`check`** a graduated class. `demote`: any harmful case; an undone auto-applied case, unless labelled `preference` with a reason; an outcome note past `annotation_due_days`. `suspend`: the recommender's `policy_hash` changed. `escalate-cases`: client outside `scope`, or a value outside `observed_range`.

**Result:** `ok`, `hard_failures`, `classes` (the table plus `ineligible_because`, `warnings`), or `actions` for `check`. By hand you may report eligibility. Only the person's yes graduates a class.

## Benchmark
### `aggregate_benchmark.py`: is the skill better than no skill?
1. In `iteration-<N>/`, for each `eval-<number>/`, read `grading.json` (`pass_rate`) and `timing.json` (`total_tokens`, `total_duration_seconds`) under `with_skill/` and `baseline/`, plus numbered trials (`with_skill_0/` and so on). No `grading.json` means that trial is not counted.
2. Fill one row per trial. Leave out tokens or seconds that are 0 or missing.

| Eval | Side | Trial | Pass rate | Tokens | Seconds |
|---|---|---|---|---|---|
| eval-0 | with_skill | 1 | | | |

3. **Mean** = sum / count. **Spread (std)** = square root of (sum of squared distances from the mean / (count - 1)); 0 for one trial. Round to 4 decimals. Example: 1, 0.67, 1 gives mean 0.89, std 0.1905.
4. Work out both per eval. Then work out the **overall** figures from every trial on that side, not from the per-eval means.
5. Ratios, to 2 decimals:

| Field | Formula | If the baseline is 0 or missing |
|---|---|---|
| `improvement_ratio` | with-skill pass rate / baseline pass rate (above 1 is better) | 999.99 if the skill passes anything, else 1.0; no baseline runs at all: say "no baseline" |
| `token_savings_ratio` | with-skill tokens / baseline tokens (below 1 is better) | 1.0 |
| `time_savings_ratio` | with-skill seconds / baseline seconds (below 1 is better) | 1.0 |

Let the computer do the sums:
- Mac: `printf '%s\n' 1 0.67 1 | awk '{s+=$1;q+=$1*$1;n++}END{m=s/n;v=(n>1)?(q-n*m*m)/(n-1):0;if(v<0)v=0;printf "%.4f %.4f\n",m,sqrt(v)}'`
- Windows: `$v=1,0.67,1; $m=($v|Measure-Object -Average).Average; $s=0; $v|%{$s+=($_-$m)*($_-$m)}; $m; if($v.Count -gt 1){[math]::Sqrt($s/($v.Count-1))}else{0}`

**Write** `benchmark.json`: `skill_name`, `iteration`, `timestamp`, `summary` (`total_evals`; `with_skill` and `baseline`, each `pass_rate`, `pass_rate_std`, `avg_tokens`, `avg_duration_seconds`; the 3 ratios), `per_eval` (`eval_id`, `eval_name`, `trials`, both sides). With an earlier iteration, add `comparison`: `previous_iteration`, `pass_rate_delta`, `token_delta`, `duration_delta` (now minus before). Also write `benchmark.md` with a summary table and a per-eval table. Fill `thresholds_met` yourself from the benchmark skill's thresholds: the script never does. Exactly on the line is a pass.

## Convert and publish
### `convert_skill.py`: make it work in another AI tool
Targets: `codex`, `gemini`, `antigravity`, `cursor` (`all` means these four). For Claude.ai use `export_variant.py` below.

**1. Frontmatter**
| Field | codex | gemini, antigravity, cursor |
|---|---|---|
| name, description, license, compatibility, metadata, argument-hint | keep | keep |
| allowed-tools | keep | remove |
| disable-model-invocation | move to `openai.yaml` | remove |
| Everything else (context, agent, hooks, model, user-invocable, skills, memory, unknown fields) | remove, with a warning | remove, with a warning |

**2. Body,** replace in this order:
| Find | codex | gemini | antigravity | cursor |
|---|---|---|---|---|
| `~/.claude/skills/` | `~/.agents/skills/` | `~/.gemini/skills/` | `~/.gemini/antigravity/skills/` | `~/.cursor/skills/` |
| `.claude/skills/` | `.agents/skills/` | `.gemini/skills/` | `.agent/skills/` | `.cursor/skills/` |
| `~/.claude/` | `~/.agents/` | `~/.gemini/` | `~/.gemini/antigravity/` | `~/.cursor/` |
| `.claude/` | `.agents/` | `.gemini/` | `.agent/` | `.cursor/` |
| `CLAUDE.md` | `AGENTS.md` | `GEMINI.md` | `GEMINI.md` | `.cursor/rules/` |
| `./scripts/`, `./references/` | no change | no change | `{{SKILL_PATH}}/scripts/`, `{{SKILL_PATH}}/references/` | no change |

Warn, but do not replace: `/slash` commands in backticks, "Task tool", "spawn a subagent", `context: fork`, `hooks:`.

**3. Files,** in `dist/<target>/<name>/`: the new `SKILL.md`, copies of `scripts/` and `references/`, and the extra file below. The script also writes `install-multiplatform.sh`; skip it and tell the person which folder to copy into.
| Target | Extra file | Folder for one project | Folder for every project |
|---|---|---|---|
| codex | `AGENTS.md`, `agents/openai.yaml` | `.agents/skills` | `~/.agents/skills` |
| gemini | `GEMINI.md` | `.gemini/skills` | `~/.gemini/skills` |
| antigravity | `GEMINI.md` | `.agent/skills` | `~/.gemini/antigravity/skills` |
| cursor | `rules/<name>.mdc` | `.cursor/skills` | `~/.cursor/skills` |

- `<name>.mdc`: frontmatter `description: "..."` (escape inner quotes) and `alwaysApply: false`, then the body without its H1.
- `AGENTS.md` and `GEMINI.md`: H1 from the name in Title Case, the description, then the body without its own H1.
- `openai.yaml`: `interface:` with `display_name: "<Title Case Name>"`, and `policy:` with `allow_implicit_invocation: false` if disable-model-invocation was true, else `true`.

**4. MCP settings,** only if asked: read `.mcp.json` in the skill folder or its parent. Codex gets `config.toml`: per server `[mcp_servers.<name>]` with `command`, `type` (default `"stdio"`), `args`, then `[mcp_servers.<name>.env]`. The others get the same `mcpServers` JSON as `settings.json` (gemini), `mcp_config.json` (antigravity) or `mcp.json` (cursor). Real keys in `env` would be copied too: put a placeholder and tell the person.

**5. Score** = (kept fields + half of the two adaptable fields) / all fields x 100, rounded. It is the same for every target. **Tier:** 4 with sub-skills and agents, 3 with sub-skills, 2 with scripts or references, else 1. Tier 3 and up: routing needs manual work. Tier 4: so does helper-agent delegation.

**Result** per target: `output_dir`, `files_created`, `compatibility_score`, `warnings`, `manual_steps`. A dry run reports these and writes nothing.

### `export_variant.py`: one file for Claude.ai
1. Remove allowed-tools, hooks, agent, context, model, memory, skills, disable-model-invocation, and also target, target-envs, variants. If any of the first eight was there, start `compatibility` with "Claude.ai variant: filesystem, hooks, and scripts not available."
2. Find `references/<file>.md` mentions in the body. Most-mentioned first, then by name. Add each at the end as `## Appendix: <Title>` while the total stays at or under 8,000 tokens (about 32,000 characters). Skip one that does not fit, warn, and try the next.
3. Replace lines that inject a command's output with "[dynamic context not available in Claude.ai]". Warn if the body calls `scripts/` or sub-skills.
4. **Score:** 100, minus 10 each for hooks, agent, context, skills; 5 each for allowed-tools, model, memory; 2 for disable-model-invocation; 8 per dropped reference; 5 per scripts or sub-skill warning. Under 60: warn. Under 40: do not publish without the person's yes.
5. Write `dist/<name>-claude-ai/SKILL.md`, copy `.md`, `.txt` and `.json` files from `assets/`, write `export-report.json`, then zip the folder as `<name>-claude-ai.zip` (next section).

**Result:** `status`, `skill_name`, `total_tokens_estimate`, `compatibility_score`, `stripped_fields`, `inlined_refs`, `dropped_refs`, `warnings`, `zip_path`.

### `package_component.py`: one file to share
1. Copy what ships into a new empty folder, `<stage>`: `<name>/`; and if present `skills/<name>-*/`, `agents/<name>-*.md`, `scripts/`, `install.sh`, and one LICENSE file. Work on copies; delete nothing from the original.
2. Leave out: `__pycache__`, `.pyc`, `.pyo`, `.egg-info`, `.git`, `.tmp`, `node_modules`, `.DS_Store`, `Thumbs.db`, and every `.env` file (including `.env.local` and similar).
3. Zip it with the computer's own tool:

```bash
# Mac, one skill folder (the two "no" flags keep hidden ._ files out)
ditto -c -k --norsrc --noextattr --keepParent "<stage>/<name>" "<out>/<name>.skill"
# Mac, several top-level folders: zip the stage folder's contents
ditto -c -k --norsrc --noextattr "<stage>" "<out>/<name>.skill"
```
```powershell
# Windows: this command only writes .zip, so rename after
Compress-Archive -Path "<stage>\*" -DestinationPath "<out>\<name>.zip"
Rename-Item "<out>\<name>.zip" "<name>.skill"
```

4. If a Windows zip is refused for its paths, make it again with the built-in `tar.exe -a -c -f "<out>\<name>.zip" -C "<stage>" "<name>"` (list any other top-level folders after it) and rename it.
5. Check the contents: `unzip -l "<file>"` on a Mac, `tar.exe -tf "<file>"` on Windows. `<name>/SKILL.md` must be there.

**Result:** `status`, `skill_name`, `package`, `files_included`, `size_bytes`, `files`.

### `deploy_hook.sh`: switch a hook on
Use the script only if `~/.claude/hooks/governance-protector.js` exists. Otherwise:

1. Read `~/.claude/settings.json`. Show the person the exact change in plain words and wait for their yes.
2. Add the hook under its event and matcher. Keep everything already there. If it replaces an old hook, remove that entry in the same edit, and say so.
3. Prefer a no-script hook (`"type": "prompt"`): it needs no Node. A `.js` hook does nothing useful on a computer without Node, so do not install one. Shapes: `forge/references/hooks-reference.md`.
4. Read the file again: the JSON must still be valid. Tell the person to start a new chat, then try one case that should trigger it and one that should not.

### `install.sh`: put a skill in place
Copy the skill folder to `~/.claude/skills/<name>/` and agent files to `~/.claude/agents/`. If something with that name is there, show the difference and ask first. Then start a new chat and test one trigger phrase.

## Track
Files live in `~/.claude/forge-track/`: `registry.jsonl`, and `ledgers/<id>.jsonl` with the id in lowercase and hyphens. Only ever **add** a line at the end; never change an old one. There is no file lock by hand, so only one chat may write at a time. Full shapes: `skills/forge-track/references/run-record-schema.md`.

### `track_run.py`: record a run
| Action | Line to add |
|---|---|
| `enroll` (registry) | `record` "enrollment", `schema_version` "1.0", `capability_id`, `mode`, `close_out_event`, `graduation_gate`, `min_clean_runs` (default 2), `ok_terminal_states` (default ["converged"]), `ledger`, `source`, `enrolled_at` |
| `append` (ledger) | `record` "run", `schema_version`, `capability_id`, `run_id`, `ts`, `close_out_event`, `terminal_state`, `residual`, `harness_refinement` ("none" or what changed), `branch`, `notes`, `attestation` {"type":"pending","ref":null} |
| `attest` (ledger) | `record` "attestation", `schema_version`, `capability_id`, `run_id`, `ts`, `attestation` {type, ref}, `verdict`, `by` |

- `mode` is `learning` or `active`. `active` needs a close-out event that writes the line by itself. Without Python there is normally none, so enroll as `learning`.
- Attestation `type`: `eye-sign`, `independent-review` or `no-miss-report`. `verdict`: `clean` or `not-clean`. You may not attest your own run.
- Not enrolled yet: enroll first. Take `ts` from the computer's clock.

### `evaluate_gate.py`: is it proven?
Use the last enrollment line, and for each `run_id` its last run line and last attestation line, by position in the file, not by time. The first that fits is the `status`:

1. `terminal_state` not in the ok list, or `harness_refinement` not "none": `not-eligible`
2. No attestation, or it sits above the run's latest line: `pending-attestation`
3. Verdict `not-clean`: `rejected`
4. Verdict `clean` with a valid type: `clean`. Anything else: `pending-attestation`

`gate_met` = mode is `active`, and clean runs are at least `min_clean_runs`, and there is no `graduation` line. **Result:** `gate_met`, `clean_count`, `min_clean_runs`, `clean_runs`, `run_count`, `already_graduated`, `per_run`, `reasons`.

### `emit_signal.py`: record a graduation
Only when `gate_met` is true, every run id you name is `clean`, and the person said yes. Otherwise the status is `refused`; write nothing. Add this to the ledger, and the same line plus `ledger` to `graduation-signals.jsonl`: `record` "graduation", `schema_version`, `capability_id`, `ts`, `qualifying_runs`, `what_changed`, `aiops_ref` null.

## Skip it and say so
These serve the author's own setup. Say in one line that the step was skipped, then go on.
| Script | What is lost |
|---|---|
| `aiops_emit.py`, `next-id.sh` | The entry in a work queue. Tell the person the finding in the chat instead |
| `rules_sync.py` | Copies of routed rules. Not needed: a rule in the My AI file, or in `~/.claude/rules/my-claude/`, loads by itself |
| `registry_drift.py` | The check that a skills registry matches what is installed |
| `loop_receipt.py`, `loops.py` | Proof that a Mac background job is loaded and healthy. For a Claude scheduled task, list the scheduled tasks and read its last run |
| `skilleval.sh` | The overlap-by-meaning score and quality grade. Write `Overlap screen: skipped (tool not here)`; step 5 of `triage_intent.py` covers the main risk |
| `pin_upstream.py` | The list of outside skills due for a re-check |
| `sync_repository_map.sh` | The update of the author's repository map |
| `scheduled_chips.py`, `chip_fire_queue.py`, `ift_mint_guard.py`, `remediation-budget.py` | Nothing: named only as examples from the author's setup |
| `publish_subset.sh`, `sync_to_published.sh`, `verify_release_tags.sh`, `coherence_check.sh`, `check_claim_drift.py`, `archive_skill.py` | Nothing: they maintain or publish Forge itself |
| Any `test_*.py` | Nothing: they test Forge's own scripts |

Also skip a Node check such as `doc-lint.js` when Node or the file is missing. Where an instruction has a short Python snippet written inside it, do what it does by reading or copying the text yourself.

**Not Forge scripts.** Names in examples of what a skill might contain (`process.py`, `script_name.py`, `script1.py`, `script2.py`, `fetch_data.py`, `health_check.py`, `log_parser.py`, `validate.py`, `validate.sh`, `lint.sh`, `check-quality.sh`, `run-tests.sh`, `setup.sh`, `<name>-fallback.sh`) need nothing.
