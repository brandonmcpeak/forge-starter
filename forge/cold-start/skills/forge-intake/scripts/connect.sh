#!/bin/sh
# release: core
# connect.sh: point the AI tools on this computer at one file, "AGENTS.md" in the person's My AI folder. Mac and Linux.
# The Windows twin is connect.ps1. Keep the two in step: same words in, same words out, same lines written.
#
#   sh connect.sh on  claude | codex | antigravity     put the pointer in that tool's own instructions
#   sh connect.sh off claude | codex | antigravity | all      take it out again
#   sh connect.sh list           which tools point at My AI now, and where the lines are
#   sh connect.sh refresh        point Claude Code at My AI, and every other tool that already did (used by install)
#   sh connect.sh changed        the ones among them where someone wrote between our marks
#   sh connect.sh lines          print the lines, to paste into any other tool that can read files on this computer
#   With each: --my-ai PATH      the My AI folder, when the record does not say where it is
#
# The person's words live in one file only. Each tool gets a few lines that name it, between two marks.
# Everything outside the marks is theirs: it is kept byte for byte, going in and coming out. Nothing is downloaded.
# What is between the marks is ours, and one line there holds a check of the rest. If that does not fit, someone wrote there after all.
# Then all of it goes into My AI first, in "Saved from the starter", before we replace it or take it out.
# A tool that is not on this computer, a link, or a file we cannot read as plain text is left alone, and named.
set -u
umask 022

CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"; CLAUDE_DIR="${CLAUDE_DIR%/}"
CODEX_DIR="${CODEX_HOME:-$HOME/.codex}"; CODEX_DIR="${CODEX_DIR%/}"
MARK='<!-- My AI: start'                              # how we find them again, also when a later version says the rest of that line another way
START="$MARK. Forge put these lines here. They point to the file with this person's own words. Write in that file, not between these marks. -->"
CHECK='<!-- My AI: check '                            # then checksum and size of the lines around it, and "new" when the file was not there before us
END='<!-- My AI: end -->'
SAVED="Saved from the starter"
KIT="$CLAUDE_DIR/skills/forge-starter"
PHRASES="$KIT/cold-start/always-on/other-tools.md"
OLDER="$CLAUDE_DIR/rules/my-claude"                 # where version 1.1.0 kept their words. Claude Code reads it by itself, other tools have to be told
TOOLS="claude codex antigravity"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/forge-connect.XXXXXX")" || { echo "STOPPED: no temporary space."; exit 1; }
trap 'rm -rf "${TMP:?}"' EXIT
MYAI=""

say()  { printf '%s\n' "$*"; }
fail() { printf 'STOPPED: %s\n' "$*"; exit 1; }
no_room() { fail "there is not enough free space on this computer to do this safely. Make some room, then say it again."; }      # a working copy that is not whole never goes over their file
there() { [ -e "$1" ] || [ -L "$1" ]; }
name_of() { case "$1" in claude) printf 'Claude Code' ;; codex) printf 'ChatGPT Codex' ;; antigravity) printf 'Google Antigravity' ;; esac; }
home_of() { case "$1" in claude) printf '%s' "$CLAUDE_DIR" ;; codex) printf '%s' "$CODEX_DIR" ;; antigravity) printf '%s' "$HOME/.gemini" ;; esac; }
file_of() {          # the one file this tool reads in every chat
  case "$1" in
    claude) printf '%s' "$CLAUDE_DIR/rules/my-claude/my-ai.md" ;;
    codex) if [ -s "$CODEX_DIR/AGENTS.override.md" ]; then printf '%s' "$CODEX_DIR/AGENTS.override.md"; else printf '%s' "$CODEX_DIR/AGENTS.md"; fi ;;      # with both, Codex reads only the first
    antigravity) printf '%s' "$HOME/.gemini/AGENTS.md" ;;
  esac
}
at_line() { LC_ALL=C grep -a -b -o -F -e "$2" "$1" 2>/dev/null | head -1 | cut -d: -f1; }      # the byte where this text starts
pointed() { [ -f "$1" ] && [ -n "$(at_line "$1" "$MARK")" ]; }
look_up() { if [ -z "$MYAI" ]; then MYAI="$(sed -n 's/^home_base=//p' "$CLAUDE_DIR/forge-starter/receipt.txt" 2>/dev/null | head -1)"; fi; }      # where the record says My AI is
core() {             # the file with their words
  look_up
  [ -n "$MYAI" ] || fail "the record does not say where My AI is. Say it again with --my-ai and its full path. Nothing was changed."
  [ -f "$MYAI/AGENTS.md" ] || fail "there is no AGENTS.md in $MYAI. Nothing was changed."
}
older() { [ -d "$OLDER" ] && [ ! -L "$OLDER" ] && [ -n "$(find "$OLDER" -type f -name '*.md' ! -name my-ai.md ! -name '.*' 2>/dev/null | head -1)" ]; }
lines_for() {        # Claude Code takes the file in by itself. Any other tool is told to read it
  say "$START"
  if [ "$1" = claude ]; then
    say "@$(printf '%s' "$MYAI/AGENTS.md" | sed 's/ /\\ /g')"; say ""
    say "If the words of that file are not above or below this line, read it before you answer: \`$MYAI/AGENTS.md\`"
  else
    say "This person keeps their own instructions for every AI tool in one file. Before your first answer in each chat, read all of"
    say "it and follow it, as if it were written here:"; say ""
    say "$MYAI/AGENTS.md"; say ""
    say "The folder that file is in is their My AI folder. A file named without a folder, such as \"Working notes.md\", is in there. What"
    say "you save for them goes in there too, also when this chat is open in another folder."; say ""
    if older; then say "Some of their words are in this folder, from an earlier setup. Read every file in it too, and follow it:"; say ""; say "$OLDER"; say ""; fi
    say "If this second file is there, read it too. It says what to do when they say \"log that\", \"fix it\", \"leave a note for next"
    say "time\", \"set me up\" or \"undo Forge\":"; say ""
    say "$PHRASES"
  fi
  say "$END"
}
check_of() {         # checksum and size of the lines in file $1, whatever the line ends, and without the check itself
  LC_ALL=C tr -d '\r' < "$1" | LC_ALL=C grep -a -v "^$CHECK[0-9]* [0-9]*\( new\)\{0,1\} -->\$" | cksum | awk '{print $1, $2}'
}
block_for() {        # the lines for tool $1, with the check in them. $2 is "new" when the file was not there before us
  lines_for "$1" > "$TMP/lines"; LC_ALL=C sed -n 1p "$TMP/lines"; say "$CHECK$(check_of "$TMP/lines")${2:+ $2} -->"; LC_ALL=C sed 1d "$TMP/lines"
}
block_says() { LC_ALL=C tr -d '\r' < "$TMP/block" | LC_ALL=C grep -a "^$CHECK$1 -->\$" >/dev/null; }      # both of these look at the lines that without has just found
touched() { c="$(check_of "$TMP/block")"; ! block_says "$c" && ! block_says "$c new"; }      # did someone write between our marks?
was_new() { block_says '[0-9]* [0-9]* new'; }                                                 # was the file not there before us?
without() {          # file $1 with our lines taken out, into $2, and our lines into $TMP/block. False when their end mark is not there any more
  s="$(at_line "$1" "$MARK")"; tail -c +"$((s+1))" "$1" > "$TMP/rest" || no_room; e="$(at_line "$TMP/rest" "$END")"; [ -n "$e" ] || return 1
  e=$((e+${#END}+1)); head -c "$((e-1))" "$TMP/rest" > "$TMP/block" || no_room; case "$(tail -c +"$e" "$TMP/rest" | head -c 2 | od -An -tx1 | tr -d ' \n')" in 0a*) e=$((e+1)) ;; 0d0a) e=$((e+2)) ;; esac      # and the end of that line
  tail -c +2 "$TMP/block" > "$TMP/rest2" || no_room; [ -z "$(at_line "$TMP/rest2" "$MARK")" ] || return 1      # a second start before the end: the first has lost its end, and what is between them may be theirs
  { { [ "$s" = 0 ] || head -c "$s" "$1"; } && tail -c +"$e" "$TMP/rest"; } > "$2" || no_room
}
apart() {            # file $1 taken apart, also when our lines are in it twice: what is theirs into $2, and our lines that someone wrote in into $TMP/wrote.
  cat "$1" > "$2" || no_room; : > "$TMP/wrote"; new=new      # $new stays "new" only when all of them say so. False when an end mark is not there any more
  while pointed "$2"; do
    without "$2" "$TMP/left" || return 1
    was_new || new=""; if touched; then { cat "$TMP/block" && say ""; } >> "$TMP/wrote" || no_room; fi
    cat "$TMP/left" > "$2" || no_room
  done
}
save() {             # $1 over $2, all of it or none of it, with the same rights as before
  part="$2.forge-part"; shut=no; if [ -f "$2" ]; then cp -p "$2" "$part"; if [ ! -w "$2" ]; then shut=yes; chmod u+w "$part"; fi; fi 2>/dev/null      # one they made read-only stays so
  { cat "$1" > "$part"; } 2>/dev/null && { [ "$shut" = no ] || chmod u-w "$part"; } && mv -f "$part" "$2" 2>/dev/null || { rm -f "${part:?}"; fail "could not write $2. It is as it was. Close anything that has it open, then say it again."; }
}
keep_block() {       # someone wrote between our marks in $1. Put it all in My AI as it stands, never over anything. False when there is no My AI
  look_up; [ -n "$MYAI" ] && [ -d "$MYAI" ] || { say "LEFT ALONE: someone wrote between our lines in $1, and there is no My AI folder to keep that in."; return 1; }
  k=1; to="$MYAI/$SAVED/Lines in $n.md"
  while there "$to" || ! mkdir -p "$(dirname "$to")" 2>/dev/null; do if [ -f "$to" ] && cmp -s "$TMP/wrote" "$to"; then break; fi      # we were stopped right after saving it
    k=$((k+1)); [ "$k" -lt 99 ] || fail "could not make a place in $MYAI for what someone wrote between our lines in $1. That file is as it was."
    to="$MYAI/$SAVED/$k/Lines in $n.md"; done
  cmp -s "$TMP/wrote" "$to" || cat "$TMP/wrote" > "$to" || fail "could not save what someone wrote between our lines in $1. That file is as it was."
  say "SAVED FIRST: $to (someone wrote between our lines in $1. This is all of it, as it was)"
}
plain_text() {       # may we put lines in this file? One saved as UTF-16 would be spoiled by them
  [ ! -s "$1" ] || ! LC_ALL=C head -c 2 "$1" | od -An -tx1 | tr -d ' \n' | grep -q -E '^(fffe|feff)$'
}
known() { case "$1" in claude|codex|antigravity) ;; *) fail "say claude, codex or antigravity." ;; esac; }
ours_in() { [ ! -L "$1" ] && pointed "$1"; }
each_file() {        # run $2 with every file of tool $1 that may hold our lines. Codex has two of them
  if [ "$1" = codex ]; then "$2" "$CODEX_DIR/AGENTS.override.md"; "$2" "$CODEX_DIR/AGENTS.md"; else "$2" "$(file_of "$1")"; fi
}
put_in() {           # our lines on top of file $1
  f="$1"; if [ -L "$f" ] || [ -L "$(dirname "$f")" ]; then say "LEFT ALONE: $f is behind a link to somewhere else, so it is not ours to change."; return 0; fi
  if [ -f "$f" ] && ! cat "$f" >/dev/null 2>&1; then say "LEFT ALONE: this computer does not let us read $f."; return 0; fi
  if [ -d "$f" ] || ! plain_text "$f"; then say "LEFT ALONE: $f is not a plain text file."; return 0; fi
  mkdir -p "$(dirname "$f")" 2>/dev/null || fail "could not make the folder for $f. Nothing was changed."
  : > "$TMP/theirs"; : > "$TMP/wrote"; new=new; if pointed "$f"; then apart "$f" "$TMP/theirs" || { say "LEFT ALONE: our lines in $f were changed, so we do not know where they end."; return 0; }
  elif [ -f "$f" ]; then new=""; cat "$f" > "$TMP/theirs" || no_room; fi
  block_for "$t" "$new" > "$TMP/ours"; [ "$(tail -n 1 "$TMP/ours")" = "$END" ] || no_room
  # On top, so that a long file is never cut off before our lines. After a byte order mark, if there is one.
  if [ "$(LC_ALL=C head -c 3 "$TMP/theirs" | od -An -tx1 | tr -d ' \n')" = efbbbf ]; then head -c 3 "$TMP/theirs" && cat "$TMP/ours" && tail -c +4 "$TMP/theirs"; else cat "$TMP/ours" "$TMP/theirs"; fi > "$TMP/new" || no_room
  if [ -f "$f" ] && cmp -s "$TMP/new" "$f"; then say "ALREADY ON: $n ($f)"; return 0; fi
  if [ -s "$TMP/wrote" ]; then keep_block "$f" || return 0; fi
  save "$TMP/new" "$f"; say "ON: $n ($f)"
}
put_again() { if [ "$1" != "$first" ] && ours_in "$1"; then put_in "$1"; fi; }
turn_on() {
  t="$1"; n="$(name_of "$t")"; core
  if [ "$t" != claude ] && [ ! -d "$(home_of "$t")" ]; then say "NOT HERE: $n is not on this computer ($(home_of "$t") is not there)."; return 0; fi
  first="$(file_of "$t")"; put_in "$first"; each_file "$t" put_again
}
take_out() {         # our lines out of file $1
  f="$1"; if [ ! -L "$f" ] && [ -f "$f" ] && [ ! -r "$f" ]; then hits=yes; say "LEFT ALONE: this computer does not let us read $f."; return 0; fi
  ours_in "$f" || return 0; hits=yes
  apart "$f" "$TMP/new" || { say "LEFT ALONE: our lines in $f were changed, so we do not know where they end."; return 0; }
  if [ -s "$TMP/wrote" ]; then keep_block "$f" || return 0; fi
  if [ -s "$TMP/new" ] || [ -z "$new" ]; then save "$TMP/new" "$f"; else rm -f "${f:?}" 2>/dev/null; there "$f" && fail "could not take our lines out of $f. Close anything that has it open, then say it again."; fi
  say "OFF: $n ($f)"
}
turn_off() { t="$1"; n="$(name_of "$t")"; hits=no; each_file "$t" take_out; if [ "$hits" = no ] && [ "${2:-}" != quiet ]; then say "NOT ON: $n"; fi; }
list_one() { if ours_in "$1"; then say "$n: $1"; fi; }
changed_one() { if ours_in "$1"; then apart "$1" "$TMP/new"; if [ -s "$TMP/wrote" ]; then say "$n: $1"; fi; fi; }
look_at_all() { for t in $TOOLS; do n="$(name_of "$t")"; each_file "$t" "$1"; done; return 0; }
again() { if [ "$any" = no ] && ours_in "$1"; then any=yes; fi; }

verb="${1:-list}"; [ $# -gt 0 ] && shift; tool=""
while [ $# -gt 0 ]; do case "$1" in
  --my-ai) [ $# -ge 2 ] || fail "--my-ai needs a path after it. Nothing was changed."; case "$2" in /*) MYAI="${2%/}" ;; *) fail "--my-ai needs the full path of a folder. Nothing was changed." ;; esac; shift 2 ;;
  *) [ -z "$tool" ] || fail "one tool at a time. Nothing was changed."; tool="$1"; shift ;; esac; done
case "$verb" in
  on) known "$tool"; turn_on "$tool" ;;
  off) if [ "$tool" = all ]; then for x in $TOOLS; do turn_off "$x" quiet; done; else known "$tool"; turn_off "$tool"; fi ;;
  list) look_at_all list_one ;;
  changed) look_at_all changed_one ;;
  refresh) turn_on claude; for x in codex antigravity; do any=no; each_file "$x" again; if [ "$any" = yes ]; then turn_on "$x"; fi; done ;;
  lines) core; lines_for other | sed '1d;$d' ;;
  *) fail "say on, off, list, changed, refresh or lines." ;;
esac
