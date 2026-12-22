---
release: core
---
<!-- TEMPLATE — copy into your build dir, fill the <PLACEHOLDERS>, delete guidance comments. -->
# Tasks — <FEATURE_NAME>

The ordered, traceable implementation work for this build. Third leg of the spec triplet: each task maps back to one or more requirements in `requirements.md` so nothing gets built that isn't specified, and nothing specified gets forgotten.

## ID convention (parsed by `spec_trace.py` — do not reformat)

Each task is a single checklist line:

```
- [ ] T<N> → <description> (R<a>, R<b>)
```

- `T<N>` — sequential task ID (T1, T2, …).
- `<description>` — imperative, one task's worth of work.
- `(R<a>, R<b>)` — the trailing parenthetical lists **every** requirement this task covers. One R is fine: `(R1)`. Multiple: `(R1, R2)`.

**Coverage rule:** every requirement in `requirements.md` must be covered by ≥1 task. Run `spec_trace.py <this-dir>` to verify the requirement↔task mapping before you start building.

---

## Tasks

- [ ] T1 → Build the signup endpoint: validate email + password length, create account, persist salted hash (R1)
- [ ] T2 → Add duplicate-email guard that rejects existing addresses without creating an account (R1)
- [ ] T3 → Build email verification: issue link on signup, verify on click, gate authenticated routes until verified, support resend on expiry (R2)

<!-- Add more tasks below. Keep the `(R<a>, R<b>)` trailing convention on every line. -->

- [ ] T<N> → <description> (R<a>, R<b>)
