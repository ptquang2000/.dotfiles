# Opening a session: its kind and its Remote Control

## Session kinds

Each session starts with the model and effort of its kind. The model list and the
model and effort of each kind are config, not text here: `SESSION_MODELS` and
`SESSION_KINDS` in `rig.conf`. Read the current values there. To change a kind or take a
model out, change rig.conf, not `availableModels` in the Claude
settings.

- **Start** with `--kind K`: `fanout open --kind K`, `fanout start --kind K`, or
  `ralph --kind K` (ralph's default kind is `ralph`). It puts the kind's `--model M
  --effort E` into the line. The kind goes in the ledger's `Kind` column, and a restart
  uses the same kind.
- **The user's word** on a model or effort overrides the kind: give `--model` and
  `--effort` in the line, with no `--kind`, and write it in `Kind` (`code (opus/high)`).
- **Refused**: each start path (`fanout open`, `fanout start`, `ralph` and its restart
  after a handoff) refuses a model that `SESSION_MODELS` leaves out, and a 1M-window
  model (`opus[1m]`). Every session keeps the 400K compact window (SESSIONS.md § Token
  check). A `claude` line with no `--kind` and no `--model` is refused too, because it
  would take the settings' default.

Pick the kind by what the prompt asks; a prompt with two kinds takes the heavier one:

| Kind | Work | Why |
|---|---|---|
| coordinator | manages the sessions (SKILL.md § What the coordinator does) | it checks each action request before it writes |
| `ralph` | `ralph KEY` with no prompt: explore the ticket | its passes go deep by repetition |
| `code` | investigate, change code, review, debug | the reasoning is the work |
| `docs` | write or edit a doc, skill, ticket or PR text | prose in a set scope; high effort pays for the wording |
| `run` | build, test, drive a VM, test machine or mobile device; a check after a merge | mostly commands and their output |
| `deep` | a hard problem where a `code` or `ralph` session made no progress in two passes, or the user asks for Fable | the most capable model, at about 3.5× the cost of Opus (USAGE.md § What one limit is). Use it for the stuck step only, then go back to `code`, and only under USAGE.md § Budget rule |
| `lookup` | a quick read: a ticket field, a file, a status | one or two tool calls |

High effort on a coordinator, `code` or `ralph` session only when the user asks for it
on that session.

**Fewer, longer sessions.** A new session costs tokens before it does any work, and it reads
its skills again. Before you start one, check that no live session has the same ticket or
area (SKILL.md § A new task from the user), and give a short review to your own subagent.

## Remote Control

Each session of a fanout has Remote Control on, so the user can watch or steer it from
claude.ai or the phone. `ralph` starts each one with `--remote-control ralph-KEY`; a
coordinator start has `--remote-control 'NAME'`, where `NAME` is `fanout-<n+1>`.

- **Start**: `claude -n 'NAME' --remote-control 'NAME' --model …`, with the prompt last
  from `fanout open`'s `--prompt-file`. The flag's value is optional, so a prompt right
  after it becomes the name and the claude.ai title (500 characters at most). A longer
  title fails the start with `Session create failed 400: title: maximum string length
  is 500`, and the session runs without Remote Control.
- **A running session** (also your own, which the user started): `fanout rename S PANE
  NAME`. An active Remote Control takes the `/rename` title; one that is off is turned on
  as `/remote-control NAME`. Its last line is `remote control: on | failed: <reason>`.
- **Check** in the start's lines (`remote control: on | failed: … | ?`): a live
  session's status line ends in `/rc` (`/rc connecting…` while it connects), and
  `/remote-control` opens a panel with the session URL. A failure shows `Remote Control
  failed · <reason>`. `?` → it was not connected yet: capture again. The debug log
  (`claude --debug-file <path> …`) has the `[bridge:repl]` state.
- **When it failed**, the session still works: continue with its ticket. A name or
  prompt in the wrong place → `/exit` it and start it again correctly (SESSIONS.md
  § Restart). Else retry with `fanout rename S PANE NAME`. If it fails again, the cause
  is outside the skill (login, org policy, network; `claude doctor`): write
  `RC failed: <reason>` in the report and the ledger row.
- `remoteControlAtStartup: true` in `~/.claude/settings.json` turns it on for each
  interactive session. The command still has the flag, because the flag also names the
  session.
