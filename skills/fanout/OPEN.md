# Open a session

## Session kinds

A session starts with the model and the effort of its kind. The values are config: `SESSION_KINDS` and
`SESSION_MODELS` in `rig.conf`. Read them there, and change them there, not in the Claude settings. Pick the
kind by what the prompt asks. If it has two kinds, take the heavier one.

| Kind | Work | Why |
|---|---|---|
| `coordinator` | manages the sessions | it checks each action request before it writes |
| `ralph` | `ralph KEY` with no prompt: explore the ticket | the passes go deep by repetition |
| `code` | investigate, change code, review, debug | the reasoning is the work |
| `docs` | write a doc, a skill, a ticket or a PR text | prose in a set scope |
| `run` | build, test, drive a VM or a device; a check after a merge | mostly commands and their output |
| `deep` | a problem on which a `code` or `ralph` session is stuck (RALPH.md § Stuck), or the user asks for it | the most capable model. Use it for the stuck step only, under USAGE.md § Budget rule |
| `lookup` | a quick read: a ticket field, a file, a status | one or two tool calls |

- `--kind K` works for `fanout open`, `fanout start` and `ralph` (its default is `ralph`). Write the kind in
  the ledger: a restart uses it again.
- The user's word on a model or an effort wins: give `--model` and `--effort` in the line, with no `--kind`,
  and write `code (opus/high)` in the ledger. High effort needs that word. The one exception is RALPH.md
  § Stuck.
- Each start refuses a model that is not in `SESSION_MODELS`, a 1M-window model, and a `claude` line with
  neither `--kind` nor `--model`.
- **Few, long sessions.** A new session costs tokens before it works. First check that no live session has the
  ticket or the area. Give a short review to your own subagent.

## The start line

`fanout open` makes a detached window `KEY`, types the `cd` and `<start>`, and waits for Claude's input box. It
prints `<window index> <pane id> KEY`, the last lines of the pane, and the state of Remote Control.

- `<start>` is one line in the syntax of the pane's shell (pwsh under psmux), **without the prompt**.
  `--prompt-file` makes the shell read the prompt from the file (`-` is stdin), so no quote can break the line.
- Give `--prompt-file` and its file as two arguments, or with `=`. In a zsh helper, write
  `${4:+--prompt-file=$4}`.
- `-m N` sets a maximum of passes, if the user wants one. The permission mode is `auto`.
- On a finished run, `ralph KEY` only prints its `IDEA.md`. `-p` starts a new run.

## When the open stops

- **Exit 1, a shell error**: the window is closed. Correct `<start>` and open again.
- **Exit 5, a dialog**: the window stays. Claude asks one time for each folder that it does not know.
  - *Trust this folder*: trust runs the hooks of the repo. Read the `hooks` of `.claude/settings.json` and
    `settings.local.json`, and `.mcp.json`. If you would run all of it yourself, close the pane and open again
    with `--trust` (`-Trust`). Else ask the user.
  - *New MCP server*: `--trust` continues without it. If the brief needs the server, pick it by hand: `tmux
    send-keys -t %PANE Down`, look at the `❯` line, then `Enter`.

## Remote Control

Each session has Remote Control on, so that the user can steer it from claude.ai or the phone. `ralph` names it
`ralph-KEY`. A coordinator starts with `--remote-control 'fanout-<n>'`.

- Always give the flag a name of its own: a prompt right after the flag becomes the name. A title over 500
  characters fails the start of Remote Control.
- **Check** it in the lines of the start (`remote control: on | failed: … | ?`). On `?`, look at the pane again:
  `/rc` at the end of the status line means on.
- **Turn it on or rename** a running session, also your own: `fanout rename S PANE NAME`.
- **When it failed**, the session still works. Try `fanout rename` one time. If it fails again, the cause is
  outside (login, org policy, network; `claude doctor`): write `RC failed: <reason>` in the ledger.
