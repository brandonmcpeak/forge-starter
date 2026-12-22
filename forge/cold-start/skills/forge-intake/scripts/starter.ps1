# release: core
# starter.ps1: put the Forge starter in, look at it, or take it out. Windows.
# The Mac twin is starter.sh. Keep the two in step: same words in, same words out, same record.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File starter.ps1 install | status | finish | undo [--stop-following] [--put-back PATH]...
#   undo keeps their words, and their AI tools keep following them through a few lines each (connect.ps1). --stop-following takes those out
#   With install, status or undo: --my-ai PATH    the person has just said that this folder is their My AI (they moved it)
#   With install:     --new-my-ai     they want a new, empty one instead
#
# Works in the PowerShell that comes with Windows (5.1). No Python, Node or Git, and nothing is downloaded.
# Three kinds of thing, never mixed:
#   OURS    the plugin folder, one always-loaded note, the record folder
#   THEIRS  .claude\rules\my-claude and the "My AI" folder. Nothing here ever deletes a file of theirs. If they want
#           their words gone, undo tells them which folders to drag to the Recycle Bin, and they do it themselves
#   OTHERS  everything else in .claude: read to make the list. Only --put-back changes any of it
# When it is not sure that something is ours, it leaves it alone, or moves it into My AI, and says so. It never guesses.
# My AI is the folder at the recorded place. One that only looks like it may be a copy they made: it is named, never used.
# Plain ASCII on purpose: Windows PowerShell 5.1 misreads anything else in a script file.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2

$Sep       = [string][IO.Path]::DirectorySeparatorChar
if (-not [IO.File]::Exists([IO.Path]::Combine($PSScriptRoot, 'connect.ps1'))) { [Console]::Out.WriteLine('STOPPED: the starter folder is incomplete: connect.ps1 is missing. Unzip it again. Nothing was changed.'); exit 1 }
. ([IO.Path]::Combine($PSScriptRoot, 'connect.ps1'))      # what points their AI tools at My AI: every function that starts with Pt
# These two stand in for PowerShell's own, which stop with an error when a path is on a disk that is not there now.
function Join-Path([string]$a, [string]$b) {
  if ($Sep -eq '\') { $a = $a.Replace('/', '\'); $b = $b.Replace('/', '\') }
  return ($a.TrimEnd('\', '/') + $Sep + $b.TrimStart('\', '/'))
}
function Split-Path([switch]$Parent, [switch]$Leaf, [string]$p) {
  if ($Sep -eq '\') { $p = $p.Replace('/', '\') }
  $q = $p.TrimEnd('\', '/'); $i = $q.LastIndexOf([char]$Sep)
  if ($Leaf) { return $q.Substring($i + 1) }
  if ($i -lt 0) { return '' }                          # nothing is above the top of a disk
  $up = $q.Substring(0, $i); if ($up -eq '' -or $up.EndsWith(':')) { return ($up + $Sep) }
  return $up
}
$HomeDir   = [Environment]::GetFolderPath('UserProfile')
if ($env:FORGE_TEST_HOME) { $HomeDir = $env:FORGE_TEST_HOME }
$ClaudeDir = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HomeDir '.claude' }
$ClaudeDir = [IO.Path]::GetFullPath($ClaudeDir).TrimEnd('\', '/')
$Skills    = Join-Path $ClaudeDir 'skills'
$Rules     = Join-Path $ClaudeDir 'rules'
$Plugin    = Join-Path $Skills 'forge-starter'
$Other     = Join-Path $Skills 'forge'                 # a Forge put in another way, such as a developer's own
$Synced    = Join-Path $Skills 'synced'                # the app's own copy of the skills in their Claude account: left out
$Note      = Join-Path $Rules 'forge-starter.md'
$Words     = Join-Path $Rules 'my-claude'
$State     = Join-Path $ClaudeDir 'forge-starter'
$Receipt   = Join-Path $State 'receipt.txt'            # how things were before. Its last line is end=ok, or it is not whole
$Shipped   = Join-Path $State 'shipped.txt'            # every file we put in the plugin folder: hash, size, path
$Ever      = Join-Path $State 'ours.txt'               # the same for every version that may be in incoming or old. Only there while an install is under way
$Aside     = Join-Path $State 'not-ours'               # files of theirs that were in the way of an install, until My AI can take them
$Pages     = Join-Path $State 'pages.txt'              # and the pages we wrote elsewhere: hash, size, short name
$Originals = Join-Path $State 'originals'
$Mark      = '.made-by-forge'
$Page      = 'What Forge added.md'
$Left      = 'What is left.md'
$Saved     = 'Saved from the starter'
$OldPage   = "11D320246C39A4AAE3795579D5B7294FCC5380C5980910227A17AFB7C94B2E4D`t1139"      # AGENTS.md as version 1.1.0 put it in that folder, then called My Claude: hash, size
$ListName  = 'files.txt'                               # every file that came in the zip: checksum, size, sha256, path. Made by build_starter.py
$LookedIn  = 'in Documents, on the Desktop, in the home folder, in OneDrive or in iCloud Drive'      # where Others looks when asked to look wide
$Junk      = @('.DS_Store', 'desktop.ini', 'Thumbs.db')
# Every place in .claude where Forge, or something made with it, can write.
$Watched   = @('skills', 'rules', 'agents', 'hooks', 'commands', 'rules-conditional', 'logs', 'forge-track', 'rules-audit', 'aiops',
               'learning-loops', 'services', 'memory', '.forge-intake', 'CLAUDE.md', 'AGENTS.md', 'settings.json')
$OwnFiles  = @('CLAUDE.md', 'AGENTS.md', 'settings.json')      # the ones we keep a copy of from the first day
$Src       = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot (Join-Path '..' (Join-Path '..' (Join-Path '..' '..')))))
$Src       = $Src.TrimEnd('\', '/')
$Utf8      = New-Object Text.UTF8Encoding($false)
$Sha       = New-Object Security.Cryptography.SHA256CryptoServiceProvider
$AnyCase   = [StringComparison]::OrdinalIgnoreCase
$script:Base   = ''                                    # the My AI folder
$script:Asked  = ''                                    # the folder the person has just said is their My AI
$script:Fresh  = $false                                # they want a new one
$script:NotFound = ''                                  # a My AI that was not there any more when a new one was made
$script:HasOurs = $null                                # does the plugin folder hold a file of ours? Looked up once
$script:Unseen = @()                                   # folders that could not be listed
$script:Points = @()                                   # what connecting said
$script:Alone  = @()                                   # what we did not remove, because it is not surely ours

try { [Console]::OutputEncoding = $Utf8 } catch { }
# Windows will not remove a folder that a running program is sitting in, so step out of the chat's folder first.
try { Set-Location -LiteralPath $HomeDir; [Environment]::CurrentDirectory = $HomeDir } catch { }

# Straight to the screen, so a message is never swallowed when one function reads the result of another.
function Say([string]$t) { [Console]::Out.WriteLine($t) }
function Say-All($lines, [string]$front) { foreach ($l in @($lines)) { Say ($front + $l) } }
function Fail([string]$t) { [Console]::Out.WriteLine("STOPPED: $t"); exit 1 }
function Today { return (Get-Date -Format 'yyyy-MM-dd') }
function There([string]$p) { if (-not $p) { return $false }; try { return (Test-Path -LiteralPath $p) } catch { return $true } }      # cannot tell: say it is still there
function Is-Dir([string]$p) { if (-not $p) { return $false }; try { return (Test-Path -LiteralPath $p -PathType Container) } catch { return $false } }
function Is-File([string]$p) { if (-not $p) { return $false }; try { return (Test-Path -LiteralPath $p -PathType Leaf) } catch { return $false } }
function Read-Lines([string]$p) { if (Is-File $p) { [IO.File]::ReadAllLines($p, $Utf8) } }
function Write-Lines([string]$p, $lines) { [IO.File]::WriteAllLines($p, [string[]]@($lines), $Utf8) }
function Make-Folder([string]$p) { if (-not (Is-Dir $p)) { [void][IO.Directory]::CreateDirectory($p) } }
function Same([string]$x, [string]$y) { return [string]::Equals($x.TrimEnd('\', '/'), $y.TrimEnd('\', '/'), $AnyCase) }
function Is-Inside([string]$p, [string]$dir) { return ($p.TrimEnd('\', '/') + $Sep).StartsWith($dir.TrimEnd('\', '/') + $Sep, $AnyCase) }
function Rel([string]$full, [string]$dir) { return $full.Substring($dir.Length + 1) }
function As-Set($lines) {
  $set = New-Object 'System.Collections.Generic.HashSet[string]' -ArgumentList ([StringComparer]::OrdinalIgnoreCase)
  foreach ($l in @($lines)) { if ($null -ne $l) { [void]$set.Add([string]$l) } }
  return , $set
}

# ---- the record ----
function State-Ours {                  # a folder of theirs may have the same name. And behind a link it is not ours to trust
  if (-not (Is-Dir $State) -or (Is-LinkAt $State)) { return $false }
  return ((Is-File (Join-Path $State $Mark)) -or @(Read-Lines $Receipt | Where-Object { $_.StartsWith('forge-starter-receipt=') }).Count -gt 0)
}
function Recorded([string]$p) { return ((Is-File $p) -and (State-Ours)) }      # a file of our record
function Got([string]$key) { if (Recorded $Receipt) { foreach ($l in @(Read-Lines $Receipt)) { if ($l.StartsWith("$key=")) { $l.Substring($key.Length + 1) } } } }
function First-Got([string]$key) { $all = @(Got $key); if ($all.Count) { return [string]$all[0] } return '' }
function Is-Whole {
  if (-not (Recorded $Receipt)) { return $false }
  $l = @(Read-Lines $Receipt)
  return ($l.Count -gt 1 -and $l[$l.Count - 1] -eq 'end=ok' -and @($l | Where-Object { $_.StartsWith('forge-starter-receipt=') }).Count -gt 0)
}
function Save-Receipt($lines) {        # all of it or none of it
  $part = "$Receipt.part"
  $once = As-Set @($lines | Where-Object { $_ -notmatch '^end=' }); $sorted = @($once | Sort-Object)
  Write-Lines $part ($sorted + 'end=ok')
  for ($try = 1; ; $try++) {           # a virus scan can hold a new file for a moment
    try { if (Is-File $Receipt) { [IO.File]::Replace($part, $Receipt, [NullString]::Value) } else { [IO.File]::Move($part, $Receipt) }; return }
    catch { if ($try -ge 5) { throw }; Start-Sleep -Milliseconds 300 }
  }
}

# ---- files and folders ----
function Is-Link($item) {              # a real link. OneDrive's own files also carry the "reparse" mark, and those are not links
  if (-not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { return $false }
  $t = $item.PSObject.Properties['LinkType']
  return ([bool]$t -and ($t.Value -eq 'Junction' -or $t.Value -eq 'SymbolicLink'))
}
function Is-LinkAt([string]$p) { return ((There $p) -and (Is-Link (Get-Item -LiteralPath $p -Force))) }
function Walk([string]$dir, [bool]$follow, [int]$links) {      # every file under a folder. One it cannot list is noted, not fatal
  $kids = @()
  try { $kids = @(Get-ChildItem -LiteralPath $dir -Force -ErrorAction Stop) } catch { $script:Unseen += $dir; return }
  foreach ($k in $kids) {
    if ($Junk -contains $k.Name) { continue }
    if (-not $k.PSIsContainer) { $k.FullName; continue }
    if (-not (Is-Link $k)) { Walk $k.FullName $follow $links }
    elseif (-not $follow) { $k.FullName }
    elseif ($links -lt 3) { Walk $k.FullName $follow ($links + 1) }
  }
}
function Files-In([string]$dir) { if (Is-Dir $dir) { @(Walk $dir $false 0) | Where-Object { $_ -notmatch '[\\/]__pycache__[\\/][^\\/]+\.pyc$' } | Sort-Object } }
function Empty-Dir([string]$dir) {
  if (-not (Is-Dir $dir)) { return $false }
  try { return (@(Get-ChildItem -LiteralPath $dir -Force -ErrorAction Stop | Where-Object { $Junk -notcontains $_.Name }).Count -eq 0) } catch { return $false }
}
function Remove-Once([string]$p) {     # a link is removed as a link: what it points at is never touched
  $i = Get-Item -LiteralPath $p -Force -ErrorAction Stop
  try { if ($i.Attributes -band [IO.FileAttributes]::ReadOnly) { $i.Attributes = $i.Attributes -bxor [IO.FileAttributes]::ReadOnly } } catch { }
  if (-not $i.PSIsContainer) { [IO.File]::Delete($p); return }
  if (-not (Is-Link $i)) { foreach ($k in @(Get-ChildItem -LiteralPath $p -Force -ErrorAction Stop)) { Remove-Once $k.FullName } }
  [IO.Directory]::Delete($p, $false)
}
function Remove-Tree([string]$p) {     # true when it is gone. A virus scan or OneDrive can hold a file for a moment, so try a few times
  if (-not $p) { Fail 'a folder name was empty, so nothing more was removed.' }
  for ($i = 1; $i -le 5; $i++) {
    if (-not (There $p)) { return $true }
    try { Remove-Once $p } catch { Start-Sleep -Milliseconds 300 }
  }
  return (-not (There $p))
}
function Move-Any([string]$from, [string]$to) {      # a folder cannot be moved to another drive, or while a program is looking into it. Then: copy, check, remove
  if (Is-File $from) { [IO.File]::Move($from, $to); return }
  try { [IO.Directory]::Move($from, $to) } catch {
    if (Is-LinkAt $from) { throw }
    Copy-Item -LiteralPath $from -Destination $to -Recurse -Force
    if (@(Walk $from $false 0).Count -ne @(Walk $to $false 0).Count) { throw "could not copy all of $from." }
    if (-not (Remove-Tree $from)) { throw "could not remove all of $from. A full copy is at $to." }
  }
}
function Is-Held([string]$f) {         # does a program have this file open, so that it cannot be removed? Giving a file its own name changes nothing
  if (-not (Is-File $f)) { return $false }
  for ($i = 1; $i -le 4; $i++) {
    try { [IO.File]::Move($f, $f); return $false } catch { $e = $_.Exception.GetBaseException().HResult -band 0xFFFF; if ($e -ne 32 -and $e -ne 33) { return $false } }
    Start-Sleep -Milliseconds 250
  }
  return $true
}
function Stop-IfHeld($files, [string]$head, [string]$what) {      # Windows will not remove an open file, so look before anything is touched
  $h = @($files | Where-Object { Is-Held $_ }); if (-not $h.Count) { return }
  Say $head; Say-All @($h | Select-Object -First 20) '  '
  Fail "a program has those open. Nothing was $what. Close it, then say it again."
}
function Prune($made) {                # remove folders the starter made, deepest first, and only when nothing is in them
  foreach ($d in @($made | Sort-Object { $_.Length } -Descending)) { if ((Empty-Dir $d) -and -not (Is-LinkAt $d)) { [void](Remove-Tree $d) } }
}

# ---- is it ours? ----
function Real-Plugin { return ((Is-Dir $Plugin) -and -not (Is-LinkAt $Plugin)) }      # never look inside a link: what it points at is the person's
function Kit-Here {
  $m = Join-Path $Plugin '.claude-plugin/plugin.json'
  if (-not (Real-Plugin) -or -not (Is-File $m) -or -not (Is-File (Join-Path $Plugin 'cold-start/skills/forge-intake/scripts/starter.ps1'))) { return $false }
  try { return ([IO.File]::ReadAllText($m, $Utf8) -match '"name"\s*:\s*"forge"') } catch { return $false }
}
function Our-Plugin {                  # our kit, or a folder that still holds at least one file exactly as we shipped it, or no file at all
  if (-not (Real-Plugin)) { return $false }
  if (Kit-Here) { return $true }
  if (-not (Recorded $Shipped)) { return $false }
  if ($null -eq $script:HasOurs) {
    $ours = As-Set (Read-Lines $Shipped); $script:HasOurs = (@(Files-In $Plugin).Count -eq 0)
    foreach ($l in @(List-Files $Plugin)) { if ($ours.Contains($l)) { $script:HasOurs = $true; break } }
  }
  return $script:HasOurs
}
function Note-Here {
  if (-not (Is-File $Note) -or (Is-LinkAt $Note)) { return $false }
  try { return [IO.File]::ReadAllText($Note, $Utf8).Contains('Forge starter note') } catch { return $false }
}
function In-Place { return ((Recorded $Receipt) -or (Kit-Here) -or (Note-Here)) }
function As-Written([string]$name, [string]$p) {      # is this page still the way we wrote it?
  return ((Recorded $Pages) -and (Is-File $p) -and (@(Read-Lines $Pages) -contains ((Hash-Of $p) + "`t" + $name)))
}
function Wrote([string]$name, [string]$p) {           # remember how we wrote it
  if (-not (State-Ours)) { return }
  $l = @(Read-Lines $Pages | Where-Object { -not $_.EndsWith("`t$name") }); $l += (Hash-Of $p) + "`t" + $name
  Write-Lines $Pages $l
}
function Put-Page([string]$name, [string]$p, [string]$t) {      # write a page of ours. Known as ours before it is there, so also when we are cut off right after
  $b = $Utf8.GetBytes($t)
  if (State-Ours) { Write-Lines $Pages (@(Read-Lines $Pages) + ([BitConverter]::ToString($Sha.ComputeHash($b)).Replace('-', '') + "`t" + $b.Length + "`t" + $name)) }
  [IO.File]::WriteAllBytes($p, $b); Wrote $name $p
}
function As-Text($lines) { return ((@($lines) -join [Environment]::NewLine) + [Environment]::NewLine) }
function Half-Done {                   # an install that was cut off while copying
  if ((In-Place) -or (There $Plugin) -or -not (State-Ours)) { return $false }
  return ((Is-Dir (Join-Path $State 'incoming')) -or (Is-File "$Receipt.part"))
}

# ---- the My AI folder ----
function Mark-Base { Write-Lines (Join-Path $script:Base $Mark) @('The Forge starter made this folder.', "made_for=$script:Base", "made_by=$ClaudeDir") }
function Marked([string]$dir) {        # without the mark this very setup wrote, a folder is somebody's own, whatever its name
  try { return ([bool]$dir -and (@(Read-Lines (Join-Path $dir $Mark)) -contains "made_by=$ClaudeDir") -and (Can-List $dir)) } catch { return $false }      # one we cannot read
}
function Can-Write([string]$dir) {
  if (-not (Is-Dir $dir)) { return $false }
  $probe = Join-Path $dir ('.forge-' + [Guid]::NewGuid().ToString('N'))
  try { [IO.File]::WriteAllText($probe, 'x'); [IO.File]::Delete($probe); return $true } catch { return $false }
}
function Pick-HomeBase {               # Documents when we may write there, else the home folder. Never a folder that is already there.
  $root = Documents
  if (-not (Can-Write $root)) { $root = $HomeDir }
  $n = 1; $b = Join-Path $root 'My AI'
  while (There $b) { $n++; $b = Join-Path $root "My AI $n" }
  return $b
}
function Documents { if ($env:FORGE_TEST_HOME) { return (Join-Path $HomeDir 'Documents') } return [Environment]::GetFolderPath('MyDocuments') }
function Folders-In([string]$up, [string]$like) {
  if (Is-Dir $up) { foreach ($d in @(Get-ChildItem -LiteralPath $up -Directory -ErrorAction SilentlyContinue)) { if ($d.Name -like $like) { $d.FullName } } }
}
function Home-Base {                   # where it is: the place the person just named, or the recorded one. Never a folder that only looks like it
  if ($script:Asked) { return $script:Asked }
  $b = First-Got 'home_base'; if ($b -and (Marked $b)) { return $b }
  if ($b) { return $b }                # it is not there
  $own = @(foreach ($d in @(@(Folders-In (Documents) 'My AI*') + @(Folders-In $HomeDir 'My AI*') + @(Folders-In (Documents) 'My Claude*') + @(Folders-In $HomeDir 'My Claude*') | Sort-Object -Unique)) {      # no record: the folder whose own mark says that this is its place
    if ((Marked $d) -and -not (Is-LinkAt $d) -and @(Read-Lines (Join-Path $d $Mark)) -contains "made_for=$d") { $d } })
  if ($own.Count -eq 1) { return $own[0] }
  return (Pick-HomeBase)
}
function Was-Made {                    # was there really a folder at the recorded place?
  $b = First-Got 'home_base'; return ([bool]$b -and (As-Set (Got 'base_made')).Contains($b))
}
function Names-In([string]$d) { return (@(Get-ChildItem -LiteralPath $d -Force -ErrorAction Stop | ForEach-Object { $_.Name } | Sort-Object) -join '|') }
function Same-Folder([string]$x, [string]$y) {      # also when it is spelled another way: a short name, or a link higher up. Then both were made in the same instant and hold the same things
  if (Same $x $y) { return $true }
  if (-not (Is-Dir $x) -or -not (Is-Dir $y)) { return $false }
  try { return ([IO.Directory]::GetCreationTimeUtc($x).Ticks -eq [IO.Directory]::GetCreationTimeUtc($y).Ticks -and (Names-In $x) -eq (Names-In $y)) } catch { return $false }
}
function Holds([string]$dir, [string]$p) { for ($d = $p; $d; $d = Split-Path -Parent $d) { if (Same-Folder $dir $d) { return $true } }; return $false }      # is $p this folder, or somewhere in it?
function Real-Path([string]$p) {       # with every link on the way replaced by the place it points at
  try {
    for ($n = 0; $n -lt 9; $n++) {
      $d = $p; while ($d -and -not (Is-LinkAt $d)) { $d = Split-Path -Parent $d }
      if (-not $d) { break }
      $to = [string]@((Get-Item -LiteralPath $d -Force).Target)[0]; if (-not $to) { break }
      $to = $to -replace '^\\(\?\?|\\\?)\\', ''; if (-not [IO.Path]::IsPathRooted($to)) { $to = Join-Path (Split-Path -Parent $d) $to }
      $p = $to.TrimEnd('\', '/') + $p.Substring($d.Length)
    }
  } catch { }
  return $p
}
function Big-Folder([string]$p) {      # the home folder, Documents, the Desktop, a cloud folder, or any folder that holds one of them, or a whole disk: never My AI, even with our mark in it
  $big = @($HomeDir, $ClaudeDir, (Documents), $env:OneDrive, $env:OneDriveCommercial, $env:OneDriveConsumer)
  foreach ($k in 'OneDrive*', 'Dropbox*', 'Google Drive*', 'iCloudDrive') { $big += @(Folders-In $HomeDir $k) }
  foreach ($k in 'Documents', 'Desktop', 'Downloads', 'Pictures', 'Music', 'Videos', 'AppData') { $big += Join-Path $HomeDir $k }
  foreach ($k in 'Desktop', 'MyDocuments', 'MyPictures', 'MyMusic', 'MyVideos') { $big += [Environment]::GetFolderPath($k) }
  $real = Real-Path $p
  foreach ($x in $big) { if ($x -and ((Holds $p $x) -or (Holds $real (Real-Path $x)))) { return $true } }
  return (Same $p ([IO.Path]::GetPathRoot($p)))
}
function Others([bool]$wide) {         # folders that carry this setup's mark but are not at Base: My AI, moved, or a copy they made. Only the person can tell
  $b = First-Got 'home_base'; $all = @(Folders-In (Documents) '*')      # OneDrive may have moved Documents since
  if ($b) { $all += @(Folders-In (Split-Path -Parent $b) '*') }
  if ($wide) {
    $places = @((Join-Path $HomeDir 'Documents'), (Join-Path $HomeDir 'Desktop'), [Environment]::GetFolderPath('Desktop'), $HomeDir)
    foreach ($k in 'OneDrive*', 'iCloudDrive') { $places += @(Folders-In $HomeDir $k) }
    foreach ($up in $places) { $all += @(Folders-In $up '*') }
  }
  else { $all += @(Folders-In $HomeDir 'My AI*') + @(Folders-In $HomeDir 'My Claude*') }
  foreach ($d in @($all | Sort-Object -Unique)) { if ((Marked $d) -and -not (Is-LinkAt $d) -and -not (Same $d $script:Base) -and -not (Big-Folder $d)) { $d } }
}
function Where-Is($found) {            # My AI is not at its place: say so, and name what could be it
  if (Was-Made) { Say "MY AI IS NOT WHERE IT WAS: $(First-Got 'home_base')" }
  Say-All $found 'COULD BE IT, OR A COPY THEY MADE: '
}
function Named([string]$given) {       # --my-ai: the person has just said that this folder is the one
  $no = 'Nothing was changed.'; $p = $given; if ($Sep -eq '\') { $p = $p.Replace('/', '\') }; $p = $p.TrimEnd('\', '/'); $q = $p + $Sep
  if (-not $p -or -not [IO.Path]::IsPathRooted($p)) { Fail "--my-ai needs the full path of a folder. $no" }
  if ($q.Contains($Sep + '..' + $Sep) -or $q.Contains($Sep + '.' + $Sep) -or $q.LastIndexOf($Sep + $Sep) -gt 0) { Fail "that path is not plain: $given. $no" }
  $full = ''; try { $full = [IO.Path]::GetFullPath($p) } catch { }
  if (-not (Same $p $full)) { Fail "that path is not plain: $given. $no" }      # a dot at the end, or no drive in front: Windows opens it, but it is not the name of a folder
  if (-not (Is-Dir $p) -or (Is-LinkAt $p) -or -not (Marked $p)) { Fail "$given does not carry this setup's mark, so it is not a My AI folder we made. $no" }
  if (Big-Folder $p) { Fail "$given holds much more than My AI, so it is not a folder to name here. $no" }
  $b = First-Got 'home_base'
  if ($b -and (Marked $b)) {
    if (-not (Same $b $p)) { Fail "My AI is at $b, where it belongs, so $given is a copy. $no They can put a copy in the Recycle Bin themselves." }
    $p = $b
  }
  $script:Asked = $p
}
function Can-List([string]$d) { try { foreach ($x in [IO.Directory]::EnumerateFileSystemEntries($d)) { break }; return $true } catch { return $false } }
function Cannot-Look {                 # the folder in the way, when this computer does not let us look at My AI
  $p = $script:Asked; if (-not $p) { $p = First-Got 'home_base' }
  if (-not $p) { return '' }
  $d = $p; while ($d -and -not (Is-Dir $d)) { $d = Split-Path -Parent $d }
  if ($d -and -not (Can-List $d)) { return $d }
  $m = Join-Path $p $Mark; if ((Is-File $m) -and (Hash-Of $m).StartsWith('unreadable')) { return $p }
  return ''
}
function Stop-IfBlocked {
  $x = Cannot-Look; if (-not $x) { return }
  Fail "this computer does not let Claude look into $x, so nobody can see what is in My AI. Nothing was changed. To switch it back on: right-click that folder, choose Properties, then Security, and check that you may read it. Then say it again."
}
function Base-Lines {                  # what the record says about where it is
  $old = First-Got 'home_base'; "home_base=$script:Base"
  if ($old -and -not (Same $old $script:Base)) { "was_base=$old" }
}
function Made-Base { Save-Receipt (@(Read-Lines $Receipt) + "base_made=$script:Base") }      # from now on, a My AI that is not there was moved or deleted

function Bases { return , (As-Set @(@(Got 'home_base') + @(Got 'was_base') + $script:Base | Where-Object { $_ })) }      # every place My AI has had
function Ours-At([string]$b) {         # not a folder of their own, or a copy, that sits there now
  if (-not (Is-Dir $b)) { return $true }
  return ((Same $b $script:Base) -and (Marked $b))
}

# ---- what is in .claude that is neither ours nor theirs ----
function Hash-Of([string]$f) {
  try {
    $s = [IO.File]::Open($f, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
    try { return ([BitConverter]::ToString($Sha.ComputeHash($s)).Replace('-', '') + "`t" + $s.Length) } finally { $s.Dispose() }
  } catch { return "unreadable`t0" }
}
function List-Watched {                # hash TAB size TAB path
  foreach ($w in $Watched) {
    $p = Join-Path $ClaudeDir $w; $found = @()
    if (Is-File $p) { $found = @($p) } elseif (Is-Dir $p) { $found = @(Walk $p $true 0) }
    foreach ($f in $found) {
      if ((Same $f $Note) -or (Is-Inside $f $Plugin) -or (Is-Inside $f $Words) -or (Is-Inside $f $Synced)) { continue }
      (Hash-Of $f) + "`t" + (Rel $f $ClaudeDir)
    }
  }
}
function Path-Of([string]$line) { return $line.Split("`t")[2] }
function Is-Blind([string]$r, $blind) { foreach ($b in @($blind)) { if ($b -and (Is-Inside $r $b)) { return $true } }; return $false }      # was hidden on the first day
function Since {                       # what differs from the day the starter first went in
  $r = @{ New = @(); Changed = @(); Before = @() }
  if (-not (Is-Whole)) { return $r }
  $now = @(List-Watched); $before = @(Got 'before')
  $r.Before = @($before | ForEach-Object { Path-Of $_ })
  $beforePaths = As-Set $r.Before; $nowLines = As-Set $now
  $blind = @(Got 'blind')              # what is in these now is not new, it was only hidden on the first day
  $r.New = @($now | ForEach-Object { Path-Of $_ } | Where-Object { -not $beforePaths.Contains($_) -and -not (Is-Blind $_ $blind) } | Sort-Object)
  $r.Changed = @($before | Where-Object { -not $nowLines.Contains($_) } | ForEach-Object { Path-Of $_ } | Sort-Object)
  return $r
}
function In-Claude($paths) { foreach ($p in @($paths)) { Join-Path $ClaudeDir $p } }

# ---- what is theirs inside what is ours ----
function List-Files([string]$dir) {    # hash, size and path of every file in a folder
  foreach ($f in @(Files-In $dir)) { $h = Hash-Of $f; if (-not $h.StartsWith('unreadable')) { $h + "`t" + (Rel $f $dir) } }
}
function Zip-Lines([string]$from, [string]$front) {      # hash, size and path of every file the zip brought whose path starts with this
  foreach ($l in @(Read-Lines (Join-Path $from $ListName))) {
    $x = $l.Split([char[]]@(' '), 4)
    if ($x.Count -eq 4 -and $x[3].StartsWith($front, [StringComparison]::Ordinal)) { $x[2].ToUpperInvariant() + "`t" + $x[1] + "`t" + $x[3].Substring($front.Length).Replace('/', $Sep) }
  }
}
function Cut-Short([string]$f, [string]$name) {      # is this a copy of our file that stopped part way? Then it is the beginning of ours, with nothing or only empty bytes after it
  $from = Join-Path $Src $name; if ((Is-LinkAt $f) -or -not (Is-File $from)) { return $false }
  try {
    $a = [IO.File]::ReadAllBytes($f); $b = [IO.File]::ReadAllBytes($from); if ($a.Length -gt $b.Length) { return $false }
    $i = 0; while ($i -lt $a.Length -and $a[$i] -eq $b[$i]) { $i++ }
    while ($i -lt $a.Length -and $a[$i] -eq 0) { $i++ }
    return ($i -eq $a.Length)
  } catch { return $false }
}
function Held {                        # files of theirs in the record's own work folders: incoming and old are ours to empty, but only of what is ours
  if (-not (State-Ours)) { return }
  $ours = As-Set (@(Zip-Lines $Src 'forge/') + ((Hash-Of (Join-Path $Src $ListName)) + "`t" + $ListName) + @(Read-Lines $Shipped) + @(Read-Lines $Ever))
  foreach ($w in 'incoming', 'old', 'not-ours') {
    $d = Join-Path $State $w
    if ((Is-LinkAt $d) -or (Is-File $d)) { $d; continue }
    foreach ($f in @(Files-In $d)) {
      $r = Rel $f $d
      if ($w -ne 'not-ours' -and -not (Is-LinkAt $f) -and $ours.Contains((Hash-Of $f) + "`t" + $r)) { continue }
      if ($w -ne 'incoming' -or -not (Cut-Short $f $r)) { $f }
    }
  }
}
function Keep-Held {                   # an install empties those folders before My AI is there to save anything in. So put theirs beside them first
  foreach ($f in @(Held)) {
    if (Is-Inside $f $Aside) { continue }
    $to = Free-Place $Aside (Rel $f $State)
    try { Move-Any $f $to } catch { Fail "could not move $f, a file of theirs, out of the way. Nothing else was changed." }
  }
}
function Work-Files {                  # not behind a link: that is a folder of theirs
  if (State-Ours) { foreach ($w in 'incoming', 'old', 'not-ours') { $d = Join-Path $State $w; if (-not (Is-LinkAt $d)) { Files-In $d } } }
}
function Extras {                      # files in the starter's own folder that are not exactly as we shipped them, ones in our work folders, and our note if it was changed
  if ((Our-Plugin) -and (Recorded $Shipped)) {
    $ours = As-Set (Read-Lines $Shipped)
    foreach ($f in @(Files-In $Plugin)) { $l = (Hash-Of $f) + "`t" + (Rel $f $Plugin); if (-not $ours.Contains($l)) { $f } }
  }
  Held
  if ((Note-Here) -and -not (As-Written 'note' $Note)) { $Note }
}
function Inside-Name([string]$f) {     # what to call it once it is saved
  if (Is-Inside $f $Plugin) { return (Rel $f $Plugin) }; if (Same $f $Note) { return (Split-Path -Leaf $f) }
  foreach ($d in $Aside, $State) { if ((Is-Inside $f $d) -and -not (Same $f $d)) { return (Join-Path 'the record folder' (Rel $f $d)) } }
  return (Rel $f $ClaudeDir)
}
function Free-Place([string]$dir, [string]$name) {      # a place in this folder for something with this name, never over anything
  for ($n = 1; $n -lt 99; $n++) {
    $to = Join-Path $dir $name; if ($n -gt 1) { $to = Join-Path (Join-Path $dir "$n") $name }
    if (There $to) { continue }
    try { Make-Folder (Split-Path -Parent $to); return $to } catch { }
  }
  Fail "could not make a place for $name in $dir. The starter is still in place."
}
function Make-Base { if (-not (Marked $script:Base)) { $script:Base = Pick-HomeBase; Make-Folder $script:Base; Mark-Base } }      # somewhere to put what is theirs, when My AI is gone
function Set-Aside([string]$from, [string]$name, [bool]$copy) {      # into My AI, never over anything. Says where
  Make-Base
  $to = Free-Place (Join-Path $script:Base $Saved) $name
  try { if ($copy) { [IO.File]::Copy($from, $to) } else { Move-Any $from $to } }
  catch { Fail "could not save $from first. The starter is still in place. $($_.Exception.GetBaseException().Message)" }
  return $to
}
function Save-Extras {                 # move what is theirs into My AI before the starter's folder is replaced or removed
  if ((Kit-Here) -and -not (Recorded $Shipped)) {
    $to = Set-Aside $Plugin 'the whole starter folder' $false
    Say "MOVED INTO MY AI: $to (the whole starter folder. The list of what we put in it is gone, so nothing in it was deleted)"
  }
  $n = 0
  foreach ($f in @(Extras)) {
    $to = Set-Aside $f (Inside-Name $f) $false; $n++
    if ($n -le 20) { Say "MOVED INTO MY AI: $to (added, or not the way we wrote it)" }
  }
  if ($n -gt 20) { Say "MOVED INTO MY AI: $($n - 20) more, in $(Join-Path $script:Base $Saved)" }
  if ((State-Ours) -and (Is-Dir $Aside) -and -not (Is-LinkAt $Aside) -and -not @(Files-In $Aside).Count) { [void](Remove-Tree $Aside) }
}
function Save-Page([string]$name, [string]$p) {      # a page of ours in My AI that was changed is theirs now
  if ((Is-File $p) -and -not (As-Written $name $p)) { $to = Set-Aside $p (Split-Path -Leaf $p) $false; Say "MOVED INTO MY AI: $to (not the way we wrote it)" }
}
function Only-Ours {                    # what points Claude Code at My AI, with nothing of theirs in it, also not between our marks
  $p = Pt-File 'claude'; if (-not (Pt-Pointed $p) -or (Is-LinkAt $p)) { return $false }
  $raw = Pt-Read $p; return ((Pt-Without $raw) -eq '' -and -not (Pt-Touched (Pt-Block $raw)))
}
function Their-Words {                 # files in my-claude that were not there before the starter
  $old = As-Set (Got 'before_words'); [void]$old.Add('my-ai.md.forge-part'); if (Only-Ours) { [void]$old.Add('my-ai.md') }
  if (Is-LinkAt $Words) { return }      # a link: what it points at is theirs, and so is the link
  $blind = @(Got 'blind')
  foreach ($f in @(Files-In $Words)) { if (-not $old.Contains((Rel $f $Words)) -and -not (Is-Blind (Rel $f $ClaudeDir) $blind)) { $f } }
}
function New-WordsLink { return ((Is-LinkAt $Words) -and -not (As-Set (Got 'before_words')).Contains('(a link)')) }
function Old-Words {                   # and the ones that were. Never ours to take
  foreach ($f in @(Got 'before_words')) { $p = $Words; if ($f -ne '(a link)') { $p = Join-Path $Words $f }; if (There $p) { $p } }
}
function Theirs {                      # every file that holds the person's own words. Needs Base.
  Their-Words
  if (Marked $script:Base) {
    $skip = @(Join-Path $script:Base $Mark); $p = Join-Path $script:Base $Page; $l = Join-Path $script:Base $Left
    if (As-Written 'page' $p) { $skip += $p }; if (As-Written 'left' $l) { $skip += $l }
    foreach ($f in @(Files-In $script:Base)) { if ($skip -notcontains $f) { $f } }
  }
  Extras
}

# ---- install ----
function Missing-Levels([string]$dir) { $d = $dir; while ($d -and -not (Is-Dir $d)) { $d; $d = Split-Path -Parent $d } }
function Filled([string]$from) { return [IO.File]::ReadAllText($from, $Utf8).Replace('{{MY_AI}}', $script:Base) }
function Choose-Base {                 # sets Base and NotFound: the folder the person named, the recorded one, or a new one. Asks when only they can tell
  $known = First-Got 'home_base'
  if ($script:Fresh) { if ($known -and (Marked $known)) { Fail "My AI is at $known already. Nothing was changed." } }
  elseif ($script:Asked) { $script:Base = $script:Asked; return }
  elseif ($known -and (Marked $known)) { $script:Base = $known; return }
  else {
    $script:Base = $known; $was = Was-Made; $found = @(Others $was)
    if ($known -and -not $found.Count -and (Empty-Dir $known) -and -not (Is-LinkAt $known)) { return }      # an earlier install stopped just before the mark
    if ($was -or $found.Count) {
      Where-Is $found
      Fail 'only they can tell which folder is theirs, so ask them. Nothing was changed. Then say it again with --my-ai and the full path of their folder, or with --new-my-ai to make a new, empty one.'
    }
  }
  if (Was-Made) { $script:NotFound = $known }
  $script:Base = Pick-HomeBase
}
function Place-Base {                  # the folder itself, its mark, and that it is there now
  Make-Folder $script:Base; Mark-Base; Made-Base
  Make-Folder (Join-Path $script:Base 'Problem log'); Make-Folder (Join-Path $script:Base 'Handoffs')
}
function Write-Pages([string]$from) {  # our note and the first pages in My AI, from this starter folder
  $kit = Join-Path $from 'cold-start'
  Put-Page 'note' $Note (Filled (Join-Path (Join-Path $kit 'always-on') 'forge-starter.md'))
  # An older setup keeps its folder, its name and every word. Only our own old AGENTS.md, with not a letter changed, makes place for the new one
  $first = Join-Path $script:Base 'AGENTS.md'
  if ((Is-File $first) -and -not (Is-LinkAt $first) -and (Hash-Of $first) -eq $OldPage) { [IO.File]::WriteAllText($first, (Filled (Join-Path (Join-Path $kit 'home-base') 'AGENTS.md')), $Utf8) }
  foreach ($f in 'AGENTS.md', 'CLAUDE.md', 'Working notes.md') {
    $to = Join-Path $script:Base $f; if (-not (There $to)) { [IO.File]::WriteAllText($to, (Filled (Join-Path (Join-Path $kit 'home-base') $f)), $Utf8) }
  }
  $p = Join-Path $script:Base $Left; Save-Page 'left' $p; if (Is-File $p) { [IO.File]::Delete($p) }
  $script:Points = @()                 # Claude Code reads My AI, and so does every tool that did
  try { Pt-Refresh $script:Base | ForEach-Object { $script:Points += $_ } } catch { Say-All $script:Points ''; throw }
}
function Point-At {                    # the starter is in already, but My AI is somewhere else now, or a new one is wanted
  if (-not (Is-Whole)) { Fail 'the record of how things were before is damaged or gone. Say "undo Forge" first, then set up again. Nothing was changed.' }
  if ((There $Note) -and -not (Note-Here)) { Fail "something else is already at $Note. Nothing was changed. If it is theirs, they can move or rename it, then say it again." }
  Stop-IfHeld (@($Note) + @(Pt-Paths)) 'COULD NOT REPLACE:' 'changed'
  Choose-Base
  $l = @(Read-Lines $Receipt | Where-Object { $_ -notmatch '^(home_base|end)=' }) + @(Base-Lines)
  foreach ($n in 'Problem log', 'Handoffs') { $l += @(Missing-Levels (Join-Path $script:Base $n) | ForEach-Object { "made_dir=$_" }) }
  Save-Receipt $l; Place-Base
  if ((Note-Here) -and -not (As-Written 'note' $Note)) { $to = Set-Aside $Note (Split-Path -Leaf $Note) $false; Say "MOVED INTO MY AI: $to (not the way we wrote it)" }
  Write-Pages $Plugin; Say "MY AI FOLDER: $script:Base"; Say-All $script:Points ''
}
function Do-Install($given) {
  if (@($given).Count) { Fail 'install takes only --my-ai and a path, or --new-my-ai. Nothing was changed.' }
  $manifest = Join-Path (Join-Path $Src '.claude-plugin') 'plugin.json'
  $kit = Join-Path $Src 'cold-start'
  $noteFrom = Join-Path (Join-Path $kit 'always-on') 'forge-starter.md'
  if (-not (Is-File $manifest) -or -not (Is-File $noteFrom)) { Fail 'the starter folder is incomplete. Unzip it again. Nothing was changed.' }
  if (Is-File (Join-Path $Src (Join-Path 'forge' (Join-Path 'assets' 'local-setup.txt')))) { Fail 'this is the folder Forge is developed in, not the starter. Nothing was changed.' }
  if (There $Other) { Fail "another Forge is already here: $Other. Nothing was changed." }
  foreach ($p in $Plugin, $Note, $State) { if (Is-LinkAt $p) { Fail "$p is a link to somewhere else, so it is not ours to change. Nothing was changed." } }
  if ((Is-Dir $Plugin) -and (Same $Src $Plugin)) { Say 'ALREADY INSTALLED'; if ($script:Asked -or $script:Fresh) { Point-At } else { Do-Status }; return }
  $zip = @(Zip-Lines $Src 'forge/'); if (-not $zip.Count) { Fail "the starter folder is incomplete: $ListName is missing. Unzip it again. Nothing was changed." }
  foreach ($l in $zip) { if (-not (Is-File (Join-Path $Src (Path-Of $l)))) { Fail "the starter folder is incomplete: $(Path-Of $l) is missing. Unzip it again. Nothing was changed." } }
  $listAt = Join-Path $Src $ListName; $zip += (Hash-Of $listAt) + "`t" + $ListName; $zipPaths = As-Set @($zip | ForEach-Object { Path-Of $_ })
  Stop-IfHeld (@(Files-In $Plugin) + $Note + @(Work-Files) + @(Pt-Paths)) 'COULD NOT REPLACE:' 'changed'
  $whole = Is-Whole
  if (-not $whole) {
    if ((Recorded $Receipt) -or (Kit-Here)) { Fail 'the record of how things were before is damaged or gone. Say "undo Forge" first, then set up again. Nothing was changed.' }
    if ((There $State) -and -not (State-Ours) -and -not (Empty-Dir $State)) { Fail "something else is already at $State. Nothing was changed. If it is theirs, they can move or rename it, then set up again." }
  }
  if ((There $Plugin) -and (-not $whole -or -not (Our-Plugin))) { Fail "something else is already at $Plugin. Nothing was changed." }
  if ((There $Note) -and -not (Note-Here)) { Fail "something else is already at $Note. Nothing was changed. If it is theirs, they can move or rename it, then say it again." }

  if (-not $script:Fresh) { Stop-IfBlocked }
  $was = 'INSTALLED'; $lines = @(); $hadState = Is-Dir $State; $markAt = Join-Path $State $Mark; $hadMark = Is-File $markAt
  Choose-Base
  if ($whole) {                        # "before" always means before the first time, also after an undo
    if (Is-Dir $Plugin) { $was = 'UPDATED' }
    $lines += @(Read-Lines $Receipt | Where-Object { $_ -notmatch '^(version|updated|removed|home_base|end)=' })
    $lines += @(Base-Lines); $lines += "updated=$(Today)"
  } else {
    $lines += 'forge-starter-receipt=2'; $lines += "installed=$(Today)"; $lines += "home_base=$script:Base"
    if ((Is-Dir $Words) -and (Is-Link (Get-Item -LiteralPath $Words -Force))) { $lines += 'before_words=(a link)' }
    else { $lines += @(Files-In $Words | ForEach-Object { 'before_words=' + (Rel $_ $Words) }) }
    $script:Unseen = @(); $lines += @(List-Watched | ForEach-Object { "before=$_" })
    $lines += @($script:Unseen | ForEach-Object { 'blind=' + (Rel $_ $ClaudeDir) })
  }
  $lines += "came_from=$Src"
  $lines += 'version=' + [regex]::Match([IO.File]::ReadAllText($manifest, $Utf8), '"version"\s*:\s*"([^"]*)"').Groups[1].Value
  $made = @(foreach ($d in @($State, $Skills, $Words, (Join-Path $script:Base 'Problem log'), (Join-Path $script:Base 'Handoffs'))) { Missing-Levels $d })
  $lines += @($made | ForEach-Object { "made_dir=$_" })

  Keep-Held
  # Bring everything in beside the real places first. If that fails, take it back out and nothing has changed.
  $incoming = Join-Path $State 'incoming'
  try {
    Make-Folder $State; Write-Lines $markAt @('The Forge starter made this folder.')
    $all = As-Set ($zip + @(Read-Lines $Shipped) + @(Read-Lines $Ever)); Write-Lines $Ever @($all | Sort-Object)
    if (-not (Remove-Tree $incoming)) { throw 'an earlier copy is in the way.' }
    foreach ($r in $zipPaths) {      # only what came in the zip is ours. Anything else in that folder stays where it is
      $f = Join-Path $Src $r; $to = Join-Path $incoming $r; Make-Folder (Split-Path -Parent $to); [IO.File]::Copy($f, $to, $true)
      $h = Hash-Of $f; if ($h.StartsWith('unreadable') -or $h -ne (Hash-Of $to)) { throw "$r did not arrive." }
    }
    $have = $zipPaths.Count
    Get-ChildItem -LiteralPath $incoming -Recurse -File -Force | Unblock-File -ErrorAction SilentlyContinue
    if (-not $whole) {
      foreach ($f in $OwnFiles) {
        $p = Join-Path $ClaudeDir $f; $to = Join-Path $Originals $f
        if ((Is-File $p) -and -not (Is-File $to)) { Make-Folder $Originals; Copy-Item -LiteralPath $p -Destination $to -Force }
      }
    }
  } catch {
    $why = $_.Exception.Message
    [void](Remove-Tree $incoming); if (-not (Is-Dir (Join-Path $State 'old'))) { [void](Remove-Tree $Ever) }; if (-not $hadMark) { [void](Remove-Tree $markAt) }
    if (-not $whole) { if (-not $hadState) { [void](Remove-Tree $State) }; Prune $made }
    Fail "could not copy the starter: $why Nothing was changed."
  }
  Save-Receipt $lines

  Place-Base; Make-Folder $Skills; Make-Folder $Words
  Save-Extras
  Write-Lines "$Shipped.part" $zip
  # The Claude app may be looking into the old folder. Then Windows will not rename it, but its files can still be taken out and put in.
  $old = Join-Path $State 'old'; [void](Remove-Tree $old)
  if (Is-Dir $Plugin) { try { [IO.Directory]::Move($Plugin, $old) } catch { if (-not (Remove-Tree $Plugin) -and @(Files-In $Plugin).Count) { Fail "could not replace all of $Plugin. Close anything that has it open, then run install again." } } }
  if (Is-File $Shipped) { [IO.File]::Delete($Shipped) }; [IO.File]::Move("$Shipped.part", $Shipped)
  try { if (There $Plugin) { throw 'copy' }; [IO.Directory]::Move($incoming, $Plugin) } catch {
    try { foreach ($f in @(Files-In $incoming)) { $to = Join-Path $Plugin (Rel $f $incoming); Make-Folder (Split-Path -Parent $to); [IO.File]::Copy($f, $to, $true) } }
    catch { Fail 'could not put the starter in place. Run install again, or undo.' }
    [void](Remove-Tree $incoming)
  }
  if (Remove-Tree $old) { [void](Remove-Tree $Ever) }
  Write-Pages $Src

  $before = @(Got 'before')
  Say "${was}: $have files."
  Say "MY AI FOLDER: $script:Base"; Say-All $script:Points ''
  if ($script:NotFound) { Say "NOT FOUND: their earlier My AI folder, once at $script:NotFound. This is a new, empty one." }
  Say-All @(Files-In $Src | Where-Object { -not $zipPaths.Contains((Rel $_ $Src)) } | Select-Object -First 20) 'NOT FROM THE ZIP, LEFT WHERE IT IS: '
  Say "THEIR OWN CLAUDE SETUP FROM BEFORE: $($before.Count) file(s)"
  Say-All @($before | Select-Object -First 20 | ForEach-Object { Path-Of $_ }) '  '
}

# ---- look ----
function Do-Status {
  $whole = Is-Whole
  foreach ($p in $Plugin, $Note, $State) { if (Is-LinkAt $p) { Say "NOT OURS, LEFT ALONE: $p (it is a link to somewhere else)" } }
  if (New-WordsLink) { Say "NOT OURS, LEFT ALONE: $Words (it is a link to somewhere else)" }
  if ((Real-Plugin) -and -not (Our-Plugin)) { Say "NOT OURS, LEFT ALONE: $Plugin (we did not put it there)" }
  if (-not (In-Place) -or ($whole -and -not (Our-Plugin))) {
    Say 'NOT INSTALLED: there is no Forge starter here.'
    if (There $Other) { Say "ANOTHER FORGE IS HERE: $Other" }
    if ((Half-Done) -or ($whole -and -not (First-Got 'removed'))) { Say "PART OF AN INSTALL IS HERE: $State (install finishes it, undo clears it)" }
    if (-not (Recorded $Receipt)) {
      if (-not (Is-LinkAt $Words) -and @(Files-In $Words).Count) { Say "RULES CLAUDE STILL FOLLOWS, PERHAPS FROM AN EARLIER SETUP: $Words" }
      $script:Base = ''; Say-All @(Others $false) 'MY AI FOLDER FROM AN EARLIER SETUP, OR A COPY: '; return
    }
    if (First-Got 'removed') { Say "REMOVED ON $(First-Got 'removed'). Their words were kept, and so was the record of how things were before: $State" }
  } else {
    if (-not $whole) { Say 'THE RECORD OF HOW THINGS WERE BEFORE IS DAMAGED OR GONE: undo still works.' }
    if ((Kit-Here) -and -not (Recorded $Shipped)) { Say "CANNOT TELL WHAT IS THEIRS IN: $Plugin (undo moves the whole folder into My AI)" }
    Say "OURS (the starter, version $(First-Got 'version'), added $(First-Got 'installed'))"
    if (Our-Plugin) { Say "  $Plugin" }; if (Note-Here) { Say "  $Note" }; if (State-Ours) { Say "  $State" }
  }
  $script:Base = Home-Base; $b = First-Got 'home_base'; $x = Cannot-Look
  if ($x) { Say "CANNOT LOOK INTO: $x (this computer does not let Claude in, so it cannot see what is in My AI)" }
  elseif (Marked $script:Base) {
    if (-not (Same $script:Base $b)) { Say "MY AI IS AT: $script:Base" }
    foreach ($d in @(Others $false)) { Say "ALSO HERE, LEFT ALONE: $d (a copy of My AI, or an earlier one)" }
  } else {
    if (Is-Dir $script:Base) { Say "NOT OURS, LEFT ALONE: $script:Base (it does not carry this setup's mark)" } elseif (-not (Was-Made)) { Say "MY AI IS NOT THERE: $script:Base" }
    Where-Is @(Others $true)
  }
  Say "THEIRS (the person's own words)"; Say-All @(Theirs) '  '
  Say 'READ MY AI (through a few lines of ours, in this file)'; Say-All @(Pt-List) '  '
  $mixed = @(Pt-Changed); if ($mixed.Count) { Say 'SOMEONE WROTE BETWEEN OUR LINES THERE (all of it goes into My AI before we change it)'; Say-All $mixed '  ' }
  $from = @(Old-Words); if ($from.Count) { Say 'THEIR RULES FROM BEFORE THE STARTER (never removed)'; Say-All $from '  ' }
  $s = Since
  Say 'MADE IN .claude SINCE THEN (by Forge at their request, or by something else)'; Say-All @(In-Claude $s.New) '  '
  Say 'THERE BEFORE, DIFFERENT NOW'; Say-All @(In-Claude $s.Changed) '  '
}
function Download-Says {               # may the folder they downloaded go? Only when everything in it came from the zip
  foreach ($s in (As-Set (@(Got 'came_from') + $Src))) {
    $listAt = Join-Path $s $ListName; if ((Same $s $Plugin) -or -not (Is-File $listAt)) { continue }
    $top = Split-Path -Parent $s; $front = ''; $listAs = 'forge' + $Sep + $ListName
    if (-not (Is-File (Join-Path $top 'START HERE.html')) -or (Split-Path -Leaf $s) -ne 'forge') { $top = $s; $front = 'forge/'; $listAs = $ListName }
    $zip = As-Set (@(Zip-Lines $s $front) + ((Hash-Of $listAt) + "`t" + $listAs)); $script:Unseen = @()
    $not = @(foreach ($f in @(Files-In $top)) {
      $r = Rel $f $top; if ($r -eq ('.claude' + $Sep + 'settings.local.json')) { continue }      # what the app writes there itself
      if ((Is-LinkAt $f) -or -not $zip.Contains((Hash-Of $f) + "`t" + $r)) { $f }
    })
    if ($script:Unseen.Count) { Say "COULD NOT LOOK AT ALL OF: $top"; continue }
    if (-not $not.Count) { Say "CAN BE DELETED: $top (the folder they downloaded: everything in it came from the zip)"; continue }
    Say "DO NOT DELETE YET: $top (these did not come from the zip, or were changed since)"; Say-All @($not | Select-Object -First 20) '  '
    if ($not.Count -gt 20) { Say "  and $($not.Count - 20) more" }
  }
}
function Do-Finish($given) {
  if (@($given).Count -or $script:Asked) { Fail 'finish takes nothing after it. Run install with --my-ai first. Nothing was changed.' }
  if (-not (Recorded $Receipt) -or -not (Our-Plugin)) { Fail 'the starter is not installed here.' }
  Stop-IfBlocked; $script:Base = Home-Base
  if (-not (Marked $script:Base)) {
    Where-Is @(Others $true)
    Fail "the My AI folder is not at $script:Base any more. Nothing was changed. Ask them where it is, then run install with --my-ai and its full path."
  }
  $pageAt = Join-Path $script:Base $Page; Save-Page 'page' $pageAt; $s = Since; $name = Split-Path -Leaf $script:Base      # an older setup has its own name for it
  $t = @('# What Forge added', '', "Added on $(First-Got 'installed'). The starter writes this page. Your words are in the other files.", '',
    '## Your words (yours to keep and change)', '')
  $t += @(Theirs | ForEach-Object { "- $_" })
  $t += @('', '## The AI tools that read them', ''); $t += @(Pt-List | ForEach-Object { "- $_" })
  $t += @('', "In each of those files, Forge put a few lines that point to ""AGENTS.md"" in your ""$name"" folder. The rest of the file is as it was.")
  $t += @('', '## The starter', '', 'Don''t delete these yourself: some of it would stay behind. Say "undo Forge" instead.', '', "- $Plugin", "- $Note", "- $State", '')
  if ($s.New.Count) { $t += @('## Made since then', ''); $t += @(In-Claude $s.New | ForEach-Object { "- $_" }); $t += '' }
  $t += @('The starter changed nothing else on this computer.', '',
    '## How to undo it', '',
    'Say "undo Forge" in a new chat, in any of the AI tools above. It removes the starter. It keeps your words, and a small record of how things were before.', '',
    '## What to try next', '',
    "Start a new chat and open the ""$name"" folder in it (in the Claude app: in the Code tab). Then try one of these:", '',
    '- "Log that": when your AI gets something wrong.',
    '- "Fix it": turns a logged problem into a standing rule.',
    '- "Leave a note for next time": saves where you stopped.',
    '- "I use another AI too": makes that one follow the same words.',
    '- "What can you do?": shows the rest of the kit, one piece at a time.')
  Put-Page 'page' $pageAt (As-Text $t)
  Say-All $t ''; Say ''; Download-Says
}

# ---- take it out ----
function Plain-Path([string]$p) {      # a plain path inside .claude, or stop
  $q = $p; if ($Sep -eq '\') { $q = $p.Replace('/', '\') }
  $q = $q.TrimEnd('\', '/')
  if ($q.Contains('..') -or $q.Contains($Sep + '.' + $Sep) -or $q.LastIndexOf($Sep + $Sep) -ge 0) { Fail "that path is not plain: $p. Nothing was changed." }
  if (-not (Is-Inside $q $ClaudeDir) -or (Same $q $ClaudeDir)) { Fail "only something inside $ClaudeDir can go here, not $p. Nothing was changed." }
  return $q
}
function Want-Back([string]$p) {       # a file to put back as it was on the day the starter first went in
  $q = Plain-Path $p
  if (Is-LinkAt $q) { Fail "$p is a link by now, so putting the original back would change another file. Nothing was changed." }
  if (-not (Recorded (Join-Path $Originals (Rel $q $ClaudeDir)))) { Fail "there is no saved original of $p. Nothing was changed." }
  return $q
}
function Put-Back($paths) {
  foreach ($p in @($paths)) {
    try { Copy-Item -LiteralPath (Join-Path $Originals (Rel $p $ClaudeDir)) -Destination $p -Force } catch { Fail "could not put $p back as it was. The starter and their words are still in place." }
    Say "PUT BACK: $p"
  }
}
function Made-Dirs {                   # folders the starter made, but none inside a My AI that is a link by now, or somebody else's
  $not = @(foreach ($b in (Bases)) { if ((Is-LinkAt $b) -or (-not (Ours-At $b) -and -not (Empty-Dir $b))) { $b } })
  foreach ($d in @(Got 'made_dir')) { if (@($not | Where-Object { Is-Inside $d $_ }).Count -eq 0) { $d } }
}
function Remove-Starter {              # the note, the page and the plugin folder. Not the record. What is not surely ours goes on the list Alone
  $script:Alone = @()
  if ((Note-Here) -and -not (Remove-Tree $Note)) { Fail "could not remove $Note. Close anything that has it open, then say it again." }
  if (There $Note) { $script:Alone += $Note }
  $p = Join-Path $script:Base $Page; if ((Marked $script:Base) -and (As-Written 'page' $p)) { [void](Remove-Tree $p) }
  if ((Our-Plugin) -and (Recorded $Shipped) -and -not (Remove-Tree $Plugin)) { Fail "could not remove all of $Plugin. Close anything that has it open, then say it again." }
  if (There $Plugin) { $script:Alone += $Plugin }
}
function Left-Alone { foreach ($p in $script:Alone) { Say "LEFT ALONE: $p (it is not ours to remove)" } }
function Clear-Originals {             # our copies of their own files. If the file itself has gone, our copy may be the last one: it stays
  if (Is-LinkAt $Originals) { $script:Alone += $Originals; return }      # what is behind a link is theirs, whatever its name
  foreach ($f in $OwnFiles) { $c = Join-Path $Originals $f; if ((Is-File $c) -and -not (Hash-Of (Join-Path $ClaudeDir $f)).StartsWith('unreadable')) { [void](Remove-Tree $c) } }
  if (Empty-Dir $Originals) { [void](Remove-Tree $Originals) }
}
function Clear-Half {                  # nothing of the person's was touched yet. A link is theirs: Held names it, it stays, and nobody looks behind it
  $script:Alone = @(Held); $inc = Join-Path $State 'incoming'
  if (-not (Is-LinkAt $inc)) {
    $up = @(foreach ($f in @(Files-In $inc)) {
      if ($script:Alone -contains $f) { continue }
      [void](Remove-Tree $f); $d = Split-Path -Parent $f; while (Is-Inside $d $inc) { $d; $d = Split-Path -Parent $d }
    })
    Prune @($up | Sort-Object -Unique)
  }
  if (-not $script:Alone.Count) { [void](Remove-Tree $inc) }      # what is left of it is empty folders
  foreach ($f in "$Receipt.part", $Ever) { if (Is-File $f) { [void](Remove-Tree $f) } }      # a folder with that name is not ours
  Clear-Originals; [void](Remove-Tree (Join-Path $State $Mark))
  if (Empty-Dir $State) { [void](Remove-Tree $State) }
  Say 'CLEARED: a half-finished install. The starter was never in, and nothing of theirs was touched.'; Left-Alone
}
function Only-Copies {                 # files of theirs that are gone by now, and that only our record still holds
  $t = ''; foreach ($f in $OwnFiles) { if ((Is-File (Join-Path $Originals $f)) -and (Hash-Of (Join-Path $ClaudeDir $f)).StartsWith('unreadable')) { $t += " It also holds the last copy of your $f, so look at that first." } }
  return $t
}
function Do-Undo($given) {
  if (Half-Done) { Clear-Half; return }
  if (-not (In-Place) -or ((Recorded $Receipt) -and -not (Our-Plugin) -and (First-Got 'removed'))) { Fail 'there is no Forge starter here. Nothing was changed.' }
  $stop = @($given) -contains '--stop-following'; $given = @(@($given) | Where-Object { $_ -ne '--stop-following' }); $back = @()
  for ($i = 0; $i -lt $given.Count; $i += 2) {
    if ($given[$i] -ne '--put-back' -or $i + 1 -ge $given.Count) { Fail 'undo takes only --stop-following, or --put-back and a path. Nothing was changed.' }
    $back += Want-Back ([string]$given[$i + 1])
  }
  $script:Base = Home-Base; $look = @($Note, (Join-Path $script:Base $Page), (Join-Path $script:Base $Left))
  if (Our-Plugin) { $look += @(Files-In $Plugin) }; $look += @(Work-Files); $mixed = @()
  if ($stop -or -not (Marked $script:Base)) { $look += @(Pt-Paths); $mixed = @(Pt-Changed) }
  Stop-IfHeld $look 'COULD NOT REMOVE:' 'changed'
  $shut = Cannot-Look
  if ($shut -and (($stop -and $mixed.Count) -or @(Extras).Count -or $back.Count -or ((Kit-Here) -and -not (Recorded $Shipped)))) { Stop-IfBlocked }      # something of theirs has to go into My AI first
  $found = $null; $noMark = ''; $gone = ''; if (-not $shut -and -not (Marked $script:Base)) { $found = @(Others $true); if (There $script:Base) { $noMark = $script:Base } elseif (Was-Made) { $gone = $script:Base } }
  Save-Extras; if (Marked $script:Base) { Save-Page 'page' (Join-Path $script:Base $Page) }
  foreach ($p in $back) { if (Is-File $p) { $to = Set-Aside $p (Split-Path -Leaf $p) $true; Say "COPIED INTO MY AI: $to ($p, as it was just now)" } }
  Put-Back $back; $s = Since; $made = @(Made-Dirs)
  if ($stop -or $gone) {                # with My AI gone, the lines point at nothing
    if ($mixed.Count) { Make-Base }
    try { foreach ($t in $PtTools) { Pt-Off $t $true $script:Base | ForEach-Object { Say $_ } } }
    catch { Say "STOPPED: $($_.Exception.Message)"; Say 'The starter is still in place.'; exit 1 }
  }
  if ((Is-Dir $Words) -and -not (Is-LinkAt $Words)) { $half = "$(Pt-File 'claude').forge-part"; if (Is-File $half) { [IO.File]::Delete($half) } }      # half of our own lines, from a time we were cut off
  $points = @(Pt-List); $mixed = @(Pt-Changed)      # what still reads their words, and where they wrote between our lines
  Remove-Starter; Prune $made

  $kept = @(); if (Marked $script:Base) { $kept += $script:Base }
  if ($shut) { $kept += "$script:Base (this computer does not let Claude look into $shut, so it was not touched)" }
  if (First-Got 'before_words') { $kept += @(Their-Words) } elseif (Is-Dir $Words) { $kept += $Words }
  $record = State-Ours
  if (Marked $script:Base) {           # only tells. A copy of this folder may carry it too, so it names no folder and asks for nothing
    $leftAt = Join-Path $script:Base $Left; Save-Page 'left' $leftAt
    $still = @(); if ($points.Count) { $still = @("- A few lines in each AI tool you connected, so that it still follows them: $(@($points | ForEach-Object { $_.Substring(0, $_.IndexOf(':')) } | Select-Object -Unique) -join ', ').") }
    Put-Page 'left' $leftAt (As-Text (@('# What is left', '',
      "The Forge starter was removed on $(Today). This page only tells you what stayed. There is nothing you need to do.", '',
      '- Your own words and rules, in your My AI folder.') + $still + @(
      '- Anything that was made or changed while the starter was in, such as a new skill.',
      '- Your chats, and what Claude noted from them. The Claude app keeps those.',
      '- A small record of how things were before the starter, so that nothing of yours is ever mistaken for ours.')))
  }
  if ($record) {
    foreach ($n in 'incoming', 'old', 'shipped.txt', 'ours.txt') { [void](Remove-Tree (Join-Path $State $n)) }      # a folder that turns up there later is not ours
    if (Is-Whole) {
      if (Marked $script:Base) { Mark-Base; Made-Base }
      Save-Receipt (@(Read-Lines $Receipt | Where-Object { $_ -notmatch '^(removed|home_base|end)=' }) + @(Base-Lines) + "removed=$(Today)")
    } elseif (Is-File $Receipt) {      # out of the way, so setup can start fresh
      $bad = Join-Path $State 'receipt-damaged.txt'; if (Is-File $bad) { [IO.File]::Delete($bad) }
      [IO.File]::Move($Receipt, $bad)
    }
  }
  Say 'REMOVED: the starter.'
  Say 'KEPT (their own words):'; Say-All $kept '  '
  if ($points.Count) { Say 'STILL READ MY AI (through a few lines, in this file):'; Say-All $points '  ' }
  if ($record) { Say 'KEPT (the record of how things were before, in case they come back):'; Say "  $State" }
  Left-Alone
  if ($noMark -and -not (Marked $noMark)) { Say "LEFT ALONE: $noMark (it does not carry this setup's mark)" }
  if ($null -ne $found) {
    if (-not (Marked $script:Base)) { Where-Is $found }      # else a new one had to be made just now, for what had to be saved
    else {
      if ($gone) { Say "NOT FOUND: their earlier My AI folder, once at $gone. The one there now is new, and holds only what had to be saved." }
      Say-All $found 'COULD BE IT, OR A COPY THEY MADE: '
    }
  }
  if ($s.New.Count) { Say 'ALSO KEPT (made since the starter went in):'; Say-All @(In-Claude $s.New) '  ' }
  if ($s.Changed.Count) { Say 'LEFT AS THEY ARE NOW (there before the starter, changed since):'; Say-All @(In-Claude $s.Changed) '  ' }
  Say 'TELL THEM (and never delete any of this for them, or offer to):'
  $at = $script:Base; if (Is-LinkAt $at) { $at = Real-Path $at }      # not the link: dragging that away would leave the words
  if ($gone) {
    $x = "It was not found $LookedIn. If you moved it, your words are still in it."      # what this computer does not show us may still be there
    if (@($found).Count) { $x = 'It could be a folder named above, moved there, or that is a copy. Your words are in the one you moved.' }
    Say "  Your own My AI folder is not at $gone any more, and nothing was done to it. $x"
  }
  if (Marked $script:Base) {
    if ($null -eq $found) { Say "  Your words are in My AI, at $at. If you want them gone too, drag that folder to the Recycle Bin yourself." }
    else { Say "  What had to be saved just now is in a new My AI folder, at $at. If you want it gone too, drag that folder to the Recycle Bin yourself." }
  }
  if (-not (Is-LinkAt $Words) -and @(Files-In $Words).Count) {
    $some = ''; if (First-Got 'before_words') { $some = ' Some of them were there before the starter.' }
    Say "  Claude still follows your rules, in $Words. To stop that, drag that folder to the Recycle Bin yourself.$some"
  }
  foreach ($x in $points) {
    $i = $x.IndexOf(': '); if ($x.StartsWith('Claude Code: ')) { continue }
    Say "  $($x.Substring(0, $i)) still follows your words too. To stop that, ask it to take out the lines between ""My AI: start"" and ""My AI: end"" in $($x.Substring($i + 2))$(if ($mixed -contains $x) { '. Something of your own is written between them: keep that first' })"
  }
  if ($record) { Say "  A small record of how things were before is in $State. If you want it gone too, drag that folder to the Recycle Bin yourself.$(Only-Copies)" }
}

$verb = if ($args.Count) { [string]$args[0] } else { 'status' }
$rest = @(); if ($args.Count -gt 1) { $rest = @($args[1..($args.Count - 1)]) }
$keep = @()
try {
  for ($i = 0; $i -lt $rest.Count; $i++) {      # take out what goes with any word, keep the rest in order
    $w = [string]$rest[$i]
    if ($w -eq '--my-ai') { $i++; if ($i -ge $rest.Count) { Fail '--my-ai needs a path after it. Nothing was changed.' }; Named ([string]$rest[$i]) }
    elseif ($w -eq '--new-my-ai') { if ($verb -ne 'install') { Fail '--new-my-ai goes with install only. Nothing was changed.' }; $script:Fresh = $true }
    else { $keep += $w; if ($w -eq '--put-back' -and $i + 1 -lt $rest.Count) { $i++; $keep += [string]$rest[$i] } }
  }
  switch ($verb) {
    'install'  { Do-Install $keep }
    'status'   { Do-Status }
    'finish'   { Do-Finish $keep }
    'undo'     { Do-Undo $keep }
    default    { Fail 'say install, status, finish or undo.' }
  }
} catch { Fail "$($_.Exception.Message) It may have stopped part way. Run status, then the same word again." }
