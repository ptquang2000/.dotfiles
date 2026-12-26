#!/usr/bin/env bash
# link.sh -- link the files beside this script into ~/.claude, or into DIR:
#
#   claude/link.sh                  link all of them into ~/.claude
#   claude/link.sh DIR [NAME...]    link all, or only NAME..., into DIR
#
# A link that points elsewhere is replaced. A real file is left alone with a
# warning. Run again at any time: it changes nothing when every link is right.
# A setup that makes its own settings.json (this one plus the rules of a
# workplace) gives the names without it.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
dest="${1:-$HOME/.claude}"
(( $# )) && shift
(( $# )) || set -- CLAUDE.md settings.json statusline.sh statusline.ps1 stops.py

mkdir -p "$dest"
for name in "$@"; do
    [[ -f "$HERE/$name" ]] || { printf '[!] no file %s\n' "$HERE/$name" >&2; exit 1; }
    to="$dest/$name"
    if [[ -L "$to" ]]; then
        [[ "$(readlink "$to")" == "$HERE/$name" ]] && continue
        rm -f "$to"
    elif [[ -e "$to" ]]; then
        printf '[!] %s is not a link; left alone\n' "$to" >&2
        continue
    fi
    ln -s "$HERE/$name" "$to"
    printf '[*] linked %s\n' "$to"
done
