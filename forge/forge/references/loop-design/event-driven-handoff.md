---
release: core
type: REFERENCE
status: Active
version: 1.0
date: 2026-10-02
tags: [forge, loops, event-driven, launchd, watchpaths, nonce, panels]
usage: "The event-driven stage boundary: a human fills a browser panel, its download drops a file, a WatchPaths job advances the loop. The nonce is part of the primitive, not an add-on. Loaded by plan-loop.md when a stage ends in a human action."
---

# Event-driven handoff: a file drop advances the loop

## BLUF

Two stage-boundary options were assumed: the operator pastes something back into a chat, or something polls on a schedule. This is a third: **an event-driven handoff with no human relay and no polling.** Any loop stage that ends in "paste this somewhere" can end in a file drop instead.

🔴 **The trigger and its nonce are one primitive.** A bare filename match is a LOWER bar than guessing a token: any process that can write a well-named file into the watched directory could fire the next stage, including marking the operator as having answered when they did not. Teaching the trigger without the nonce teaches a vulnerability.

## The shape

```
register   the producer mints a NONCE and records {panel id → nonce, expected date} in a registry
render     the panel embeds the panel id and the nonce in its compiled output header
human      operator fills the panel → Compile → Download
           (a Blob + <a download> writes <KIND>-SUBMIT-<date>.txt into ~/Downloads)
event      launchd WatchPaths on ~/Downloads fires the ingest script within seconds
verify     ingest parses ONLY the fixed header lines; nonce must equal the registry's nonce for
           that panel id; filename date must equal header date
land       move to the canonical path, write a receipt, notify the operator
next       the downstream stage reads the landed file (or is fired by the same ingest)
```

Why the download, not a POST to a local server: a panel opened as a plain file has a `file://` origin and no live token, so a POST either fails a preflight or needs a running service. The download works with nothing running, and launchd turns the arriving file into the event. Where a local panel service does exist, open the panel at its loopback URL, never as a file: a `file://` page posting to `127.0.0.1` is a cross-origin request the service refuses, and it also splits the page's saved input across two origins.

**Expiry.** If a downstream stage proceeds without this answer (see `trigger-selection.md` rule 6), it supersedes the registry entry, so a late download quarantines with "superseded" as the reason instead of landing over newer state.

## Hard requirements

1. **Nonce, minted at registration, never accepted on trust.** The file's declared nonce must match the registry's stored nonce for that exact panel id. Unregistered panel id, missing nonce, or mismatch → quarantine.
2. **Date agreement.** The filename's date must equal the header's declared date.
3. **Bounded parse.** Only the fixed header lines are read as structured data. Everything else in the file is opaque text handed to the next stage.
4. **Quarantine, never silent drop, never partial ingest.** A file that fails verification moves to a quarantine directory with a logged reason.
5. **A cheap, silent no-op on the common case.** WatchPaths fires on EVERY change in the directory: browser downloads, screenshots, anything. The script must exit fast and quietly when nothing matches its filename pattern.
6. **Throttle** (`ThrottleInterval` in the plist) so a burst of unrelated writes does not stampede it.
7. **Kill-switch env var** that makes the ingest a no-op.
8. **One ingest per watched directory.** A second panel kind extends the existing ingest's filename pattern and registry kinds. A second watcher on the same directory doubles the attack surface and the failure modes.
9. **A dead-man beside it.** Event triggers can silently never fire (a plist that never loaded, a path that changed). The downstream stage treats "no landed file by time T" as a known state and says so; or a periodic sweep re-checks the directory.
10. **The panel's own code is part of the primitive.** A template that claims parity with a working panel must be diffed against that panel's CURRENT transport. Copying an older mechanism (a fetch to a server nothing runs) ships a dead Submit button that nobody notices until the operator hits it.

## When to use it

| Use the file drop | Use something else |
|---|---|
| The human stage happens in a browser panel | The human answer is a decision in chat → an attended card |
| The next stage is deterministic or a model pass | The next stage needs the operator again immediately → keep it in one attended chat |
| The operator should not have to open a chat to hand the answer over | The input is tiny and arrives in a chat anyway |

## Forward pointer (not part of this reference)

Panel templates are the recurring place this primitive should apply.
