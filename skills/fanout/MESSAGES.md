# Messaging the sessions

The coordinator sends three kinds of message to a session and no other: the answer to an action
request (a credential, an action with a token done), a management notice
(restart, close, coordinator change, token threshold), and words the user asked you to
pass on, as they are.

## Addressing

A row whose `Host` is not `local` is not in `ListAgents`: send to its pane and read its
outbox (local rules). The rest of this file is for local rows.

`ListAgents` lists each local Claude session as `name [ref]`, with your own name and a
state (`idle` or busy: the session reads the message now or after its turn). Put your
name in each request, so that replies come back to you.

**Send to `KEY [ref]`, never to the bare name.** Each restart of a key leaves its old
sessions as offline Remote Control rows with the same name, and a send to the bare
name then fails with "N agents are named KEY".

1. After each `fanout open`, `fanout start` or restart, run `ListAgents` one time and
   read only its first page: live and idle sessions come first, and the offline rows
   after them cost tokens. The new session is the row whose `tmux
   <session>:@<win>.%<pane>` is the pane that `fanout` printed. (No CLI prunes the
   offline rows; the user can archive them at claude.ai/code.)
2. Write its ref in the Key column: `ABC-123-ios [3e9e6e]`. The hooks read the key
   before the ref.
3. Send to `KEY [ref]`. The tool knows only a ref that a listing or an error showed in
   this session, so after a resume run `ListAgents` before the first send. A changed
   ref means that the session restarted: update the ledger.

`fanout` cannot print the ref: no field of `~/.claude/sessions/<pid>.json` or of
`claude agents --json` has it. The pane is the key that lasts.

## Answer and notice

- First line: one full sentence that says what it is and who sends it (the recipient
  sees only that line as a preview).
- The request id it answers, if any, and "Reply with SendMessage to `<your name>`" when
  a reply is necessary.
- One message to each session that needs it. A notice to many sessions goes in one
  turn, one `SendMessage` each.

An action request comes as a `<cross-session-message from-name="KEY">` turn
(`KEY | POST-READY | ...`, `KEY | NEED | ...`). Record it in the ledger's Requests, do it
(WRITES.md § Gate every write), and send the answer. A `KEY | POSTED | <kind> | <id>` line
is not a request: record it in the ledger, and send no answer.

A `[Cross-session delivery notice]` means that a session holds or refused the message:
its user must approve it in that window. Send the user the notice line for that session
(SKILL.md § When to tell the user).

## End report

Each session sends one report before it writes `DONE` or `WAIT`, hands off, or exits
(RALPH.md § End report). It reads your name from the ledger's `Coordinator:` line, so
keep that line current. A host's session writes it to its outbox.

    KEY | DONE|WAIT|HANDED-OFF|STOPPED | <result, one line> | notes: <path> | waits on user: <what, or none>

The local rules can ask for more parts in this line, and for gates before a `DONE`.

When one comes:

1. Add it to the ledger's Requests as it is, under a new `R<n>` (`<date> — KEY end
   report`).
2. Mark the row's `State`, with `live` first because the hooks read it: `live, WAIT
   <date>`, `live, HANDED-OFF <date>`, `live, DONE <date>`, `live, STOPPED <date>`.
3. Do nothing more about the task: do not answer, and do not read the notes. A
   `HANDED-OFF` from another kind than `ralph` gets SESSIONS.md § Restart steps 2–3.
   If `waits on user:` is not `none`, send the user the notice line for the session
   (SKILL.md § When to tell the user): do not copy the wait text. A `DONE`,
   `HANDED-OFF` or `STOPPED` with `waits on user: none` needs no notice. An action request
   in the same turn is a separate message (§ Answer and notice).

A session that ended with no report (a crash, a kill) keeps its `live` row. Look at
`.spec/KEY/` one time and set the row from what is there (`DONE`, `WAIT`, `HANDOFF`),
else mark it `live, STOPPED <date>`.

## Ralph sessions

A `ralph` session works until `.spec/KEY/DONE` exists: its Stop hook sends it into the
next pass each time it stops, so it is almost never `idle`.

- **Read before you ask.** Its state is on disk: `.spec/KEY/PROGRESS.md` (one entry per
  pass, `Needs human` questions included), `PROMPT.md`, and `IDEA.md` when done (an old
  run: SESSIONS.md § Ledger). Progress is a file read, not a message.
- **Answer a `Needs human` item by message.** The session records the answer and
  continues. It reads a message at a break in its work. If a message stays unanswered
  for a whole new `PROGRESS.md` entry, type into the pane (§ Typing into a pane).
- **A new run on the ticket.** At `DONE` the session ends and `ralph` closes its
  window. Write the prompt to `~/work/.fanout/KEY.prompt.txt`, then open the key again
  with `'ralph KEY -p'`, `--kind K` and `--prompt-file` (SKILL.md step 3). If the pane is
  still there, use `fanout start --kind K S %PANE` with the same line (type `/exit` first if
  Claude is still in it). The finished run moves to `.spec/KEY/archive/<n>/`, and the
  new run starts from its `IDEA.md`.
- A ticket or GitHub write that it wants goes through WRITES.md § Gate every write.

## Typing into a pane

Messages go past the input box, so they are the default. When a session waits on a
permission prompt or a question, messages wait behind it. Then use the pane:
`tmux capture-pane -p -t %ID` to read, `tmux send-keys -t %ID '<text>' Enter` to answer.

Answer a **permission prompt** by declining it and steering the retry:
`tmux send-keys -t %ID Escape` (on a host: `winssh HOST tmux send-keys -t <S>:<W>
Escape`), capture until the input box shows, then send the instruction in a form its
hooks allow ("write that note with the Write tool", "use `outbox KEY '<line>'` on its
own"). Do not type `1` (Yes): that approves the prompt for that session, and the
auto-mode classifier denies it. A prompt that no retry can avoid, such as a write
the user keeps, is the user's to answer in that window.

Read the input box first: the `❯` line between the two rules above the status line.
Text the user typed and did not send is still there, and send-keys adds to it and sends
both. An idle session can also show a **prompt suggestion** there: grey text nobody
typed, which plain `capture-pane` prints like typed text. To tell them apart:

- `promptSuggestionEnabled: false` in `~/.claude/settings.json`, or
  `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=false` → suggestions are off, and text in the
  box was typed.
- Else read with colours: `tmux capture-pane -e -p -t %ID`. Typed text follows `❯ ` in
  the default colour, with only `\e[0m` before it. A suggestion has a dim (`\e[2m`) or
  grey (`\e[38;5;2xxm`) attribute.
- If you are still not sure, treat it as typed: send nothing into that box, and tell
  the user which pane has text.
