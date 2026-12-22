#!/bin/sh
# release: core
# starter.sh: put the Forge starter in, look at it, or take it out. Mac and Linux.
# The Windows twin is starter.ps1. Keep the two in step: same words in, same words out, same record.
#
#   sh starter.sh install      add the starter, or update it
#   sh starter.sh status       list what is ours, what is theirs, and what changed since
#   sh starter.sh finish       write the page "What Forge added.md" and print it
#   sh starter.sh undo [--stop-following] [--put-back PATH]...
#                              remove ours, keep the person's own words and the record of how things were before. Their AI tools keep
#                              following those words through a few lines each (connect.sh), unless --stop-following takes them out
#   With install, status or undo: --my-ai PATH    the person has just said that this folder is their My AI (they moved it)
#   With install:     --new-my-ai     they want a new, empty one instead
#
# Uses only what every Mac has. No Python, Node or Git, and nothing is downloaded.
# Three kinds of thing, never mixed:
#   OURS    the plugin folder, one always-loaded note, the record folder
#   THEIRS  ~/.claude/rules/my-claude/ and the "My AI" folder. Nothing here ever deletes a file of theirs. If they want
#           their words gone, undo tells them which folders to drag to the Trash, and they do it themselves
#   OTHERS  everything else in ~/.claude: read to make the list. Only --put-back changes any of it
# When it is not sure that something is ours, it leaves it alone, or moves it into My AI, and says so. It never guesses.
# My AI is the folder at the recorded place. One that only looks like it may be a copy they made: it is named, never used.
# Every delete names its folder as ${NAME:?}, so a name that is ever empty stops the script instead of widening the delete.
set -u
umask 022

CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"; CLAUDE_DIR="${CLAUDE_DIR%/}"
PLUGIN="$CLAUDE_DIR/skills/forge-starter"
OTHER="$CLAUDE_DIR/skills/forge"                    # a Forge put in another way, such as a developer's own
NOTE="$CLAUDE_DIR/rules/forge-starter.md"
WORDS="$CLAUDE_DIR/rules/my-claude"
STATE="$CLAUDE_DIR/forge-starter"
RECEIPT="$STATE/receipt.txt"                        # how things were before. Its last line is end=ok, or it is not whole
SHIPPED="$STATE/shipped.txt"                        # every file we put in the plugin folder: checksum, size, path
EVER="$STATE/ours.txt"                              # the same for every version that may be in incoming or old. Only there while an install is under way
PAGES="$STATE/pages.txt"                            # and the pages we wrote elsewhere: checksum, size, short name
MARK=".made-by-forge"
PAGE="What Forge added.md"
LEFT="What is left.md"
SAVED="Saved from the starter"
OLD_PAGE="1707587160 1139"                          # AGENTS.md as version 1.1.0 put it in that folder, then called My Claude: checksum, size
LIST="files.txt"                                    # every file that came in the zip: checksum, size, sha256, path. Made by build_starter.py
# Every place in ~/.claude where Forge, or something made with it, can write.
WATCHED="skills rules agents hooks commands rules-conditional logs forge-track rules-audit aiops learning-loops services memory .forge-intake CLAUDE.md AGENTS.md settings.json"
TAB="$(printf '\t')"
CLOUD="$HOME/Library/Mobile Documents/com~apple~CloudDocs"      # iCloud Drive
LOOKED="in Documents, on the Desktop, in the home folder or in iCloud Drive"      # where others looks when asked to look wide
FREE='Close anything that has it open, and in Finder choose File, then Get Info, and check that "Locked" is not ticked. Then say it again.'

HERE="$(cd "$(dirname "$0")" && pwd -P)"
SRC="$(cd "$HERE/../../../.." && pwd -P)"          # the plugin folder this script came in
POINT="$WORDS/my-ai.md"                             # what points Claude Code at My AI. connect.sh writes it, and the same for other tools
TMP="$(mktemp -d "${TMPDIR:-/tmp}/forge-starter.XXXXXX")" || { echo "STOPPED: no temporary space."; exit 1; }
trap 'rm -rf "${TMP:?}"' EXIT
NEW="$TMP/receipt"; MADE="$TMP/made"; : > "$MADE"; SAME=""; ASKED=""; FRESH=no

BASE=/
connect() { sh "$TMP/connect.sh" "$@" --my-ai "$BASE"; }      # a copy: undo may move the folder this script came in
say()  { printf '%s\n' "$*"; }
fail() { printf 'STOPPED: %s\n' "$*"; exit 1; }
{ [ -f "$HERE/connect.sh" ] && cp "$HERE/connect.sh" "$TMP/connect.sh" 2>/dev/null; } || fail "the starter folder is incomplete: connect.sh is missing. Unzip it again. Nothing was changed."
there() { [ -e "$1" ] || [ -L "$1" ]; }
pre()  { P="$1" awk '{print ENVIRON["P"] $0}'; }                       # put $1 in front of every line
less() { P="$1" awk '{print substr($0, length(ENVIRON["P"])+1)}'; }    # and take it off again
count() { wc -l < "$1" | tr -d ' '; }
has_line() { [ -f "$1" ] && grep -q -x -F "$2" "$1" 2>/dev/null; }
sum_of() { { cksum < "$1"; } 2>/dev/null | awk '{print $1, $2}'; }
state_ours() { [ ! -L "$STATE" ] && { [ -f "$STATE/$MARK" ] || grep -q '^forge-starter-receipt=' "$RECEIPT" 2>/dev/null; }; }      # a folder of theirs may have the same name
recorded() { [ -f "$1" ] && state_ours; }                              # a file of our record
got()  { recorded "$RECEIPT" && sed -n "s/^$1=//p" "$RECEIPT"; }
whole() { recorded "$RECEIPT" && [ "$(tail -n 1 "$RECEIPT")" = "end=ok" ] && grep -q '^forge-starter-receipt=' "$RECEIPT"; }
save_receipt() {     # all of it or none of it
  { LC_ALL=C sort -u "$NEW" | grep -v '^end='; say "end=ok"; } > "$RECEIPT.part" && mv -f "$RECEIPT.part" "$RECEIPT" || fail "could not save the record."
}
empty_dir() { [ -d "$1" ] && ls -A "$1" > "$TMP/ls" 2>/dev/null && ! grep -q -v -x '.DS_Store' "$TMP/ls"; }      # one we cannot look into is not empty
stop_if_locked() {   # a file with the "Locked" box ticked cannot be removed. Look before anything is touched. $1 heading, $2 what did not happen
  head="$1"; what="$2"; shift 2; for x; do there "$x" && find "$x" -flags +uchg 2>/dev/null; done > "$TMP/locked"; [ -s "$TMP/locked" ] || return 0
  say "$head"; head -20 "$TMP/locked" | pre "  "
  fail "those are locked. Nothing was $what. In Finder, click each one, choose File, then Get Info, and untick Locked. Then say it again."
}
tools_locked() {     # the same for the files of their AI tools that our lines are in
  connect list | sed 's/^[^:]*: //' > "$TMP/tool-files"; h="$1"; w="$2"; set --; while IFS= read -r f; do set -- "$@" "$f"; done < "$TMP/tool-files"
  stop_if_locked "$h" "$w" "$@"
}
files_in() { [ -d "$1" ] && find "$1" \( -type f -o -type l \) ! -name .DS_Store ! -path '*/__pycache__/*.pyc' 2>/dev/null | LC_ALL=C sort; return 0; }      # a link is listed as itself

# ---- is it ours? ----
real_plugin() { [ -d "$PLUGIN" ] && [ ! -L "$PLUGIN" ]; }              # never look inside a link: what it points at is the person's
kit_here() { real_plugin && [ -f "$PLUGIN/cold-start/skills/forge-intake/scripts/starter.sh" ] && grep -q '"name": *"forge"' "$PLUGIN/.claude-plugin/plugin.json" 2>/dev/null; }
our_plugin() {       # our kit, or a folder that still holds at least one file exactly as we shipped it, or no file at all
  real_plugin || return 1; kit_here && return 0; recorded "$SHIPPED" || return 1
  [ -n "$SAME" ] || { if [ -z "$(files_in "$PLUGIN")" ] || list_files "$PLUGIN" | grep -q -x -F -f "$SHIPPED"; then SAME=yes; else SAME=no; fi; }
  [ "$SAME" = yes ]
}
note_here() { [ -f "$NOTE" ] && [ ! -L "$NOTE" ] && grep -q 'Forge starter note' "$NOTE"; }
in_place() { recorded "$RECEIPT" || kit_here || note_here; }
as_written() { recorded "$PAGES" && has_line "$PAGES" "$(sum_of "$2") $1"; }      # is page $2 still the way we wrote it? $1 is its short name
wrote() {            # remember how we wrote it
  [ -d "$STATE" ] && state_ours || return 0
  { [ -f "$PAGES" ] && grep -v " $1\$" "$PAGES"; say "$(sum_of "$2") $1"; } > "$TMP/pages"; cp "$TMP/pages" "$PAGES"
}
put_page() {         # write page $1, now at $2, to $3. Known as ours before it is there, so also when we are cut off right after
  if [ -d "$STATE" ] && state_ours; then { [ -f "$PAGES" ] && cat "$PAGES"; say "$(sum_of "$2") $1"; } > "$TMP/pages"; cp "$TMP/pages" "$PAGES"; fi
  cp "$2" "$3" && wrote "$1" "$3"
}
half_done() { ! in_place && ! there "$PLUGIN" && state_ours && { [ -d "$STATE/incoming" ] || [ -f "$RECEIPT.part" ]; }; }      # an install that was cut off while copying

# ---- the My AI folder ----
mark_base() { printf 'The Forge starter made this folder.\nmade_for=%s\nmade_by=%s\n' "$BASE" "$CLAUDE_DIR" > "$BASE/$MARK"; }
marked() { has_line "$1/$MARK" "made_by=$CLAUDE_DIR" && [ -r "$1" ]; }      # without the mark this very setup wrote, a folder is somebody's own, whatever its name
pick_home_base() {   # Documents when we may write there, else the home folder. Never a folder that is already there.
  root="$HOME"
  if [ -d "$HOME/Documents" ] && ls "$HOME/Documents" >/dev/null 2>&1 && [ -w "$HOME/Documents" ]; then root="$HOME/Documents"; fi
  n=1; b="$root/My AI"
  while there "$b"; do n=$((n+1)); b="$root/My AI $n"; done
  printf '%s' "$b"
}
home_base() {        # where it is: the place the person just named, or the recorded one. Never a folder that only looks like it
  if [ -n "$ASKED" ]; then printf '%s' "$ASKED"; return 0; fi
  b="$(got home_base | head -1)"; if [ -n "$b" ] && marked "$b"; then printf '%s' "$b"; return 0; fi
  if [ -n "$b" ]; then printf '%s' "$b"; return 0; fi      # it is not there
  for d in "$HOME/Documents/My AI"* "$HOME/My AI"* "$HOME/Documents/My Claude"* "$HOME/My Claude"*; do      # no record: the folder whose own mark says that this is its place
    [ ! -L "$d" ] && marked "$d" && has_line "$d/$MARK" "made_for=$d" && say "$d"; done > "$TMP/own"
  if [ "$(count "$TMP/own")" = 1 ]; then cat "$TMP/own"; else pick_home_base; fi
}
was_made() { b="$(got home_base | head -1)"; [ -n "$b" ] && got base_made > "$TMP/bm" && has_line "$TMP/bm" "$b"; }      # was there really a folder at the recorded place?
big_folder() {       # the home folder, Documents, the Desktop, a cloud folder, or any folder that holds one of them, or a whole disk: never My AI, even with our mark in it
  for x in "$HOME" "$CLAUDE_DIR" "$HOME"/Documents "$HOME"/Desktop "$HOME"/Downloads "$HOME"/Pictures "$HOME"/Movies "$HOME"/Music "$HOME"/Public "$HOME"/Library \
      "$CLOUD" "$HOME"/Library/CloudStorage/* "$HOME"/OneDrive* "$HOME"/Dropbox* "$HOME/Google Drive"*; do
    there "$x" || continue; h="$(cd "$x" 2>/dev/null && pwd -P)" || h="$x"
    while :; do [ "$1" -ef "$h" ] && return 0; [ "$h" = / ] && break; h="$(dirname "$h")"; done; done
  [ "$(dirname "$(cd "$1" 2>/dev/null && pwd -P)")" = /Volumes ]
}
others() {           # folders that carry this setup's mark but are not at $BASE: My AI, moved, or a copy they made. Only the person can tell
  b="$(got home_base | head -1)"      # wide: also on the Desktop, in the home folder and in iCloud Drive, which a Mac may ask the person about first
  if [ "$1" = wide ]; then set -- "$HOME/Documents"/* "$HOME/Desktop"/* "$HOME"/* "$CLOUD"/*; else set -- "$HOME/Documents"/* "$HOME/My AI"* "$HOME/My Claude"*; fi
  if [ -n "$b" ]; then set -- "$(dirname "$b")"/* "$@"; fi
  for d; do [ -d "$d" ] && [ ! -L "$d" ] && marked "$d" && ! [ "$d" -ef "$BASE" ] && ! big_folder "$d" && say "$d"; done | LC_ALL=C sort -u
  return 0
}
where_is() {         # My AI is not at its place: say so, and name what could be it ($TMP/found)
  if was_made; then say "MY AI IS NOT WHERE IT WAS: $(got home_base | head -1)"; fi
  pre "COULD BE IT, OR A COPY THEY MADE: " < "$TMP/found"
}
named() {            # --my-ai: the person has just said that this folder is the one
  p="${1%/}"; no="Nothing was changed."
  case "$p/" in */../*|*/./*|*//*) fail "that path is not plain: $1. $no" ;; /*) ;; *) fail "--my-ai needs the full path of a folder. $no" ;; esac
  [ -n "$p" ] || fail "--my-ai needs the full path of a folder. $no"
  [ -d "$p" ] && [ ! -L "$p" ] && marked "$p" || fail "$1 does not carry this setup's mark, so it is not a My AI folder we made. $no"
  if big_folder "$p"; then fail "$1 holds much more than My AI, so it is not a folder to name here. $no"; fi
  b="$(got home_base | head -1)"
  if [ -n "$b" ] && marked "$b"; then [ "$b" -ef "$p" ] || fail "My AI is at $b, where it belongs, so $1 is a copy. $no They can put a copy in the Trash themselves."; p="$b"; fi
  ASKED="$p"
}
blocked() {          # the folder in the way, when this computer does not let us look at place $1
  d="$1"; while [ ! -d "$d" ] && [ "$d" != / ]; do d="$(dirname "$d")"; done
  if ! ls "$d" >/dev/null 2>&1 || [ ! -x "$d" ]; then say "$d"; elif [ -e "$1/$MARK" ] && ! cat "$1/$MARK" >/dev/null 2>&1; then say "$1"; fi
  return 0
}
cannot_look() { b="$ASKED"; [ -n "$b" ] || b="$(got home_base | head -1)"; if [ -n "$b" ]; then blocked "$b"; fi; }
stop_if_blocked() {
  x="$(cannot_look)"; [ -z "$x" ] || fail "this computer does not let Claude look into $x, so nobody can see what is in My AI. Nothing was changed. To switch it back on: open System Settings, Privacy & Security, Files and Folders, find Claude, and turn that folder on. Then say it again."
}
base_lines() {       # what the record says about where it is
  was="$(got home_base | head -1)"; say "home_base=$BASE"; if [ -n "$was" ] && [ "$was" != "$BASE" ]; then say "was_base=$was"; fi
}
made_base() { { grep -v '^end=' "$RECEIPT"; say "base_made=$BASE"; } > "$NEW"; save_receipt; }      # from now on, a My AI that is not there was moved or deleted

bases() { { got home_base; got was_base; say "$BASE"; } | LC_ALL=C sort -u | grep .; }      # every place My AI has had
ours_at() { if [ "$1" = "$BASE" ]; then [ ! -d "$1" ] || marked "$1"; else [ ! -d "$1" ]; fi; }      # not a folder of their own, or a copy, that sits there now

# ---- what is in ~/.claude that is neither ours nor theirs ----
list_watched() {     # checksum TAB size TAB path. skills/synced is the app's own copy of their account's skills: left out.
  ( cd "$CLAUDE_DIR" 2>/dev/null || exit 0
    for w in $WATCHED; do [ -e "$w" ] && find -L "$w" -type f 2>/dev/null; done | while IFS= read -r f; do
      case "$f" in skills/forge-starter/*|skills/synced/*|rules/forge-starter.md|rules/my-claude/*|*/.DS_Store) continue ;; esac
      { s="$(cksum < "$f")"; } 2>/dev/null || s="unreadable 0"
      printf '%s\t%s\t%s\n' "${s%% *}" "${s##* }" "$f"
    done | LC_ALL=C sort -t "$TAB" -k3 )
}
list_blind() {       # folders that cannot be looked into. What is in them later is not new, it was only hidden
  ( cd "$CLAUDE_DIR" 2>/dev/null || exit 0
    for w in $WATCHED; do [ -d "$w" ] && find -L "$w" -type d -exec sh -c 'for d; do [ -r "$d" ] && [ -x "$d" ] || printf "%s\n" "$d"; done' _ {} + 2>/dev/null; done )
  return 0
}
seen() {             # leave out what sits in a folder that was hidden on the first day. Lines are paths under ~/.claude
  got blind > "$TMP/blind"; if [ ! -s "$TMP/blind" ]; then cat; return 0; fi
  awk 'NR==FNR{b[$0]; next} {for (x in b) if (index($0, x "/")==1) next; print}' "$TMP/blind" -
}
since() {            # sets $TMP/new and $TMP/changed: what differs from the day the starter first went in
  : > "$TMP/new"; : > "$TMP/changed"; : > "$TMP/before.p"; whole || return 0
  list_watched > "$TMP/now"; got before > "$TMP/before"
  cut -f3- "$TMP/now" > "$TMP/now.p"; cut -f3- "$TMP/before" > "$TMP/before.p"
  grep -v -x -F -f "$TMP/before.p" "$TMP/now.p" | seen > "$TMP/new"
  grep -v -x -F -f "$TMP/now" "$TMP/before" | cut -f3- > "$TMP/changed"
  return 0
}

# ---- what is theirs inside what is ours ----
list_files() {       # checksum, size and path of every file in folder $1. No links: the starter ships none
  ( cd "$1" && find . -type f ! -name .DS_Store -exec cksum {} + 2>/dev/null | sed 's|^\([^ ]* [^ ]*\) \./|\1 |' )
  return 0
}
cut_short() {        # is $1 a copy of our file $2 that stopped part way? Then all of it is the beginning of ours
  [ ! -L "$1" ] && [ -f "$SRC/$2" ] && { n="$(wc -c < "$1")"; } 2>/dev/null && head -c "${n##* }" "$SRC/$2" 2>/dev/null | cmp -s - "$1"
}
held() {             # files of theirs in the record's own work folders: incoming and old are ours to empty, but only of what is ours
  state_ours || return 0
  { zip_files; say "$(sum_of "$SRC/$LIST") $LIST"; cat "$SHIPPED" "$EVER" 2>/dev/null; } > "$TMP/ever"
  for w in incoming old not-ours; do d="$STATE/$w"
    if [ -L "$d" ] || [ -f "$d" ]; then say "$d"; continue; fi; [ -d "$d" ] || continue
    if [ "$w" = not-ours ]; then : > "$TMP/known"; else list_files "$d" | grep -x -F -f "$TMP/ever" | cut -d' ' -f3- > "$TMP/known"; fi
    files_in "$d" | less "$d/" | grep -v -x -F -f "$TMP/known" | while IFS= read -r f; do
      if [ "$w" != incoming ] || ! cut_short "$d/$f" "$f"; then say "$d/$f"; fi; done; done
  return 0
}
keep_held() {        # an install empties those folders before My AI is there to save anything in. So put theirs beside them first
  held > "$TMP/held"
  while IFS= read -r f; do case "$f" in "$STATE/not-ours"*) continue ;; esac
    free_place "$STATE/not-ours" "${f#"$STATE"/}"; mv "$f" "$to" || fail "could not move $f, a file of theirs, out of the way. Nothing else was changed."; done < "$TMP/held"
}
extras() {           # files in the starter's own folder that are not exactly as we shipped them, ones in our work folders, and our note if it was changed
  if our_plugin && recorded "$SHIPPED"; then
    list_files "$PLUGIN" > "$TMP/sums"; grep -x -F -f "$SHIPPED" "$TMP/sums" | cut -d' ' -f3- > "$TMP/same"
    files_in "$PLUGIN" | less "$PLUGIN/" | grep -v -x -F -f "$TMP/same" | pre "$PLUGIN/"; fi
  held; if note_here && ! as_written note "$NOTE"; then say "$NOTE"; fi
  return 0
}
zip_files() { sed -n 's|^\([0-9]* [0-9]*\) [0-9a-f]* forge/|\1 |p' "$SRC/$LIST" 2>/dev/null; }      # checksum, size and path of every file the zip brought for the plugin folder
inside() { case "$1" in "$PLUGIN"/*) say "${1#"$PLUGIN"/}" ;; "$NOTE") basename "$1" ;;
  "$STATE/not-ours"/*) say "the record folder/${1#"$STATE/not-ours"/}" ;; "$STATE"/*) say "the record folder/${1#"$STATE"/}" ;; *) say "${1#"$CLAUDE_DIR"/}" ;; esac; }      # what to call it once it is saved
make_base() {        # somewhere to put what is theirs, when My AI is gone
  marked "$BASE" && return 0
  BASE="$(pick_home_base)"; mkdir -p "$BASE" && mark_base || fail "could not make $BASE. The starter is still in place."
}
free_place() {       # sets $to: a place in folder $1 for something called $2, never over anything
  n=1; to="$1/$2"; while there "$to" || ! mkdir -p "$(dirname "$to")" 2>/dev/null; do n=$((n+1)); [ "$n" -lt 99 ] || fail "could not make a place for $2 in $1. The starter is still in place."; to="$1/$n/$2"; done
}
set_aside() {        # move $1 into My AI as $2, never over anything. Sets $to
  make_base; free_place "$BASE/$SAVED" "$2"; mv "$1" "$to" || fail "could not save $1 first. The starter is still in place."
}
save_extras() {      # move what is theirs into My AI before the starter's folder is replaced or removed
  if kit_here && ! recorded "$SHIPPED"; then set_aside "$PLUGIN" "the whole starter folder"
    say "MOVED INTO MY AI: $to (the whole starter folder. The list of what we put in it is gone, so nothing in it was deleted)"; fi
  extras > "$TMP/extras"; k=0
  while IFS= read -r f; do set_aside "$f" "$(inside "$f")"; k=$((k+1))
    if [ "$k" -le 20 ]; then say "MOVED INTO MY AI: $to (added, or not the way we wrote it)"; fi; done < "$TMP/extras"
  if [ "$k" -gt 20 ]; then say "MOVED INTO MY AI: $((k-20)) more, in $BASE/$SAVED"; fi
  if state_ours && [ -d "$STATE/not-ours" ] && [ ! -L "$STATE/not-ours" ]; then find "$STATE/not-ours" -depth -type d -empty -delete 2>/dev/null; fi
}
save_page() {        # a page of ours in My AI that was changed is theirs now. $1 short name, $2 file
  if [ -f "$2" ] && ! as_written "$1" "$2"; then set_aside "$2" "$(basename "$2")"; say "MOVED INTO MY AI: $to (not the way we wrote it)"; fi
}
only_ours() { [ -f "$POINT" ] && [ ! -L "$POINT" ] && [ "$(grep -c '<!-- My AI: start' "$POINT")" = 1 ] && head -1 "$POINT" | grep -q '^<!-- My AI: start' && [ "$(tail -n 1 "$POINT" | tr -d '\r')" = '<!-- My AI: end -->' ] \
  && connect changed > "$TMP/mixed" && ! has_line "$TMP/mixed" "Claude Code: $POINT"; }      # nothing of theirs is in it, also not between our marks
their_words() {      # files in my-claude that were not there before the starter
  { got before_words; say my-ai.md.forge-part; if only_ours; then say my-ai.md; fi; } > "$TMP/bw"; [ -d "$WORDS" ] || return 0
  [ -L "$WORDS" ] && return 0      # a link: what it points at is theirs, and so is the link
  files_in "$WORDS" | less "$WORDS/" | grep -v -x -F -f "$TMP/bw" | pre "rules/my-claude/" | seen | pre "$CLAUDE_DIR/"
  return 0
}
new_words_link() { [ -L "$WORDS" ] && ! got before_words | grep -q -x -F '(a link)'; }
old_words() {        # and the ones that were. Never ours to take
  got before_words | while IFS= read -r f; do
    if [ "$f" = "(a link)" ]; then f="$WORDS"; else f="$WORDS/$f"; fi; there "$f" && say "$f"; done
  return 0
}
theirs() {           # every file that holds the person's own words. Needs BASE.
  their_words
  marked "$BASE" && files_in "$BASE/" | sed "s|//|/|" | while IFS= read -r f; do case "$f" in "$BASE/$MARK") ;;
    "$BASE/$PAGE") as_written page "$f" || say "$f" ;; "$BASE/$LEFT") as_written left "$f" || say "$f" ;; *) say "$f" ;; esac; done
  extras
}

# ---- install ----
plan_dir() {         # note every level that is not there yet, so removal can take the same ones out
  d="$1"; while [ ! -d "$d" ]; do say "made_dir=$d" >> "$NEW"; d="$(dirname "$d")"; done
}
fill() {             # copy a page, putting the real folder in place of {{MY_AI}}
  BASE_FOR_AWK="$BASE" awk 'BEGIN{b=ENVIRON["BASE_FOR_AWK"]; t="{{MY_AI}}"}
    {out="";s=$0;while((i=index(s,t))>0){out=out substr(s,1,i-1) b;s=substr(s,i+length(t))}print out s}' "$1" > "$2" \
    || fail "could not write $2. Run install again."
}
back_out() {         # nothing real has been touched yet: take our own copies out again
  rm -rf "${STATE:?}/incoming"; [ -d "$STATE/old" ] || rm -f "${EVER:?}"; [ "$HAD_MARK" = yes ] || rm -f "${STATE:?}/$MARK"
  if [ "$FIRST" = yes ]; then [ "$HAD_STATE" = yes ] || rm -rf "${STATE:?}"; sed -n 's/^made_dir=//p' "$NEW" > "$MADE"; prune; fi
  fail "$1 Nothing was changed."
}
choose_base() {      # sets $BASE and $lost: the folder the person named, the recorded one, or a new one. Asks when only they can tell
  known="$(got home_base | head -1)"; lost=""; new_base=no
  if [ "$FRESH" = yes ]; then if [ -n "$known" ] && marked "$known"; then fail "My AI is at $known already. Nothing was changed."; fi; new_base=yes
  elif [ -n "$ASKED" ]; then BASE="$ASKED"
  elif [ -n "$known" ] && marked "$known"; then BASE="$known"
  else
    BASE="${known:-/}"; if was_made; then others wide; else others near; fi > "$TMP/found"
    if [ -n "$known" ] && [ ! -s "$TMP/found" ] && [ ! -L "$known" ] && empty_dir "$known"; then return 0; fi      # an earlier install stopped just before the mark
    if was_made || [ -s "$TMP/found" ]; then where_is
      fail "only they can tell which folder is theirs, so ask them. Nothing was changed. Then say it again with --my-ai and the full path of their folder, or with --new-my-ai to make a new, empty one."; fi
    new_base=yes; fi
  [ "$new_base" = yes ] || return 0
  if was_made; then lost="$known"; fi; BASE="$(pick_home_base)"
}
place_base() {       # the folder itself, its mark, and that it is there now
  mkdir -p "$BASE" 2>/dev/null || fail "could not create $BASE. Run install again, or undo."
  mark_base; made_base
  mkdir -p "$BASE/Problem log" "$BASE/Handoffs" 2>/dev/null || fail "could not create every folder. Run install again, or undo."
}
write_pages() {      # our note and the first pages in My AI, from the starter folder $1
  fill "$1/cold-start/always-on/forge-starter.md" "$TMP/note"; put_page note "$TMP/note" "$NOTE" || fail "could not write $NOTE. Run install again."
  # An older setup keeps its folder, its name and every word. Only our own old AGENTS.md, with not a letter changed, makes place for the new one
  if [ ! -L "$BASE/AGENTS.md" ] && [ "$(sum_of "$BASE/AGENTS.md")" = "$OLD_PAGE" ]; then fill "$1/cold-start/home-base/AGENTS.md" "$BASE/AGENTS.md"; fi
  for f in AGENTS.md CLAUDE.md "Working notes.md"; do there "$BASE/$f" || fill "$1/cold-start/home-base/$f" "$BASE/$f"; done
  save_page left "$BASE/$LEFT"; rm -f "${BASE:?}/${LEFT:?}"
  connect refresh > "$TMP/points" || { cat "$TMP/points"; exit 1; }      # Claude Code reads My AI, and so does every tool that did
}
point_at() {         # the starter is in already, but My AI is somewhere else now, or a new one is wanted
  whole || fail "the record of how things were before is damaged or gone. Say \"undo Forge\" first, then set up again. Nothing was changed."
  if there "$NOTE" && ! note_here; then fail "something else is already at $NOTE. Nothing was changed. If it is theirs, they can move or rename it, then say it again."; fi
  stop_if_locked "COULD NOT REPLACE:" changed "$NOTE"; tools_locked "COULD NOT REPLACE:" changed
  choose_base; { grep -v -E '^(home_base|end)=' "$RECEIPT"; base_lines; } > "$NEW"; for d in "$BASE/Problem log" "$BASE/Handoffs"; do plan_dir "$d"; done; save_receipt
  place_base; if note_here && ! as_written note "$NOTE"; then set_aside "$NOTE" "$(basename "$NOTE")"; say "MOVED INTO MY AI: $to (not the way we wrote it)"; fi
  write_pages "$PLUGIN"; say "MY AI FOLDER: $BASE"; cat "$TMP/points"
}
do_install() {
  [ $# = 0 ] || fail "install takes only --my-ai and a path, or --new-my-ai. Nothing was changed."
  [ -f "$SRC/.claude-plugin/plugin.json" ] && [ -f "$SRC/cold-start/always-on/forge-starter.md" ] \
    || fail "the starter folder is incomplete. Unzip it again. Nothing was changed."
  [ -f "$SRC/forge/assets/local-setup.txt" ] && fail "this is the folder Forge is developed in, not the starter. Nothing was changed."
  if there "$OTHER"; then fail "another Forge is already here: $OTHER. Nothing was changed."; fi
  for p in "$PLUGIN" "$NOTE" "$STATE"; do [ -L "$p" ] && fail "$p is a link to somewhere else, so it is not ours to change. Nothing was changed."; done
  if [ -d "$PLUGIN" ] && [ "$SRC" = "$(cd "$PLUGIN" && pwd -P)" ]; then say "ALREADY INSTALLED"
    if [ -n "$ASKED" ] || [ "$FRESH" = yes ]; then point_at; else do_status; fi; return 0; fi
  zip_files | cut -d' ' -f3- > "$TMP/zip.p"; [ -s "$TMP/zip.p" ] || fail "the starter folder is incomplete: $LIST is missing. Unzip it again. Nothing was changed."
  while IFS= read -r f; do [ -f "$SRC/$f" ] || fail "the starter folder is incomplete: $f is missing. Unzip it again. Nothing was changed."; done < "$TMP/zip.p"
  if ! whole; then
    if recorded "$RECEIPT" || kit_here; then fail "the record of how things were before is damaged or gone. Say \"undo Forge\" first, then set up again. Nothing was changed."; fi
    if there "$STATE" && ! state_ours && ! empty_dir "$STATE"; then fail "something else is already at $STATE. Nothing was changed. If it is theirs, they can move or rename it, then set up again."; fi
  fi
  if there "$PLUGIN" && { ! whole || ! our_plugin; }; then fail "something else is already at $PLUGIN. Nothing was changed."; fi
  if there "$NOTE" && ! note_here; then fail "something else is already at $NOTE. Nothing was changed. If it is theirs, they can move or rename it, then say it again."; fi
  if [ "$FRESH" = no ]; then stop_if_blocked; fi
  stop_if_locked "COULD NOT REPLACE:" changed "$PLUGIN" "$NOTE" "$STATE/incoming" "$STATE/old" "$STATE/not-ours"; tools_locked "COULD NOT REPLACE:" changed

  WAS="INSTALLED"; FIRST=no; today="$(date +%Y-%m-%d)"; HAD_STATE=no; [ -d "$STATE" ] && HAD_STATE=yes; HAD_MARK=no; [ -f "$STATE/$MARK" ] && HAD_MARK=yes
  choose_base
  if whole; then     # "before" always means before the first time, also after an undo
    if [ -d "$PLUGIN" ]; then WAS="UPDATED"; fi
    { grep -v -E '^(version|updated|removed|home_base|end)=' "$RECEIPT"; base_lines; say "updated=$today"; } > "$NEW"
  else
    FIRST=yes
    { say "forge-starter-receipt=2"; say "installed=$today"; say "home_base=$BASE"
      if [ -L "$WORDS" ]; then say "before_words=(a link)"; else files_in "$WORDS" | less "$WORDS/" | pre "before_words="; fi
      list_blind | pre "blind="
      list_watched | pre "before="
    } > "$NEW"
  fi
  say "came_from=$SRC" >> "$NEW"
  say "version=$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$SRC/.claude-plugin/plugin.json" | head -1)" >> "$NEW"
  for d in "$STATE" "$CLAUDE_DIR/skills" "$WORDS" "$BASE/Problem log" "$BASE/Handoffs"; do plan_dir "$d"; done

  keep_held
  # Bring everything in beside the real places first. If that fails, take it back out and nothing has changed.
  mkdir -p "$STATE" 2>/dev/null && say "The Forge starter made this folder." > "$STATE/$MARK" || back_out "could not write in $CLAUDE_DIR."
  { zip_files; say "$(sum_of "$SRC/$LIST") $LIST"; cat "$SHIPPED" "$EVER" 2>/dev/null; } | LC_ALL=C sort -u > "$TMP/ever"; cp "$TMP/ever" "$EVER" || back_out "could not write in $CLAUDE_DIR."
  rm -rf "${STATE:?}/incoming"; cp -R "$SRC" "$STATE/incoming" 2>/dev/null; [ -d "$STATE/incoming" ] || back_out "could not copy the starter."
  say "$LIST" >> "$TMP/zip.p"      # only what came in the zip is ours. Anything else in that folder stays where it is
  ( cd "$STATE/incoming" && find . ! -type d | sed 's|^\./||' ) | grep -v -x -F -f "$TMP/zip.p" | while IFS= read -r f; do rm -f "${STATE:?}/incoming/$f"; done
  find "$STATE/incoming" -type d -empty -delete 2>/dev/null
  files_in "$SRC" | less "$SRC/" | grep -v -x -F -f "$TMP/zip.p" > "$TMP/their.p"
  list_files "$SRC" | awk 'NR==FNR{p[$0]; next} {f=$0; sub(/^[^ ]* [^ ]* /, "", f); if (f in p) print}' "$TMP/zip.p" - | LC_ALL=C sort > "$TMP/want"
  list_files "$STATE/incoming" | LC_ALL=C sort > "$TMP/have"
  cmp -s "$TMP/want" "$TMP/have" && [ "$(count "$TMP/have")" = "$(count "$TMP/zip.p")" ] || back_out "not every file of the starter arrived."
  have="$(count "$TMP/have")"
  if [ "$FIRST" = yes ]; then for f in CLAUDE.md AGENTS.md settings.json; do
    if [ -f "$CLAUDE_DIR/$f" ] && [ ! -f "$STATE/originals/$f" ]; then mkdir -p "$STATE/originals" && cp -p "$CLAUDE_DIR/$f" "$STATE/originals/$f" || back_out "could not keep a copy of $f."; fi; done; fi
  save_receipt

  place_base
  mkdir -p "$CLAUDE_DIR/skills" "$WORDS" 2>/dev/null || fail "could not create every folder. Run install again, or undo."
  save_extras; { zip_files; say "$(sum_of "$SRC/$LIST") $LIST"; } > "$SHIPPED.part"
  rm -rf "${STATE:?}/old"; if [ -d "$PLUGIN" ]; then mv "$PLUGIN" "$STATE/old" || fail "could not move the old version. It is still in place."; fi
  mv -f "$SHIPPED.part" "$SHIPPED" && mv "$STATE/incoming" "$PLUGIN" || fail "could not put the starter in place. Run install again, or undo."
  rm -rf "${STATE:?}/old"; [ -d "$STATE/old" ] || rm -f "${EVER:?}"
  write_pages "$SRC"

  say "$WAS: $have files."
  say "MY AI FOLDER: $BASE"; cat "$TMP/points"
  if [ -n "$lost" ]; then say "NOT FOUND: their earlier My AI folder, once at $lost. This is a new, empty one."; fi
  head -20 "$TMP/their.p" | pre "NOT FROM THE ZIP, LEFT WHERE IT IS: $SRC/"
  got before > "$TMP/before"
  say "THEIR OWN CLAUDE SETUP FROM BEFORE: $(count "$TMP/before") file(s)"
  cut -f3- "$TMP/before" | head -20 | pre "  "
  return 0
}

# ---- look ----
do_status() {
  for p in "$PLUGIN" "$NOTE" "$STATE"; do [ -L "$p" ] && say "NOT OURS, LEFT ALONE: $p (it is a link to somewhere else)"; done
  if new_words_link; then say "NOT OURS, LEFT ALONE: $WORDS (it is a link to somewhere else)"; fi
  if real_plugin && ! our_plugin; then say "NOT OURS, LEFT ALONE: $PLUGIN (we did not put it there)"; fi
  if ! in_place || { whole && ! our_plugin; }; then
    say "NOT INSTALLED: there is no Forge starter here."
    if there "$OTHER"; then say "ANOTHER FORGE IS HERE: $OTHER"; fi
    if half_done || { whole && [ -z "$(got removed)" ]; }; then say "PART OF AN INSTALL IS HERE: $STATE (install finishes it, undo clears it)"; fi
    if ! recorded "$RECEIPT"; then BASE=/; if [ ! -L "$WORDS" ] && [ -n "$(files_in "$WORDS")" ]; then say "RULES CLAUDE STILL FOLLOWS, PERHAPS FROM AN EARLIER SETUP: $WORDS"; fi
      others near | pre "MY AI FOLDER FROM AN EARLIER SETUP, OR A COPY: "; return 0; fi
    if [ -n "$(got removed)" ]; then say "REMOVED ON $(got removed | head -1). Their words were kept, and so was the record of how things were before: $STATE"; fi
  else
    whole || say "THE RECORD OF HOW THINGS WERE BEFORE IS DAMAGED OR GONE: undo still works."
    if kit_here && ! recorded "$SHIPPED"; then say "CANNOT TELL WHAT IS THEIRS IN: $PLUGIN (undo moves the whole folder into My AI)"; fi
    say "OURS (the starter, version $(got version), added $(got installed))"
    our_plugin && say "  $PLUGIN"; note_here && say "  $NOTE"; state_ours && say "  $STATE"
  fi
  BASE="$(home_base)"; b="$(got home_base | head -1)"; x="$(cannot_look)"
  if [ -n "$x" ]; then say "CANNOT LOOK INTO: $x (this computer does not let Claude in, so it cannot see what is in My AI)"
  elif marked "$BASE"; then if [ "$BASE" != "$b" ]; then say "MY AI IS AT: $BASE"; fi
    others near > "$TMP/found"; while IFS= read -r d; do say "ALSO HERE, LEFT ALONE: $d (a copy of My AI, or an earlier one)"; done < "$TMP/found"
  else if [ -d "$BASE" ]; then say "NOT OURS, LEFT ALONE: $BASE (it does not carry this setup's mark)"; elif ! was_made; then say "MY AI IS NOT THERE: $BASE"; fi
    others wide > "$TMP/found"; where_is; fi
  say "THEIRS (the person's own words)"; theirs | pre "  "
  say "READ MY AI (through a few lines of ours, in this file)"; connect list | pre "  "
  connect changed > "$TMP/mixed"; if [ -s "$TMP/mixed" ]; then say "SOMEONE WROTE BETWEEN OUR LINES THERE (all of it goes into My AI before we change it)"; pre "  " < "$TMP/mixed"; fi
  old_words > "$TMP/ow"; if [ -s "$TMP/ow" ]; then say "THEIR RULES FROM BEFORE THE STARTER (never removed)"; pre "  " < "$TMP/ow"; fi
  since
  say "MADE IN ~/.claude SINCE THEN (by Forge at their request, or by something else)"; pre "  $CLAUDE_DIR/" < "$TMP/new"
  say "THERE BEFORE, DIFFERENT NOW"; pre "  $CLAUDE_DIR/" < "$TMP/changed"
  return 0
}
download_says() {    # may the folder they downloaded go? Only when everything in it came from the zip
  { got came_from; [ "$SRC" -ef "$PLUGIN" ] || say "$SRC"; } | LC_ALL=C sort -u | while IFS= read -r s; do [ -f "$s/$LIST" ] || continue
    top="$(dirname "$s")"; cut_off=""; if [ ! -f "$top/START HERE.html" ] || [ "$(basename "$s")" != forge ]; then top="$s"; cut_off="forge/"; fi
    { sed -n "s|^\\([0-9]* [0-9]*\\) [0-9a-f]* $cut_off|\\1 |p" "$s/$LIST"; if [ -n "$cut_off" ]; then say "$(sum_of "$s/$LIST") $LIST"; else say "$(sum_of "$s/$LIST") forge/$LIST"; fi; } > "$TMP/zip"
    list_files "$top" > "$TMP/sums"; files_in "$top" > "$TMP/there"
    if ! find "$top" >/dev/null 2>&1 || [ "$(count "$TMP/sums")" != "$(find "$top" -type f ! -name .DS_Store | wc -l | tr -d ' ')" ]; then say "COULD NOT LOOK AT ALL OF: $top"; continue; fi
    grep -x -F -f "$TMP/zip" "$TMP/sums" | cut -d' ' -f3- | pre "$top/" > "$TMP/same"; say "$top/.claude/settings.local.json" >> "$TMP/same"      # the last one is the app's own
    grep -v -x -F -f "$TMP/same" "$TMP/there" > "$TMP/theirs"
    if [ -s "$TMP/theirs" ]; then say "DO NOT DELETE YET: $top (these did not come from the zip, or were changed since)"; head -20 "$TMP/theirs" | pre "  "
      if [ "$(count "$TMP/theirs")" -gt 20 ]; then say "  and $(($(count "$TMP/theirs")-20)) more"; fi
    else say "CAN BE DELETED: $top (the folder they downloaded: everything in it came from the zip)"; fi; done
  return 0
}
do_finish() {
  [ $# = 0 ] && [ -z "$ASKED" ] || fail "finish takes nothing after it. Run install with --my-ai first. Nothing was changed."
  recorded "$RECEIPT" && our_plugin || fail "the starter is not installed here."
  stop_if_blocked; BASE="$(home_base)"
  if ! marked "$BASE"; then others wide > "$TMP/found"; where_is; fail "the My AI folder is not at $BASE any more. Nothing was changed. Ask them where it is, then run install with --my-ai and its full path."; fi
  save_page page "$BASE/$PAGE"; since
  { say "# What Forge added"; say ""
    say "Added on $(got installed). The starter writes this page. Your words are in the other files."; say ""
    say "## Your words (yours to keep and change)"; say ""
    theirs | pre "- "; say ""
    say "## The AI tools that read them"; say ""
    connect list | pre "- "; say ""
    say "In each of those files, Forge put a few lines that point to \"AGENTS.md\" in your \"$(basename "$BASE")\" folder. The rest of the file is as it was."; say ""
    say "## The starter"; say ""
    say "Don't delete these yourself: some of it would stay behind. Say \"undo Forge\" instead."; say ""
    for p in "$PLUGIN" "$NOTE" "$STATE"; do say "- $p"; done; say ""
    if [ -s "$TMP/new" ]; then say "## Made since then"; say ""; pre "- $CLAUDE_DIR/" < "$TMP/new"; say ""; fi
    say "The starter changed nothing else on this computer."; say ""
    say "## How to undo it"; say ""
    say 'Say "undo Forge" in a new chat, in any of the AI tools above. It removes the starter. It keeps your words, and a small record of how things were before.'; say ""
    say "## What to try next"; say ""
    say "Start a new chat and open the \"$(basename "$BASE")\" folder in it (in the Claude app: in the Code tab). Then try one of these:"; say ""
    say '- "Log that": when your AI gets something wrong.'
    say '- "Fix it": turns a logged problem into a standing rule.'
    say '- "Leave a note for next time": saves where you stopped.'
    say '- "I use another AI too": makes that one follow the same words.'
    say '- "What can you do?": shows the rest of the kit, one piece at a time.'
  } > "$TMP/page"
  put_page page "$TMP/page" "$BASE/$PAGE" || fail "could not write the page."
  cat "$TMP/page"; say ""; download_says
}

# ---- take it out ----
made_dirs() {        # folders the starter made, but none inside a My AI that is a link by now, or somebody else's
  bases | while IFS= read -r b; do if [ -L "$b" ] || { ! ours_at "$b" && ! empty_dir "$b"; }; then say "$b"; fi; done > "$TMP/not"
  if [ ! -s "$TMP/not" ]; then got made_dir; return 0; fi
  got made_dir | awk 'NR==FNR{b[$0]; next} {for (x in b) if ($0==x || index($0, x "/")==1) next; print}' "$TMP/not" -
}
prune() {            # remove folders the starter made, deepest first, and only when nothing is in them
  awk '{print length($0) "\t" $0}' "$MADE" | sort -rn | cut -f2- | while IFS= read -r d; do
    [ ! -L "$d" ] && empty_dir "$d" || continue
    rm -f "${d:?}/.DS_Store"; rmdir "$d" 2>/dev/null
  done
}
plain() {            # a plain path inside ~/.claude, or stop
  case "$1" in *..*|*//*|*/./*) fail "that path is not plain: $1. Nothing was changed." ;; "$CLAUDE_DIR"/?*) ;;
    *) fail "only something inside $CLAUDE_DIR can go here, not ${1:-nothing}. Nothing was changed." ;; esac
}
want_back() {        # a file to put back as it was on the day the starter first went in
  plain "$1"; [ -L "$1" ] && fail "$1 is a link by now, so putting the original back would change another file. Nothing was changed."
  recorded "$STATE/originals/${1#"$CLAUDE_DIR"/}" || fail "there is no saved original of $1. Nothing was changed."
  say "$1" >> "$TMP/back"
}
put_back() {
  while IFS= read -r p; do cp -p "$STATE/originals/${p#"$CLAUDE_DIR"/}" "$p" 2>/dev/null || fail "could not put $p back as it was. The starter and their words are still in place."
    say "PUT BACK: $p"; done < "$TMP/back"
}
remove_starter() {   # the note, the page and the plugin folder. Not the record. What is not surely ours goes on the list $TMP/alone
  : > "$TMP/alone"
  if note_here; then rm -f "${NOTE:?}" 2>/dev/null; there "$NOTE" && fail "could not remove $NOTE. $FREE"; fi
  there "$NOTE" && say "$NOTE" >> "$TMP/alone"
  if marked "$BASE" && as_written page "$BASE/$PAGE"; then rm -f "${BASE:?}/${PAGE:?}" 2>/dev/null; fi
  if our_plugin && recorded "$SHIPPED"; then rm -rf "${PLUGIN:?}" 2>/dev/null
    there "$PLUGIN" && fail "could not remove all of $PLUGIN. $FREE"; fi
  there "$PLUGIN" && say "$PLUGIN" >> "$TMP/alone"
  return 0
}
left_alone() { while IFS= read -r p; do say "LEFT ALONE: $p (it is not ours to remove)"; done < "$TMP/alone"; }
clear_half() {       # nothing of the person's was touched yet. A copy of a file of theirs goes only while the file itself is there
  held > "$TMP/alone"; find "$STATE/incoming" ! -type d 2>/dev/null | grep -v -x -F -f "$TMP/alone" | while IFS= read -r f; do rm -f "${f:?}"; done
  find "$STATE/incoming" -depth -type d -empty -delete 2>/dev/null; rm -f "${RECEIPT:?}.part" "${EVER:?}"; clear_originals; rm -f "${STATE:?}/.DS_Store" "${STATE:?}/$MARK"; rmdir "$STATE" 2>/dev/null
  say "CLEARED: a half-finished install. The starter was never in, and nothing of theirs was touched."; left_alone
}
clear_originals() {  # our copies of their own files. If the file itself has gone, our copy may be the last one: it stays
  [ -L "$STATE/originals" ] && { say "$STATE/originals" >> "$TMP/alone"; return 0; }      # what is behind a link is theirs, whatever its name
  for f in CLAUDE.md AGENTS.md settings.json; do [ -e "$CLAUDE_DIR/$f" ] && rm -f "${STATE:?}/originals/$f" 2>/dev/null; done
  rm -f "${STATE:?}/originals/.DS_Store" 2>/dev/null; rmdir "$STATE/originals" 2>/dev/null; return 0
}
only_copies() {      # files of theirs that are gone by now, and that only our record still holds
  for f in CLAUDE.md AGENTS.md settings.json; do if [ -f "$STATE/originals/$f" ] && [ ! -e "$CLAUDE_DIR/$f" ]; then printf ' It also holds the last copy of your %s, so look at that first.' "$f"; fi; done
}
do_undo() {
  if half_done; then clear_half; return 0; fi
  if ! in_place || { recorded "$RECEIPT" && ! our_plugin && [ -n "$(got removed)" ]; }; then fail "there is no Forge starter here. Nothing was changed."; fi
  : > "$TMP/back"; stop=no
  while [ $# -gt 0 ]; do
    if [ "$1" = --stop-following ]; then stop=yes; shift; continue; fi
    if [ "$1" != --put-back ] || [ $# -lt 2 ]; then fail "undo takes only --stop-following, or --put-back and a path. Nothing was changed."; fi
    want_back "$2"; shift 2; done
  BASE="$(home_base)"; stop_if_locked "COULD NOT REMOVE:" changed "$PLUGIN" "$NOTE" "$BASE/$PAGE" "$BASE/$LEFT" "$STATE/incoming" "$STATE/old" "$STATE/not-ours"
  shut="$(cannot_look)"; if [ -n "$shut" ]; then extras > "$TMP/extras"; fi; : > "$TMP/mixed"
  if [ "$stop" = yes ] || ! marked "$BASE"; then tools_locked "COULD NOT REMOVE:" changed; connect changed > "$TMP/mixed"; fi
  if [ -n "$shut" ] && { { [ "$stop" = yes ] && [ -s "$TMP/mixed" ]; } || [ -s "$TMP/extras" ] || [ -s "$TMP/back" ] || { kit_here && ! recorded "$SHIPPED"; }; }; then stop_if_blocked; fi      # something of theirs has to go into My AI first
  noted=no; gone=""; if [ -z "$shut" ] && ! marked "$BASE"; then others wide > "$TMP/found"; noted="$BASE"; if ! there "$BASE" && was_made; then gone="$BASE"; fi; fi
  save_extras; marked "$BASE" && save_page page "$BASE/$PAGE"
  while IFS= read -r p; do if [ -f "$p" ]; then cp -p "$p" "$TMP/now-is" 2>/dev/null || fail "could not read $p. The starter is still in place."
    set_aside "$TMP/now-is" "$(basename "$p")"; say "COPIED INTO MY AI: $to ($p, as it was just now)"; fi; done < "$TMP/back"
  put_back; since; made_dirs > "$MADE"
  if [ "$stop" = yes ] || [ -n "$gone" ]; then if [ -s "$TMP/mixed" ]; then make_base; fi; connect off all > "$TMP/off" || { cat "$TMP/off"; say "The starter is still in place."; exit 1; }; cat "$TMP/off"; fi      # with My AI gone, the lines point at nothing
  if [ -d "$WORDS" ] && [ ! -L "$WORDS" ]; then rm -f "${POINT:?}.forge-part"; fi      # half of our own lines, from a time we were cut off
  connect list > "$TMP/points"; connect changed > "$TMP/mixed"      # what still reads their words, and where they wrote between our lines
  remove_starter; prune

  { marked "$BASE" && say "$BASE"; [ -n "$shut" ] && say "$BASE (this computer does not let Claude look into $shut, so it was not touched)"
    if [ -n "$(got before_words)" ]; then their_words; elif [ -d "$WORDS" ]; then say "$WORDS"; fi; } > "$TMP/kept"
  record=no; [ -d "$STATE" ] && state_ours && record=yes
  if marked "$BASE"; then save_page left "$BASE/$LEFT"      # only tells. A copy of this folder may carry it too, so it names no folder and asks for nothing
    { say "# What is left"; say ""
      say "The Forge starter was removed on $(date +%Y-%m-%d). This page only tells you what stayed. There is nothing you need to do."; say ""
      say "- Your own words and rules, in your My AI folder."
      if [ -s "$TMP/points" ]; then say "- A few lines in each AI tool you connected, so that it still follows them: $(cut -d: -f1 "$TMP/points" | uniq | paste -s -d, - | sed 's/,/, /g')."; fi
      say "- Anything that was made or changed while the starter was in, such as a new skill."
      say "- Your chats, and what Claude noted from them. The Claude app keeps those."
      say "- A small record of how things were before the starter, so that nothing of yours is ever mistaken for ours."
    } > "$TMP/page"; put_page left "$TMP/page" "$BASE/$LEFT"; fi
  if [ "$record" = yes ]; then rm -rf "${STATE:?}/incoming" "${STATE:?}/old" "${SHIPPED:?}" "${EVER:?}" 2>/dev/null      # a folder that turns up there later is not ours
    if whole; then if marked "$BASE"; then mark_base; made_base; fi; { grep -v -E '^(removed|home_base|end)=' "$RECEIPT"; base_lines; say "removed=$(date +%Y-%m-%d)"; } > "$NEW"; save_receipt
    elif [ -f "$RECEIPT" ]; then mv -f "$RECEIPT" "$STATE/receipt-damaged.txt"; fi; fi      # out of the way, so setup can start fresh
  say "REMOVED: the starter."
  say "KEPT (their own words):"; pre "  " < "$TMP/kept"
  if [ -s "$TMP/points" ]; then say "STILL READ MY AI (through a few lines, in this file):"; pre "  " < "$TMP/points"; fi
  if [ "$record" = yes ]; then say "KEPT (the record of how things were before, in case they come back):"; say "  $STATE"; fi
  left_alone
  if [ "$noted" != no ]; then
    if there "$noted" && ! marked "$noted"; then say "LEFT ALONE: $noted (it does not carry this setup's mark)"; fi
    if ! marked "$BASE"; then where_is      # else a new one had to be made just now, for what had to be saved
    else if [ -n "$gone" ]; then say "NOT FOUND: their earlier My AI folder, once at $gone. The one there now is new, and holds only what had to be saved."; fi
      pre "COULD BE IT, OR A COPY THEY MADE: " < "$TMP/found"; fi; fi
  if [ -s "$TMP/new" ]; then say "ALSO KEPT (made since the starter went in):"; pre "  $CLAUDE_DIR/" < "$TMP/new"; fi
  if [ -s "$TMP/changed" ]; then say "LEFT AS THEY ARE NOW (there before the starter, changed since):"; pre "  $CLAUDE_DIR/" < "$TMP/changed"; fi
  say "TELL THEM (and never delete any of this for them, or offer to):"
  at="$BASE"; if [ -L "$BASE" ]; then at="$(cd "$BASE" 2>/dev/null && pwd -P)"; fi      # not the link: dragging that away would leave the words
  if [ -n "$gone" ]; then x="It was not found $LOOKED. If you moved it, your words are still in it."      # what this computer does not show us may still be there
    if [ -s "$TMP/found" ]; then x="It could be a folder named above, moved there, or that is a copy. Your words are in the one you moved."; fi
    say "  Your own My AI folder is not at $gone any more, and nothing was done to it. $x"; fi
  if ! marked "$BASE"; then :; elif [ "$noted" = no ]; then say "  Your words are in My AI, at $at. If you want them gone too, drag that folder to the Trash yourself."
  else say "  What had to be saved just now is in a new My AI folder, at $at. If you want it gone too, drag that folder to the Trash yourself."; fi
  if [ ! -L "$WORDS" ] && [ -n "$(files_in "$WORDS")" ]; then
    say "  Claude still follows your rules, in $WORDS. To stop that, drag that folder to the Trash yourself.$([ -n "$(got before_words)" ] && printf ' Some of them were there before the starter.')"; fi
  sed -n '/^Claude Code: /!p' "$TMP/points" | while IFS= read -r x; do
    say "  ${x%%: *} still follows your words too. To stop that, ask it to take out the lines between \"My AI: start\" and \"My AI: end\" in ${x#*: }$(if has_line "$TMP/mixed" "$x"; then printf '. Something of your own is written between them: keep that first'; fi)"; done
  if [ "$record" = yes ]; then say "  A small record of how things were before is in $STATE. If you want it gone too, drag that folder to the Trash yourself.$(only_copies)"; fi
  return 0
}

verb="${1:-status}"; [ $# -gt 0 ] && shift
n=$#; while [ "$n" -gt 0 ]; do a="$1"; shift; n=$((n-1))      # take out what goes with any word, keep the rest in order
  case "$a" in
    --my-ai) [ "$n" -gt 0 ] || fail "--my-ai needs a path after it. Nothing was changed."; named "$1"; shift; n=$((n-1)) ;;
    --new-my-ai) [ "$verb" = install ] || fail "--new-my-ai goes with install only. Nothing was changed."; FRESH=yes ;;
    --put-back) set -- "$@" "$a"; if [ "$n" -gt 0 ]; then set -- "$@" "$1"; shift; n=$((n-1)); fi ;;
    *) set -- "$@" "$a" ;;
  esac; done
case "$verb" in
  install) do_install "$@" ;; status) do_status ;; finish) do_finish "$@" ;; undo) do_undo "$@" ;;
  *) fail "say install, status, finish or undo." ;;
esac
