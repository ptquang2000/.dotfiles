#!/usr/bin/env bash
# link.sh -- make ~/.config/opencode (or DIR) a real folder that links only the
# tracked files beside this script:
#
#   opencode/link.sh [DIR]
#
# opencode and other tools write into that folder (service.json, skills/). A link to
# this whole folder would put their files into the repo. If DIR is such a link, it
# becomes a real folder, and each file that git does not track moves into it.
# A real file, or a link to a file that exists elsewhere, is left alone with a
# warning. Run again at any time: it changes nothing when every link is right.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
dest="${1:-${XDG_CONFIG_HOME:-$HOME/.config}/opencode}"

# The top-level names with a tracked file, without these scripts.
names="$(git -C "$HERE" ls-files | sed 's|/.*||' | sort -u | grep -v '^link\.')"

if [[ -L "$dest" ]]; then
    if [[ -e "$dest" && ! "$dest" -ef "$HERE" ]]; then
        printf '[!] %s links to %s; left alone\n' "$dest" "$(readlink "$dest")" >&2
        exit 0
    fi
    rm -f "$dest"
    mkdir -p "$dest"
    for src in "$HERE"/* "$HERE"/.[!.]*; do
        name="${src##*/}"
        [[ -e "$src" && "$name" != link.* ]] || continue
        grep -qxF -- "$name" <<<"$names" && continue
        mv "$src" "$dest/$name"
        printf '[*] moved %s to %s\n' "$name" "$dest"
    done
fi

mkdir -p "$dest"
while IFS= read -r name; do
    [[ -e "$HERE/$name" ]] || continue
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
done <<<"$names"

# A link to a file that is no longer here goes.
for to in "$dest"/*; do
    if [[ -L "$to" && ! -e "$to" && "$(readlink "$to")" == "$HERE"/* ]]; then rm -f "$to"; fi
done
