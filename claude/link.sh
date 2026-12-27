#!/usr/bin/env bash
# link.sh -- link the files beside this script into ~/.claude, or into DIR:
#
#   claude/link.sh                  link all of them into ~/.claude
#   claude/link.sh DIR [NAME...]    link all, or only NAME..., into DIR
#
# A dead link is replaced. A real file, or a link to a file that exists elsewhere,
# is left alone with a warning: the setup of a workplace can own it, and its
# settings.json can hold guards that this one does not have. Run again at any time: it changes nothing when every link is right.
# ~/.claude/hooks comes from the rig repo (its hooks/): with no rig, settings.json skips those hooks.
# The settings of a workplace do not go here: make them the managed settings of the
# machine. Claude reads those in every folder and joins them with this file.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
dest="${1:-$HOME/.claude}"
(( $# )) && shift
(( $# )) || set -- CLAUDE.md settings.json statusline.sh statusline.ps1 stops.py

mkdir -p "$dest"
for name in "$@"; do
    [[ -e "$HERE/$name" ]] || { printf '[!] no file %s\n' "$HERE/$name" >&2; exit 1; }
    to="$dest/$name"
    if [[ -L "$to" ]]; then
        [[ "$(readlink "$to")" == "$HERE/$name" ]] && continue
        if [[ -e "$to" ]]; then
            printf '[!] %s links to %s; left alone\n' "$to" "$(readlink "$to")" >&2
            continue
        fi
        rm -f "$to"
    elif [[ -e "$to" ]]; then
        printf '[!] %s is not a link; left alone\n' "$to" >&2
        continue
    fi
    ln -s "$HERE/$name" "$to"
    printf '[*] linked %s\n' "$to"
done
