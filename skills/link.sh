#!/usr/bin/env bash
# link.sh -- link each skill folder beside this script (or in --from DIR) into
# the skill folders the agent tools read:
#
#   ~/.claude/skills/<name>   Claude Code (opencode reads it too)
#   ~/.agents/skills/<name>   Codex (opencode reads it too)
#
#   skills/link.sh            link into both
#   skills/link.sh DIR...     link into DIR... only
#   skills/link.sh --from SRC [DIR...]   link the skills of another repo
#
# A link of the same name that points elsewhere is replaced. A real folder of
# the same name is left alone with a warning. A dead link into this folder (a
# skill that was removed) is deleted. Run again at any time: it changes nothing
# when every link is right.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
if [[ "${1:-}" == --from ]]; then HERE="$(cd "$2" && pwd -P)"; shift 2; fi

(( $# )) || set -- "$HOME/.claude/skills" "$HOME/.agents/skills"

for dest in "$@"; do
    mkdir -p "$dest"
    for src in "$HERE"/*/; do
        src="${src%/}"
        [[ -f "$src/SKILL.md" ]] || continue
        to="$dest/${src##*/}"
        if [[ -L "$to" ]]; then
            [[ "$(readlink "$to")" == "$src" ]] && continue
            rm -f "$to"
        elif [[ -e "$to" ]]; then
            printf '[!] %s is not a link; left alone\n' "$to" >&2
            continue
        fi
        ln -s "$src" "$to"
        printf '[*] linked %s -> %s\n' "$to" "$src"
    done
    for to in "$dest"/*; do
        [[ -L "$to" && ! -e "$to" && "$(readlink "$to")" == "$HERE"/* ]] || continue
        rm -f "$to"
        printf '[*] removed dead link %s\n' "$to"
    done
done
