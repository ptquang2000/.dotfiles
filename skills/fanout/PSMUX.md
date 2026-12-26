# psmux targeting gotchas (Windows)

psmux accepts tmux's flags and silently ignores many of them, falling back to the
**active** pane or window. Commands return `rc=0` either way, so a wrong target looks
like success. Measured, not documented; `tmux -V` names the version
(`psmux 3.4.0` at the last check):

| What you write | What psmux does |
|---|---|
| `-t %ID` on `send-keys`, `kill-pane`, `display`, `capture-pane` | resolves `%ID` in **your own** session (the one `$TMUX` names). Pane ids repeat across sessions: `%8` in a session you created was another session's Claude pane |
| `-t S:W` (numeric window index) | works in any session; as a pane target it means that window's active pane |
| `move-window -d -s S:W -t S:W2` | works (3.4.0; 3.3.8 ignored `-s`); `-d` leaves the active window alone |
| `move-window -r -t S` | closes index gaps but keeps the order (3.4.0; a no-op in 3.3.8); `fanout order` sets the fanout's order |
| `-t S:%ID` | fails: `can't find window` (3.4.0) |
| `send-keys -t T '<text>' Enter` | now and then leaves the text unsubmitted in the pane; a lone `send-keys -t T Enter` submits it |
| any argument starting with `/` (`/exit`), from Git Bash | rewritten into a Windows path before psmux sees it, unless `MSYS_NO_PATHCONV=1` |
| `swap-window -d` | moves the active-window mark anyway |
| `@ID` window ids | `display -p -t %P '#{window_id}'` disagrees with `list-windows`, and `select-window -t @ID` does nothing |
| `kill-pane -t %ID` | has taken down another session's window |
| `new-window -c DIR`, `split-window -c DIR` | ignores `-c`; pane starts in the client's cwd (3.3.8) |
| `-t S:W.N` | off by one against the listed `pane_index` (3.3.8) |
| `-t S:NAME` (window name) | falls back to the active window (3.3.8) |
| `#{automatic-rename}` in `list-windows -F` | prints the global value (`on`) for every window; `show -wv -t S:W automatic-rename` gives the window's own, `off` after `new-window -n` or `rename-window` (3.4.0) |
| `break-pane -s …` | ignores `-s`; moves the active pane, usually the agent's own (3.3.8) |

Rules that follow (`fanout` keeps them for its commands; these are for anything you
type by hand):

- Address a pane in your own session by its bare `%ID`; in any other session only as
  `S:W`, with `W` read fresh from `tmux list-windows -t S -F '#{window_index}
  #{pane_id}'` right before.
- Type a line with `fanout send`. After a `send-keys … Enter` by hand, capture the pane and check that
  the line was taken.
- Close a window with `fanout close`: it kills the pane's process tree by the pid
  `list-windows -t S -F '#{pane_id} #{pane_pid}'` gives (`taskkill /T /F`, after
  checking the pid's parent is `psmux`), never by `kill-pane` / `kill-window`;
  afterwards `ListAgents` must still list every other session. By hand, wrap the
  listing in `@(…)` before indexing it: one line of output is a string, and `[0]`
  of it is its first character (a pid of `3`).
- Reorder windows with `move-window -d` by `S:W` only, then list them and confirm
  each `%ID` landed where intended. Stop at the first mismatch.
- Pane shells are pwsh (`default-shell "pwsh"` in `psmux.conf`): `send-keys` text must
  be pwsh syntax. Send literal text plus named keys (`Enter`, `BSpace`); skip
  `send-keys C-<letter>`, which latches the pane's ConPTY (psmux #588, see the comment
  in `psmux.conf`).
- Tests of these commands run in a throwaway session you create and kill, with every
  target written `S:W` for that session: a bare `%ID` lands in your own.
