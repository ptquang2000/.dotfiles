# Read by a shell that inherits ZDOTDIR; the first shell reads ~/.zshenv.
# Claude Code runs commands written for bash: an unquoted glob with no match
# is an argument there, not an error.
[ -z "${CLAUDECODE:-}" ] || setopt nonomatch
