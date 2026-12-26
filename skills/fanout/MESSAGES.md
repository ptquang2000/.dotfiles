# Messages to the sessions

The coordinator sends only three kinds of message: the answer to an action request, a management notice
(restart, close, coordinator change), and the words that the user asked you to pass on, as they are.

## Addressing

**Send to `KEY [ref]`, never to the bare name.** Each restart leaves an offline row with the same name, and
the bare name then fails with "N agents are named KEY".

1. After each open, start or restart, run `ListAgents` one time and read only its first page. The new
   session is the row whose `tmux <session>:@<win>.%<pane>` has the pane that `fanout` printed.
2. Write the ref in the Key column: `ABC-123-ios [3e9e6e]`.
3. After a resume, run `ListAgents` before the first send: the tool knows only a ref that it showed in this
   session. A changed ref means that the session restarted: correct the ledger.

A row on another host is not in `ListAgents`: send to its pane and read its outbox (local rules).

## Answer and notice

- The first line is one full sentence: what it is, and who sends it. The recipient sees only that line as a
  preview. Then the id of the request, and "Reply with SendMessage to `<your name>`" if you need a reply.
- A notice to many sessions goes in one turn, with one `SendMessage` for each.
- An action request comes as `KEY | POST-READY | …` or `KEY | NEED | …`. Record it, do it (WRITES.md § Gate
  every write), and answer. `KEY | POSTED | …` is not a request: record it, with no answer.
- A `[Cross-session delivery notice]` means that the session's user must approve the message. Send the user
  the notice line for that session.

## End report

Each session sends one report before it ends (RALPH.md § End report). It reads your name from the
`Coordinator:` line. When one comes:

1. Add it to the requests as it is: `R<n> <date> — KEY end report`.
2. Set the row's `State`: `live, WAIT <date>`, `live, HANDED-OFF <date>`, `live, DONE <date>` or `live,
   STOPPED <date>`.
3. If `waits on user:` is not `none`, send the notice line. On `HANDED-OFF` from a kind that is not `ralph`,
   do SESSIONS.md § Restart steps 2–3. Do nothing more: do not answer, and do not read the notes.

A session that ended with no report: read `.spec/KEY/` one time and set the row from what is there, else
`live, STOPPED <date>`.

## Ralph sessions

- **Read before you ask.** The state is on disk: `.spec/KEY/PROGRESS.md`, and `IDEA.md` when it is done.
- **Answer a `Needs human` by message.** It reads the message at a break in its work. If a whole new entry
  passes with no answer, type into the pane.
- **A new run on a done ticket**: write the new prompt to `.spec/KEY/brief.md`, then open the key again with
  `ralph KEY -p` (SKILL.md step 3). The old run moves to `.spec/KEY/archive/<n>/`. `PROMPT.md` is replaced
  and `RULES.md` stays, so make sure that a rule given by message is in `RULES.md`.

## Typing into a pane

A message goes past the input box, so it is the default. Type only when a session waits on a prompt, which
holds its messages, or when it is on another host.

**A line of text**: `fanout send S %PANE '<text>'`. You do not wait for the user when the box has text. The
command clears the box first: it puts the draft into Claude's stash (Ctrl+S), sends the line, and Claude puts
the draft back. It works while the session works. It does not use `Escape` or `Ctrl+C`, which stop the turn.
Use it, and not a raw `send-keys`. It exits 4, and sends nothing, only when:

- somebody types in the box now → try again in some minutes;
- the box and the stash have a draft each → tell the user which pane;
- the pane is psmux with a draft in the box (a Ctrl key hangs it) → use `SendMessage` or wait.

**A permission prompt**: decline it and steer the retry. `tmux send-keys -t %ID Escape` (on a host: `winssh
HOST tmux send-keys -t <S>:<W> Escape`), then send the instruction in a form that its hooks allow ("write that
note with the Write tool"). Do not send `1` (Yes): the approval is the user's. If no retry can avoid the
prompt, the user answers it in that window.

To look at a pane: `tmux capture-pane -p -t %ID`. Grey text in the box is a suggestion that nobody typed, and
`fanout` knows the difference.
