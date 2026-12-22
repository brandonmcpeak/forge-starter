---
release: core
---
<!-- TEMPLATE — copy into your build dir, fill the <PLACEHOLDERS>, delete guidance comments. -->
# Requirements — <FEATURE_NAME>

This file is the **falsifiable behavioral contract** for the build: what the system must do, written so each line can be proven true or false against the running component. It is the first leg of the spec triplet and pairs with:
- `design.md` — how it will be built (architecture, data, errors, testing)
- `tasks.md` — the traceable implementation tasks, each keyed back to a requirement here

The sibling script `spec_trace.py <this-dir>` parses the `### R<N>` headings below and checks every requirement is covered by ≥1 task in `tasks.md`. Keep the heading format exact or the trace breaks.

## EARS reference

EARS = **Easy Approach to Requirements Syntax**. Write every acceptance-criteria line in one of these six forms. Uppercase keywords are load-bearing.

| Form | Pattern |
|---|---|
| Ubiquitous | `THE SYSTEM SHALL <behavior>` |
| Event-driven | `WHEN <trigger>, THE SYSTEM SHALL <behavior>` |
| State-driven | `WHILE <state>, THE SYSTEM SHALL <behavior>` |
| Unwanted | `IF <unwanted condition>, THEN THE SYSTEM SHALL <behavior>` |
| Optional | `WHERE <feature included>, THE SYSTEM SHALL <behavior>` |
| Complex | `WHILE <state>, WHEN <trigger>, THE SYSTEM SHALL <behavior>` |

> Source note: the **event-driven** form is verbatim-sourced in the Forge research (R6). The other five are standard EARS convention, included here for completeness.

## ID convention (parsed by `spec_trace.py` — do not reformat)

- Declare each requirement as a heading: `### R<N> — <short title>` (e.g. `### R1 — Account creation`).
- Under each heading: one user story (`As a <role>, I want <goal>, so that <benefit>`) followed by 1–3 EARS acceptance-criteria lines.
- Number requirements sequentially (R1, R2, R3, …). Task IDs in `tasks.md` reference these numbers.

---

## Requirements

### R1 — Account creation
As a **new visitor**, I want **to create an account with email and password**, so that **I can access the product**.

- WHEN a visitor submits a valid email and a password of ≥10 characters, THE SYSTEM SHALL create the account and send a verification email.
- IF the email is already registered, THEN THE SYSTEM SHALL reject the submission with a "already in use" message and create no new account.
- THE SYSTEM SHALL store passwords only as a salted hash, never in plaintext.

### R2 — Email verification
As a **registered user**, I want **to verify my email via a link**, so that **my account is activated and trusted**.

- WHEN a user clicks a valid, unexpired verification link, THE SYSTEM SHALL mark the account verified and redirect to the dashboard.
- WHILE an account is unverified, THE SYSTEM SHALL block access to all authenticated routes except the resend-verification page.
- IF a verification link is expired, THEN THE SYSTEM SHALL offer to resend a fresh link.

<!-- Add more requirements below. Copy the stub, bump the number, keep the heading format exact. -->

### R<N> — <short title>
As a **<role>**, I want **<goal>**, so that **<benefit>**.

- <EARS_LINE_1>
- <EARS_LINE_2>
