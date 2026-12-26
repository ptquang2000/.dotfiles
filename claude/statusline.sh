#!/bin/sh
input=$(cat)

# The weekly limit's reset time, when Claude Code sends it, for other tools to read.
reset=$(echo "$input" | jq -r '.rate_limits.seven_day.resets_at // empty' 2>/dev/null)
[ -n "$reset" ] && { mkdir -p "$HOME/.claude/state"; printf '%s\n' "$reset" > "$HOME/.claude/state/weekly-reset"; }

# The rate-limit reading (used percentages and resets) with its time, to measure
# the week so far and project it to the reset.
rl=$(echo "$input" | jq -c --arg t "$(date +%s)" 'select(.rate_limits) | .rate_limits + {at: ($t|tonumber), model: .model.id}' 2>/dev/null)
if [ -n "$rl" ]; then
  st="$HOME/.claude/state"; mkdir -p "$st"
  # The log gets a line only when the percentages or resets change.
  key=$(printf '%s' "$rl" | jq -c 'del(.at, .model)')
  last=$(jq -c 'del(.at, .model)' "$st/rate-limits.json" 2>/dev/null)
  [ "$key" != "$last" ] && printf '%s\n' "$rl" >> "$st/rate-limits.log"
  printf '%s\n' "$rl" > "$st/rate-limits.json"
fi

model_id=$(echo "$input" | jq -r '.model.id // empty')
# The effort level; absent when the model has none.
effort=$(echo "$input" | jq -r '.effort.level // empty')
total_input=$(echo "$input" | jq -r '.context_window.total_input_tokens // empty')
window_size=$(echo "$input" | jq -r '.context_window.context_window_size // empty')

# Shorten model ID to a human-readable name, e.g.
#   claude-opus-5              -> Opus 5
#   claude-opus-5[1m]          -> Opus 5 [1m]
#   claude-sonnet-4-6          -> Sonnet 4.6
#   claude-haiku-4-5-20251001  -> Haiku 4.5
#   claude-3-5-sonnet-20241022 -> Sonnet 3.5
model_short=""
if [ -n "$model_id" ]; then
  model_short=$(printf '%s\n' "$model_id" | awk '
    {
      id = $0
      suffix = ""

      # A trailing [..] is a variant tag (context window, etc.); keep it verbatim.
      if (match(id, /\[[^]]+\]$/)) {
        suffix = " " substr(id, RSTART, RLENGTH)
        id = substr(id, 1, RSTART - 1)
      }

      sub(/^claude-/, "", id)
      sub(/-[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]$/, "", id)

      # Version digits may lead (claude-3-5-sonnet) or trail (claude-sonnet-4-6).
      n = split(id, parts, "-")
      name = ""
      ver = ""
      for (i = 1; i <= n; i++) {
        p = parts[i]
        if (p ~ /^[0-9]+$/) {
          if (ver == "") ver = p
          else if (ver !~ /\./) ver = ver "." p
        } else if (p != "") {
          name = (name == "" ? "" : name " ") toupper(substr(p, 1, 1)) substr(p, 2)
        }
      }

      out = name
      if (ver != "") out = (out == "" ? ver : out " " ver)
      print out suffix
    }')
fi

# Context: used_k/total_k
ctx_part=""
if [ -n "$total_input" ] && [ -n "$window_size" ]; then
  used_k=$(echo "$total_input" | awk '{printf "%.1fk", $1/1000}')
  total_k=$(echo "$window_size" | awk '{printf "%.0fk", $1/1000}')
  ctx_part="${used_k}/${total_k}"
  # Auto-compaction starts ~33k under the compact window: the env var, else the
  # settings autoCompactWindow, else the 400K default.
  win="${CLAUDE_CODE_AUTO_COMPACT_WINDOW:-$(jq -r '.autoCompactWindow // empty' "$HOME/.claude/settings.json" 2>/dev/null)}"
  compact_k=$(echo "${win:-400000} $window_size" | awk '{
      v = $1; n = v + 0; u = tolower(substr(v, length(v)))
      k = (u == "m") ? n * 1000 : (u == "k") ? n : n / 1000
      if (k < 100) k = 400
      if (k > $2 / 1000) k = $2 / 1000
      printf "%.0fk", k - 33 }')
  ctx_part="${ctx_part} · compact ${compact_k}"
fi

# Assemble
out=""
[ -n "$model_short" ] && out="${model_short}"
[ -n "$effort" ]      && out="${out:+$out }${effort}"
[ -n "$ctx_part" ]    && out="${out} | ${ctx_part}"

printf "%b\n" "$out"
