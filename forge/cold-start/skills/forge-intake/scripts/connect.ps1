# release: core
# connect.ps1: point the AI tools on this computer at one file, "AGENTS.md" in the person's My AI folder. Windows.
# The Mac twin is connect.sh. Keep the two in step: same words in, same words out, same lines written.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File connect.ps1 on  claude | codex | antigravity
#                                                                   off claude | codex | antigravity | all
#                                                                   list | changed | refresh | lines
#   With each: --my-ai PATH      the My AI folder, when the record does not say where it is
#
# The person's words live in one file only. Each tool gets a few lines that name it, between two marks.
# Everything outside the marks is theirs: it is kept byte for byte, going in and coming out. Nothing is downloaded.
# What is between the marks is ours, and one line there holds a check of the rest. If that does not fit, someone wrote there after all.
# Then all of it goes into My AI first, in "Saved from the starter", before we replace it or take it out.
# A tool that is not on this computer, a link, or a file we cannot read as plain text is left alone, and named.
# starter.ps1 reads this file in as well, for the same functions. So every name here starts with Pt, and nothing runs then.
# Plain ASCII on purpose: Windows PowerShell 5.1 misreads anything else in a script file.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2

$PtSep     = [string][IO.Path]::DirectorySeparatorChar
$PtHome    = [Environment]::GetFolderPath('UserProfile')
if ($env:FORGE_TEST_HOME) { $PtHome = $env:FORGE_TEST_HOME }
function Pt-Join { return (@($args | ForEach-Object { ([string]$_).TrimEnd('\', '/') }) -join $PtSep) }
$PtClaude  = if ($env:CLAUDE_CONFIG_DIR) { [IO.Path]::GetFullPath($env:CLAUDE_CONFIG_DIR).TrimEnd('\', '/') } else { Pt-Join $PtHome '.claude' }
$PtCodex   = if ($env:CODEX_HOME) { [IO.Path]::GetFullPath($env:CODEX_HOME).TrimEnd('\', '/') } else { Pt-Join $PtHome '.codex' }
$PtGemini  = Pt-Join $PtHome '.gemini'
$PtMark    = '<!-- My AI: start'                       # how we find them again, also when a later version says the rest of that line another way
$PtStart   = $PtMark + '. Forge put these lines here. They point to the file with this person''s own words. Write in that file, not between these marks. -->'
$PtCheck   = '(?m)^<!-- My AI: check ([0-9A-F]+ [0-9]+)( new)? -->$'      # hash and size of the lines around it (the Mac script has its own kind), and "new" when the file was not there before us
$PtEnd     = '<!-- My AI: end -->'
$PtSaved   = 'Saved from the starter'
$PtSha     = New-Object Security.Cryptography.SHA256CryptoServiceProvider
$PtPhrases = Pt-Join $PtClaude 'skills' 'forge-starter' 'cold-start' 'always-on' 'other-tools.md'
$PtOlder   = Pt-Join $PtClaude 'rules' 'my-claude'       # where version 1.1.0 kept their words. Claude Code reads it by itself, other tools have to be told
$PtTools   = @('claude', 'codex', 'antigravity')
$PtUtf8    = New-Object Text.UTF8Encoding($false)
$PtRaw     = [Text.Encoding]::GetEncoding(28591)       # one byte is one character, so what is theirs comes out exactly as it went in
$PtBom     = $PtRaw.GetString([byte[]](0xEF, 0xBB, 0xBF))

function Pt-Name([string]$t) { switch ($t) { 'claude' { 'Claude Code' } 'codex' { 'ChatGPT Codex' } 'antigravity' { 'Google Antigravity' } } }
function Pt-Dir([string]$t) { switch ($t) { 'claude' { $PtClaude } 'codex' { $PtCodex } 'antigravity' { $PtGemini } } }
function Pt-Read([string]$p) {         # also when another program has it open
  $s = [IO.File]::Open($p, [IO.FileMode]::Open, [IO.FileAccess]::Read, ([IO.FileShare]'ReadWrite, Delete'))
  try { $m = New-Object IO.MemoryStream; $s.CopyTo($m); return $PtRaw.GetString($m.ToArray()) } finally { $s.Dispose() }
}
function Pt-CanRead([string]$p) { try { [void](Pt-Read $p); return $true } catch { return $false } }
function Pt-File([string]$t) {         # the one file this tool reads in every chat
  switch ($t) {
    'claude' { return (Pt-Join $PtClaude 'rules' 'my-claude' 'my-ai.md') }
    'codex' {                          # with both, Codex reads only the first
      $o = Pt-Join $PtCodex 'AGENTS.override.md'; if ([IO.File]::Exists($o) -and (New-Object IO.FileInfo($o)).Length -gt 0) { return $o }
      return (Pt-Join $PtCodex 'AGENTS.md')
    }
    'antigravity' { return (Pt-Join $PtGemini 'AGENTS.md') }
    default { throw 'say claude, codex or antigravity.' }
  }
}
function Pt-Files([string]$t) {        # every file of this tool that may hold our lines. Codex has two of them
  if ($t -eq 'codex') { return @((Pt-Join $PtCodex 'AGENTS.override.md'), (Pt-Join $PtCodex 'AGENTS.md')) }
  return @(Pt-File $t)
}
function Pt-IsLink([string]$p) {       # OneDrive's own files also carry the "reparse" mark, and those are not links
  if (-not (Test-Path -LiteralPath $p)) { return $false }
  $i = Get-Item -LiteralPath $p -Force
  return [bool]($i.PSObject.Properties['LinkType'] -and $i.LinkType -and $i.LinkType -ne 'HardLink')
}
function Pt-Pointed([string]$p) {      # one we cannot read is not known to hold our lines
  if (-not [IO.File]::Exists($p)) { return $false }
  try { return ((Pt-Read $p).IndexOf($PtMark, [StringComparison]::Ordinal) -ge 0) } catch { return $false }
}
function Pt-OursIn([string]$p) { return (-not (Pt-IsLink $p) -and (Pt-Pointed $p)) }
function Pt-HasOlder {
  if (-not [IO.Directory]::Exists($PtOlder) -or (Pt-IsLink $PtOlder)) { return $false }
  return (@(Get-ChildItem -LiteralPath $PtOlder -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -eq '.md' -and $_.Name -ne 'my-ai.md' -and -not $_.Name.StartsWith('.') }).Count -gt 0)
}
function Pt-Base([string]$base) {      # where My AI is: the place we were given, or the one in the record
  if ($base) { return $base }
  $r = Pt-Join $PtClaude 'forge-starter' 'receipt.txt'
  if ([IO.File]::Exists($r)) { foreach ($l in [IO.File]::ReadAllLines($r, $PtUtf8)) { if ($l.StartsWith('home_base=')) { return $l.Substring(10) } } }
  return ''
}
function Pt-Core([string]$base) {      # the folder with the file that holds their words
  $base = Pt-Base $base
  if (-not $base) { throw 'the record does not say where My AI is. Say it again with --my-ai and its full path. Nothing was changed.' }
  if (-not [IO.File]::Exists((Pt-Join $base 'AGENTS.md'))) { throw "there is no AGENTS.md in $base. Nothing was changed." }
  return $base
}
function Pt-Lines([string]$t, [string]$base) {      # Claude Code takes the file in by itself. Any other tool is told to read it
  $f = Pt-Join $base 'AGENTS.md'
  if ($t -eq 'claude') {
    return @($PtStart, ('@' + $f.Replace('\', '/').Replace(' ', '\ ')), '',
      "If the words of that file are not above or below this line, read it before you answer: ``$f``", $PtEnd)
  }
  $also = @(); if (Pt-HasOlder) { $also = @('Some of their words are in this folder, from an earlier setup. Read every file in it too, and follow it:', '', $PtOlder, '') }
  return @($PtStart, 'This person keeps their own instructions for every AI tool in one file. Before your first answer in each chat, read all of',
    'it and follow it, as if it were written here:', '', $f, '',
    'The folder that file is in is their My AI folder. A file named without a folder, such as "Working notes.md", is in there. What',
    'you save for them goes in there too, also when this chat is open in another folder.', '') + $also + @(
    'If this second file is there, read it too. It says what to do when they say "log that", "fix it", "leave a note for next',
    'time", "set me up" or "undo Forge":', '', $PtPhrases, $PtEnd)
}
function Pt-CheckOf([string]$block) {  # hash and size of these lines, whatever the line ends, and without the check itself
  $l = @($block.Replace("`r", '').Split([char]10) | Where-Object { $_ -notmatch $PtCheck }); $b = $PtRaw.GetBytes(($l -join "`n") + "`n")
  return ([BitConverter]::ToString($PtSha.ComputeHash($b)).Replace('-', '').Substring(0, 16) + ' ' + $b.Length)
}
function Pt-Block([string]$raw) {      # our lines as they are in the file, from mark to mark. Nothing when the end mark is not there any more
  $s = $raw.IndexOf($PtMark, [StringComparison]::Ordinal); if ($s -lt 0) { return '' }
  $e = $raw.IndexOf($PtEnd, $s, [StringComparison]::Ordinal); if ($e -lt 0) { return '' }
  $again = $raw.IndexOf($PtMark, $s + 1, [StringComparison]::Ordinal); if ($again -ge 0 -and $again -lt $e) { return '' }      # a second start before the end: the first has lost its end, and what is between them may be theirs
  return $raw.Substring($s, $e + $PtEnd.Length - $s)
}
function Pt-Touched([string]$block) {  # did someone write between our marks?
  $m = [regex]::Match($block.Replace("`r", ''), $PtCheck); return (-not $m.Success -or $m.Groups[1].Value -ne (Pt-CheckOf $block))
}
function Pt-WasNew([string]$block) { return [regex]::Match($block.Replace("`r", ''), $PtCheck).Groups[2].Success }      # was the file not there before us?
function Pt-Keep([string]$wrote, [string]$f, [string]$n, [string]$base) {      # put it all in My AI as it stands, never over anything. Says where, or nothing when there is no My AI
  $base = Pt-Base $base; if (-not $base -or -not [IO.Directory]::Exists($base)) { return '' }
  for ($k = 1; $k -lt 99; $k++) {
    $dir = Pt-Join $base $PtSaved; if ($k -gt 1) { $dir = Pt-Join $dir "$k" }; $to = Pt-Join $dir "Lines in $n.md"
    $same = $false; if ([IO.File]::Exists($to)) { try { $same = [string]::Equals((Pt-Read $to), $wrote, [StringComparison]::Ordinal) } catch { } }      # we were stopped right after saving it
    if (-not $same -and ([IO.File]::Exists($to) -or [IO.Directory]::Exists($to))) { continue }
    try { [void][IO.Directory]::CreateDirectory($dir) } catch { continue }
    try { if (-not $same) { [IO.File]::WriteAllBytes($to, $PtRaw.GetBytes($wrote)) } } catch { throw "could not save what someone wrote between our lines in $f. That file is as it was." }
    return "SAVED FIRST: $to (someone wrote between our lines in $f. This is all of it, as it was)"
  }
  throw "could not make a place in $base for what someone wrote between our lines in $f. That file is as it was."
}
function Pt-NoPlace([string]$f) { return "LEFT ALONE: someone wrote between our lines in $f, and there is no My AI folder to keep that in." }
function Pt-Without([string]$raw) {    # the file with our lines taken out. Nothing when the end mark is not there any more
  $s = $raw.IndexOf($PtMark, [StringComparison]::Ordinal); $e = $raw.IndexOf($PtEnd, $s, [StringComparison]::Ordinal)
  if ($e -lt 0) { return $null }
  $e += $PtEnd.Length
  if ($e -lt $raw.Length -and $raw[$e] -eq "`r") { $e++ }; if ($e -lt $raw.Length -and $raw[$e] -eq "`n") { $e++ }
  return ($raw.Substring(0, $s) + $raw.Substring($e))
}
function Pt-Apart([string]$raw) {      # the file taken apart, also when our lines are in it twice: what is theirs, and our lines that someone wrote in
  $a = @{ Theirs = $raw; Wrote = ''; New = $true; Whole = $true }      # New only when all of them say so. Not Whole when an end mark is not there any more
  while ($a.Theirs.IndexOf($PtMark, [StringComparison]::Ordinal) -ge 0) {
    $b = Pt-Block $a.Theirs; if (-not $b) { $a.Whole = $false; break }
    if (-not (Pt-WasNew $b)) { $a.New = $false }; if (Pt-Touched $b) { $a.Wrote += $b + "`n" }
    $a.Theirs = [string](Pt-Without $a.Theirs)
  }
  return $a
}
function Pt-ReadOnly([string]$p) { return ([IO.File]::Exists($p) -and (New-Object IO.FileInfo($p)).IsReadOnly) }
function Pt-SetReadOnly([string]$p, [bool]$on) { (New-Object IO.FileInfo($p)).IsReadOnly = $on }
function Pt-Save([string]$raw, [string]$p) {      # all of it or none of it. One they made read-only stays so
  $part = "$p.forge-part"; $had = [IO.File]::Exists($p); $shut = Pt-ReadOnly $p
  for ($try = 1; ; $try++) {           # a virus scan or OneDrive can hold a file for a moment
    try {
      [IO.File]::WriteAllBytes($part, $PtRaw.GetBytes($raw))
      if ($shut) { Pt-SetReadOnly $p $false }
      if ([IO.File]::Exists($p)) { [IO.File]::Replace($part, $p, [NullString]::Value) } else { [IO.File]::Move($part, $p) }
      if ($shut) { try { Pt-SetReadOnly $p $true } catch { } }
      return
    } catch {
      if ($try -lt 5) { Start-Sleep -Milliseconds 300; continue }
      if ($had -and -not [IO.File]::Exists($p)) { throw "could not finish writing $p. All of it is in $part." }      # never delete the only one there is
      try { [IO.File]::Delete($part) } catch { }; if ($shut) { try { Pt-SetReadOnly $p $true } catch { } }
      throw "could not write $p. It is as it was. Close anything that has it open, then say it again."
    }
  }
}
function Pt-PutIn([string]$f, [string]$t, [string]$base) {      # our lines on top of file $f
  $n = Pt-Name $t; $dir = [IO.Path]::GetDirectoryName($f)
  if ((Pt-IsLink $f) -or (Pt-IsLink $dir)) { return "LEFT ALONE: $f is behind a link to somewhere else, so it is not ours to change." }
  if ([IO.Directory]::Exists($f)) { return "LEFT ALONE: $f is not a plain text file." }
  $had = [IO.File]::Exists($f); $was = ''
  if ($had) { if (-not (Pt-CanRead $f)) { return "LEFT ALONE: this computer does not let us read $f." }; $was = Pt-Read $f }
  if ($was.Length -ge 2 -and (([int]$was[0] -eq 0xFF -and [int]$was[1] -eq 0xFE) -or ([int]$was[0] -eq 0xFE -and [int]$was[1] -eq 0xFF))) { return "LEFT ALONE: $f is not a plain text file." }
  $theirs = $was; $wrote = ''; $isNew = -not $had
  if ($was.IndexOf($PtMark, [StringComparison]::Ordinal) -ge 0) {
    $a = Pt-Apart $was; if (-not $a.Whole) { return "LEFT ALONE: our lines in $f were changed, so we do not know where they end." }
    $theirs = $a.Theirs; $wrote = $a.Wrote; $isNew = $a.New
  }
  # On top, so that a long file is never cut off before our lines. After a byte order mark, if there is one.
  $l = @(Pt-Lines $t $base); $check = Pt-CheckOf ($PtRaw.GetString($PtUtf8.GetBytes($l -join "`n"))); if ($isNew) { $check += ' new' }
  $l = @($l[0], "<!-- My AI: check $check -->") + $l[1..($l.Count - 1)]
  $ours = $PtRaw.GetString($PtUtf8.GetBytes(($l -join "`n") + "`n")); $front = ''
  if ($theirs.StartsWith($PtBom, [StringComparison]::Ordinal)) { $front = $PtBom; $theirs = $theirs.Substring(3) }
  $new = $front + $ours + $theirs
  if ($had -and [string]::Equals($new, $was, [StringComparison]::Ordinal)) { return "ALREADY ON: $n ($f)" }
  if ($wrote) { $kept = Pt-Keep $wrote $f $n $base; if (-not $kept) { return (Pt-NoPlace $f) }; $kept }
  try { [void][IO.Directory]::CreateDirectory($dir) } catch { throw "could not make the folder for $f. Nothing was changed." }
  Pt-Save $new $f
  return "ON: $n ($f)"
}
function Pt-On([string]$t, [string]$base) {
  $first = Pt-File $t; $base = Pt-Core $base
  if ($t -ne 'claude' -and -not [IO.Directory]::Exists((Pt-Dir $t))) { return "NOT HERE: $(Pt-Name $t) is not on this computer ($(Pt-Dir $t) is not there)." }
  Pt-PutIn $first $t $base
  foreach ($f in @(Pt-Files $t)) { if ($f -ne $first -and (Pt-OursIn $f)) { Pt-PutIn $f $t $base } }
}
function Pt-Off([string]$t, [bool]$quiet, [string]$base) {
  $n = Pt-Name $t; if (-not $n) { throw 'say claude, codex or antigravity.' }; $hits = $false
  foreach ($f in @(Pt-Files $t)) {
    if ([IO.File]::Exists($f) -and -not (Pt-IsLink $f) -and -not (Pt-CanRead $f)) { $hits = $true; "LEFT ALONE: this computer does not let us read $f."; continue }
    if (-not (Pt-OursIn $f)) { continue }
    $hits = $true; $a = Pt-Apart (Pt-Read $f)
    if (-not $a.Whole) { "LEFT ALONE: our lines in $f were changed, so we do not know where they end."; continue }
    if ($a.Wrote) { $kept = Pt-Keep $a.Wrote $f $n $base; if (-not $kept) { Pt-NoPlace $f; continue }; $kept }
    if ($a.Theirs.Length -or -not $a.New) { Pt-Save $a.Theirs $f }
    else { try { if (Pt-ReadOnly $f) { Pt-SetReadOnly $f $false }; [IO.File]::Delete($f) } catch { throw "could not take our lines out of $f. Close anything that has it open, then say it again." } }
    "OFF: $n ($f)"
  }
  if (-not $hits -and -not $quiet) { "NOT ON: $n" }
}
function Pt-List { foreach ($t in $PtTools) { foreach ($f in @(Pt-Files $t)) { if (Pt-OursIn $f) { "$(Pt-Name $t): $f" } } } }
function Pt-Changed {                  # the ones among them where someone wrote between our marks
  foreach ($t in $PtTools) { foreach ($f in @(Pt-Files $t)) { if ((Pt-OursIn $f) -and (Pt-Apart (Pt-Read $f)).Wrote) { "$(Pt-Name $t): $f" } } }
}
function Pt-Paths {                    # the files our lines are in, and the ones we cannot read now: a program may have those to itself
  foreach ($t in $PtTools) { foreach ($f in @(Pt-Files $t)) { if ((Pt-OursIn $f) -or ([IO.File]::Exists($f) -and -not (Pt-IsLink $f) -and -not (Pt-CanRead $f))) { $f } } }
}
function Pt-Refresh([string]$base) {   # Claude Code, and every other tool that already read My AI
  Pt-On 'claude' $base
  foreach ($t in 'codex', 'antigravity') { if (@(Pt-Files $t | Where-Object { Pt-OursIn $_ }).Count) { Pt-On $t $base } }
}

if ($MyInvocation.InvocationName -ne '.') {
  try { [Console]::OutputEncoding = $PtUtf8 } catch { }
  try {
    $ptVerb = 'list'; if ($args.Count) { $ptVerb = [string]$args[0] }
    $ptTool = ''; $ptBase = ''
    for ($i = 1; $i -lt $args.Count; $i++) {
      $w = [string]$args[$i]
      if ($w -eq '--my-ai') {
        $i++; if ($i -ge $args.Count) { throw '--my-ai needs a path after it. Nothing was changed.' }
        $ptBase = ([string]$args[$i]).TrimEnd('\', '/'); $ptFull = if ($PtSep -eq '\') { '^([A-Za-z]:[\\/]|\\\\[^\\/])' } else { '^/' }      # with its drive: Windows also takes \folder and C:folder, and those depend on where we are
        if ($ptBase -notmatch $ptFull) { throw '--my-ai needs the full path of a folder. Nothing was changed.' }
      } elseif ($ptTool) { throw 'one tool at a time. Nothing was changed.' } else { $ptTool = $w }
    }
    & { switch ($ptVerb) {
      'on'      { Pt-On $ptTool $ptBase }
      'off'     { if ($ptTool -eq 'all') { foreach ($t in $PtTools) { Pt-Off $t $true $ptBase } } else { Pt-Off $ptTool $false $ptBase } }
      'list'    { Pt-List }
      'changed' { Pt-Changed }
      'refresh' { Pt-Refresh $ptBase }
      'lines'   { $l = @(Pt-Lines 'other' (Pt-Core $ptBase)); $l[1..($l.Count - 2)] }
      default   { throw 'say on, off, list, changed, refresh or lines.' }
    } } | ForEach-Object { if ($null -ne $_) { [Console]::Out.WriteLine([string]$_) } }      # line by line, so that what was done is told also when the next thing fails
  } catch { [Console]::Out.WriteLine("STOPPED: $($_.Exception.Message)"); exit 1 }
}
