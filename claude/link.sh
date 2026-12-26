#!/usr/bin/env bash
# link.sh -- link the files beside this script into ~/.claude, or into DIR:
#
#   claude/link.sh [DIR]
#
# A link that points elsewhere is replaced. A real file is left alone with a
# warning. Run again at any time: it changes nothing when every link is right.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
dest="${1:-$HOME/.claude}"

mkdir -p "$dest"
for name in CLAUDE.md settings.json statusline.sh statusline.ps1 stops.py; do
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
