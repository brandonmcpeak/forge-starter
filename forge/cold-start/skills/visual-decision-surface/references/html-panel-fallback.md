# release: core
# Visual surface - standalone HTML panel fallback

When the host has no `show_widget` (no visual MCP), a rich decision degrades to a standalone HTML file
the user opens in a browser. The file carries its own minimal JS: radios/toggles plus a
compile-to-text button. No MCP, no network, no build step. The user picks, clicks compile, copies the
emitted block, and pastes it back into chat. The agent then parses the block deterministically.

## Usage

1. Fill the template below with one card per decision item (one per Forge piece, for the wizard's
   adopt-list). Set each card's recommended default.
2. Write it to a file (e.g. `~/.claude/.forge-intake/adopt-panel.html`).
3. Tell the user: "Open `adopt-panel.html` in a browser, set your picks, click Compile, and paste the
   block back here."
4. Parse the pasted block: each line is `<item-id>: <choice>`; a trailing `NOTES:` line carries the
   free-text channel.

## The parse contract (what Compile emits)

```
=== FORGE ADOPT PICKS ===
git-commit-policy: adopt
defense-in-depth: adopt
claude-md-as-glue: skip
NOTES: also want the routing-map template
=== END ===
```

Read between the fences. Lines before `NOTES:` are `<id>: adopt|skip`. The `NOTES:` line (optional) is
free text. If the block is malformed, fall back to asking the user to confirm picks in prose.

## The template (self-contained - copy + fill, no dependencies)

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Forge Adopt Panel</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 720px; margin: 2rem auto; padding: 0 1rem; line-height: 1.5; }
    h1 { font-size: 1.4rem; }
    .card { border: 1px solid #ccc; border-radius: 8px; padding: 1rem; margin: 0.75rem 0; }
    .card h2 { font-size: 1rem; margin: 0 0 0.25rem; }
    .why { color: #555; font-size: 0.9rem; margin: 0 0 0.5rem; }
    label { margin-right: 1rem; }
    textarea { width: 100%; min-height: 4rem; margin-top: 0.5rem; }
    button { font-size: 1rem; padding: 0.5rem 1rem; margin-top: 1rem; cursor: pointer; }
    pre { background: #f4f4f4; padding: 1rem; border-radius: 8px; white-space: pre-wrap; }
  </style>
</head>
<body>
  <h1>Which Forge pieces to adopt?</h1>
  <p>Set each pick, then click <strong>Compile</strong> and paste the block back into chat.</p>

  <!-- Repeat one .card per piece. data-id is the item id; check the recommended default. -->
  <div class="card" data-id="git-commit-policy">
    <h2>git-commit-policy</h2>
    <p class="why">You lack a commit-policy rule. Recommend ON.</p>
    <label><input type="radio" name="git-commit-policy" value="adopt" checked> Adopt</label>
    <label><input type="radio" name="git-commit-policy" value="skip"> Skip</label>
  </div>

  <div class="card" data-id="defense-in-depth">
    <h2>defense-in-depth</h2>
    <p class="why">No 3-layer frame in your setup. Recommend ON.</p>
    <label><input type="radio" name="defense-in-depth" value="adopt" checked> Adopt</label>
    <label><input type="radio" name="defense-in-depth" value="skip"> Skip</label>
  </div>

  <!-- ... more cards ... -->

  <h2>Anything else?</h2>
  <textarea id="notes" placeholder="Free-text channel (optional)"></textarea>

  <button id="compile">Compile my picks</button>
  <pre id="out" hidden></pre>

  <script>
    document.getElementById('compile').addEventListener('click', function () {
      var lines = ['=== FORGE ADOPT PICKS ==='];
      document.querySelectorAll('.card').forEach(function (card) {
        var id = card.getAttribute('data-id');
        var sel = card.querySelector('input[type=radio]:checked');
        lines.push(id + ': ' + (sel ? sel.value : 'skip'));
      });
      var notes = document.getElementById('notes').value.trim();
      if (notes) lines.push('NOTES: ' + notes);
      lines.push('=== END ===');
      var out = document.getElementById('out');
      out.textContent = lines.join('\n');
      out.hidden = false;
    });
  </script>
</body>
</html>
```

## Why a file and not the in-chat widget

The in-chat sandbox's `localStorage` can fail silently, so anything the user must come back to or that
must survive the turn needs a real file. For an ephemeral, resolve-it-now decision in a host that DOES
support `show_widget`, render inline instead (R3) - no file needed.
