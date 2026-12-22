---
release: core
---
# Security Scan Reference

Forge's first-class security gate. Runs automatically during `forge-build`
and `forge-review`. **Publish is blocked on any HIGH finding.**

## When It Runs

- Automatically: at the end of every `forge-build` run (before review step)
- Automatically: during `forge-review` as part of the quality gate checklist
- Manually: `/forge review <path>` or `python3 forge/scripts/security_scan.py <path>`
- Strict mode: `python3 forge/scripts/security_scan.py <path> --strict` (also blocks on MEDIUM)

## Severity Levels

### HIGH — blocks publish

| Pattern | Why Blocked |
|---|---|
| Hardcoded API keys / tokens | Would be committed and potentially leaked |
| Hardcoded passwords | Same |
| `curl URL \| bash` | Executes arbitrary remote code |
| `eval $(...)` or `eval \`...\`` | Arbitrary code execution |
| `rm -rf /` or `rm -rf ~/` | Destroys filesystem |
| `rm -rf $UNQUOTED_VAR` | Unquoted var in destructive command |
| OpenAI / GitHub / AWS key patterns | Provider-specific leak patterns |

### MEDIUM — warn, require acknowledgment

| Pattern | Why Flagged |
|---|---|
| `subprocess.call(shell=True)` | Shell injection risk if input is unsanitized |
| `os.system()` | Same |
| `pickle.loads()` | Executes arbitrary code on untrusted data |
| `yaml.load()` without Loader | Unsafe deserialization |
| `--no-verify` / `--force` | Bypass flags may skip important safety checks |
| World-writable `chmod` (mode 7xx) | Over-permissive file permissions |
| `.env` file references | Risk of reading/logging secrets |
| PII pattern references | SSN, credit card, CVV |

### LOW — informational

| Pattern | Why Noted |
|---|---|
| URL with credential-like query params | Credentials in URLs get logged |
| Hardcoded `localhost:NNNN` | May break in non-local environments |
| `TODO` near security keywords | Security debt should not go to publish |
| `# noqa security` | Lint suppression of security rules |

## How to Resolve Findings

**Hardcoded credentials:** Move to environment variables. Reference via `$ENV_VAR` in
instructions, not inline. Never include in SKILL.md body or scripts.

**curl-pipe-bash:** Replace with: download file first, verify checksum, then execute.
Or use a language-level HTTP client instead of piping from curl.

**Unquoted shell variables:** Quote all variables: `"$VAR"` not `$VAR`. For paths, use
`"${VAR}"`. Test with `shellcheck` if unsure.

**Pickle / yaml.load:** Use `yaml.safe_load()` instead of `yaml.load()`. For pickle,
only deserialize data from trusted, internal sources — or use JSON/msgpack instead.

**False positives:** If a HIGH finding is a false positive, document why in a `## Security Notes`
section of the skill's SKILL.md. The scan will still fire, but the note gives reviewers
context. Do not use `--strict` bypass as a workaround for legitimate security concerns.

## Integration with /aiops (only where a ticket queue exists)

With no queue, tell the person about the finding in chat and stop the publish. Where a queue exists: when `security_scan.py` finds a HIGH severity issue during a build, `aiops_emit.py`
is called automatically to create an AIOPS queue entry with:
- type: `issue`
- tags: `security`, `skill-gap`
- priority: `p1-critical`
- evidence file: the scan JSON report

This ensures security findings are tracked even if the build is abandoned mid-session.
