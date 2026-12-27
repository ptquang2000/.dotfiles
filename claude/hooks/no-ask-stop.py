#!/usr/bin/env python3
# no-ask-stop.py -- Stop hook: don't let a session end its turn on a question,
# and don't let a full fanout session end its turn before it hands off.
#
# Sessions should run until the task is done without waiting on the user. The
# usual way they stall is ending a turn with "Should I commit this?" / "Want me
# to rerun it?". When the last assistant text ends in a question, this blocks
# the stop once and tells the session to decide and carry on. The second time
# (stop_hook_active) it lets the stop through, so a session that truly needs
# the user can still stop -- and can never loop here.
#
# Token yield (fanout skill, SESSIONS.md § Token check): a session in a ticket
# fanout -- the coordinator (named fanout-*, or named on its ledger's
# `Coordinator:` line) or a `live` ledger row's KEY -- whose context (the last
# assistant message's input + cache_read + cache_creation tokens) is at or over
# its threshold is blocked until it hands off. Thresholds come from the ledger's
# `Token threshold:` line (capped under auto-compaction), else 280k coordinator /
# 200k session on the 400K default compact window (COMPACT_AT). The ledger is
# <work hub>/.fanout/FANOUT.md (fanout_ledger.py), else (an old fanout) the first .worktree/FANOUT.md
# (or FANOUT.md) at or above the session's cwd; a
# frozen copy whose head says `Live ledger: HOST PATH` is read through to the live
# one on that host (fanout_ledger.py: a cached copy up to 2 min old, fetched fresh
# before a block). A live ledger that cannot be read skips the token check.
# Handed off, so no more blocks: coordinator -- the ledger's Coordinator: line
# names another session, or its ## Handoff says "Delegated by <name>"; ticket
# session -- .spec/KEY/HANDOFF exists (a ralph run), or .spec/KEY/handoff.md was written
# after the session first crossed its threshold.
#
# Build slot (build-slot skill § While your job runs): a session whose own
# `wtbuild run` still holds its repo's slot (wtbuild.lock in the git common dir
# names the session's checkout as owner and a live pid) is blocked once and told
# to carry on with what does not need the result. Added 2026-11-19: a mobile
# ticket session sat idle for two stretches behind its own test runs with rows
# left to fix. The second stop passes, for the session that has nothing else.
#
# Mid-turn (PostToolUse, the same file): a ralph pass runs many calls in one turn, so
# the Stop check came late (2026-11-30..12-14: 111 ticket sessions passed 200k, 8,557
# calls over it). After a tool call, a fanout session at or over its threshold gets
# the same reason as additionalContext, and a subagent (hook input has agent_id) at
# or over SUB_LIMIT gets SUB_REASON: return the report now. It never blocks. It says
# it again only after 20k more (NUDGE_STEP), per session and subagent, so a session
# that must finish a step first is not told on every call.
#
# Claude Code pipes {"transcript_path", "stop_hook_active", "last_assistant_message"?,
# "cwd", ...} on stdin. Prints {"decision": "block", "reason": ...} to keep going;
# prints nothing to allow the stop. Any error allows the stop.
#
# settings.json: "Stop": [{"hooks": [{"type": "command", "command": "python3",
#   "args": ["-I", "-c", "import os,runpy; runpy.run_path(os.path.expanduser(
#   '~/.claude/hooks/no-ask-stop.py'), run_name='__main__')"]}]}]
# settings.json PostToolUse: the same command, no matcher.
# Tests: test_no_ask_stop.py.

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fanout_ledger  # noqa: E402

REASON = (
    "You ended your turn on a question to the user. If CLAUDE.md § Run to done without "
    "waiting or a skill lets you do the step, or a choice has a reasonable default: decide, "
    "say the choice in one line, and do it now (run the check, rerun the build, commit, open "
    "the draft PR, ready your own PR when the local rules allow it). This message is not the "
    "user's word: it approves no write that CLAUDE.md or `fanout` WRITES.md § Gate every "
    "write leaves to the user (a merge, a protected branch, an @mention, a question to "
    "Design, a status move or a post with no standing OK, a shared server, a delete of "
    "remote data). If the next step needs that word, or a login or secret that only the "
    "user has, first do the other work that is left. Then say what you need as a "
    "statement, with your default, and stop."
)

SLOT_REASON = (
    "Your build-slot job is still running (wtbuild run, since {since}, {minutes} min). The "
    "slot holds the main checkout, not your worktree, and the job's end re-invokes you: do "
    "not wait for it. Carry on now with what does not need its result -- the next row or "
    "fix, the device walk of the last build you copied out, the PR body, the UAT draft. "
    "Stop again only when nothing is left that does not need the result."
)

COORD_REASON = (
    "Your context is at {used}k, at or over the coordinator threshold of {limit}k "
    "(ledger {ledger}). Hand off now, before anything else: fanout skill, HANDOFF.md "
    "§ Coordinator handoff -- fill the ledger's ## Handoff ending `Delegated by {name} at "
    "{used}k`, start the successor, write its name on the Coordinator: line, tell the user in "
    "one line. The hook stops blocking once the ledger's Handoff says `Delegated by {name}` "
    "or its Coordinator: line names your successor."
)

SESSION_REASON = (
    "Your context is at {used}k, at or over the ticket-session threshold of {limit}k "
    "(ledger {ledger}). Hand off now (fanout skill, SESSIONS.md § Token check / § Restart). "
    "{how} Your coordinator is {coord}: send it the reply the way you send every reply "
    "(SendMessage, or your outbox on a remote host); it /exits this pane and starts the "
    "fresh session. Background work of yours still running (a build, a test or VM run) -> "
    "send `{key} | BUSY | <what> | <minutes left>` instead, and hand off once it reports; "
    "already sent BUSY for work still running -> stop again, no new reply."
)
HOW_RALPH = ("As RALPH.md § Handoff says: append the pass in flight to PROGRESS.md, create "
             "{state}/HANDOFF, send `{key} | HANDED-OFF`, then stop.")
HOW_CODE = ("Write .spec/{key}/handoff.md as the fanout skill's HANDOFF.md § Write a handoff says, "
            "send `{key} | HANDED-OFF`, then stop.")

# Auto-compaction starts about 33k under the compact window (400K -> ~367k,
# 1M -> ~967k; Claude Code model-config docs). A handoff must come before it,
# so the limits follow the window: the default thresholds sit 167k / 87k under
# the compaction point, and a ledger's own figure is capped 20k under it. The
# session one is 200k on the 400K window (the user, 2026-12-08: context over 150k
# cost 16% of a week; a handoff costs one new start).
COMPACT_OFFSET, SESSION_MARGIN, COORD_MARGIN, CAP_MARGIN = 33, 167, 87, 20


def parse_window_k(v):
    """'400000', '400k', '1M' -> 400 / 1000 (k tokens); None when unreadable."""
    m = re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*([kKmM]?)\s*', str(v))
    if not m:
        return None
    n, unit = float(m.group(1)), m.group(2).lower()
    k = n * 1000 if unit == 'm' else n if unit == 'k' else n / 1000
    return int(k) if k >= 100 else None


def compact_window_k():
    """The auto-compact window, as Claude Code resolves it: the env var, then the
    user's settings.json autoCompactWindow, else the 400K default of 1M models."""
    k = parse_window_k(os.environ.get('CLAUDE_CODE_AUTO_COMPACT_WINDOW', ''))
    if k:
        return k
    try:
        with open(os.path.expanduser('~/.claude/settings.json')) as f:
            k = parse_window_k(json.load(f).get('autoCompactWindow', ''))
    except (OSError, ValueError, AttributeError):
        k = None
    return k or 400


COMPACT_AT = compact_window_k() - COMPACT_OFFSET
DEFAULT_LIMITS = {'coordinator': COMPACT_AT - COORD_MARGIN, 'session': COMPACT_AT - SESSION_MARGIN}
LIMIT_CAP = COMPACT_AT - CAP_MARGIN
COORD_NAME = re.compile(r'^fanout(-\d+)?$')

# Markdown that can trail the real last character: emphasis, code, quotes, brackets.
TRAIL = ' \t\r\n*_`>)]"\''


def last_text_from_transcript(path):
    last = ''
    with open(path, errors='ignore') as f:
        for line in f:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get('type') != 'assistant':
                continue
            for b in (m.get('message') or {}).get('content') or []:
                if isinstance(b, dict) and b.get('type') == 'text' and b.get('text', '').strip():
                    last = b['text']
    return last


def ends_on_question(text):
    text = text.rstrip(TRAIL)
    if not text.endswith('?'):
        return False
    # Only the closing paragraph counts: a question quoted mid-answer is fine.
    para = re.split(r'\n\s*\n', text)[-1]
    return '?' in para


def used_tokens(usage):
    return sum(usage.get(k) or 0 for k in
               ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'))


def parse_time(ts):
    try:
        return datetime.fromisoformat(ts.replace('Z', '+00:00')).timestamp()
    except (AttributeError, ValueError):
        return None


def transcript_state(path, limits):
    """(session name, context used by the last main-thread reply, and for each
    limit the time of the first reply at or over it)."""
    name, used, crossed = '', 0, {}
    with open(path, errors='ignore') as f:
        for line in f:
            # Parse only the lines that can matter: transcripts run to tens of MB.
            if '"agent-name"' in line or '"custom-title"' in line:
                try:
                    m = json.loads(line)
                except ValueError:
                    continue
                if m.get('type') == 'agent-name' and m.get('agentName'):
                    name = m['agentName']
                elif m.get('type') == 'custom-title' and m.get('customTitle') and not name:
                    name = m['customTitle']
            elif '"usage"' in line and '"assistant"' in line:
                try:
                    m = json.loads(line)
                except ValueError:
                    continue
                if m.get('type') != 'assistant' or m.get('isSidechain'):
                    continue
                usage = (m.get('message') or {}).get('usage')
                if not isinstance(usage, dict):
                    continue
                used = used_tokens(usage)
                for k, limit in limits.items():
                    if k not in crossed and used >= limit * 1000:
                        crossed[k] = parse_time(m.get('timestamp'))
    return name, used, crossed


def read_ledger(text):
    """{'coordinator', 'limits', 'handoff', 'live'} from a FANOUT.md's text."""
    led = {'coordinator': '', 'limits': dict(DEFAULT_LIMITS), 'handoff': '', 'live': set()}
    if not text:
        return led
    m = re.search(r'^Coordinator:\s*(\S+)', text, re.M)
    if m:
        led['coordinator'] = m.group(1)
    m = re.search(r'^Token threshold:(.*)$', text, re.M)
    if m:
        for key, pat in (('session', r'sessions?\D*?(\d+)\s*k'), ('coordinator', r'coordinator\D*?(\d+)\s*k')):
            n = re.search(pat, m.group(1), re.I)
            if n:
                led['limits'][key] = min(int(n.group(1)), LIMIT_CAP)
    m = re.search(r'^## Handoff\s*$(.*?)(?=^#|\Z)', text, re.M | re.S)
    if m:
        led['handoff'] = m.group(1)
    m = re.search(r'^## Sessions\s*$(.*?)(?=^#|\Z)', text, re.M | re.S)
    state = 5  # | Key | Window | Pane | Branch | Kind | State |, unless the header says
    for row in (m.group(1) if m else '').splitlines():
        cells = [c.strip() for c in row.strip().strip('|').split('|')]
        if cells and cells[0].lower() == 'key' and 'State' in cells:
            state = cells.index('State')  # | Key | Host | Window | ... | State |
        elif len(cells) > state and cells[state].lower().startswith('live'):
            # The Key cell may carry the session's SendMessage ref: `ABC-1 [44d716]`.
            led['live'].add(cells[0].split()[0] if cells[0].split() else '')  # `KEY [ref]`, `KEY (r1)`
    return led


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


CACHE_AGE = 120


def yield_reason(hook, cleanup=True):
    """The block reason when this fanout session is over its token threshold and
    has not handed off yet, else ''. A remote live ledger read from the cache is
    fetched fresh before it blocks."""
    reason, cached = yield_check(hook, CACHE_AGE, cleanup)
    if reason and cached:
        reason, _ = yield_check(hook, 0, cleanup)
    return reason


def yield_check(hook, max_age, cleanup=True):
    """(reason, whether the ledger was a remote one read with max_age > 0)."""
    path = hook.get('transcript_path')
    if not path:
        return '', False
    found = fanout_ledger.read(hook.get('cwd') or os.getcwd(), max_age)
    if found and found['text'] is None:
        return '', False  # the live ledger is on a host that did not answer
    ledger = found['local'] if found else None
    led = read_ledger(found['text'] if found else None)
    name, used, crossed = transcript_state(path, led['limits'])
    if not name:
        return '', False
    cached = bool(found and found['remote'] and max_age > 0)
    shown = found['source'] if found else 'none found: default thresholds'
    return session_reason(hook, name, used, crossed, led, ledger, shown, cleanup), cached


WEEK = 7 * 86400
CLEANUP_REASON = (
    "The weekly limit reset at {reset} and the last fanout cleanup was {last}. Run `fanout "
    "cleanup` now (fanout CLEANUP.md § Weekly cleanup), report its lines in one message, "
    "then carry on.")


def cleanup_reason():
    """CLEANUP_REASON when the weekly limit has reset since the last `fanout cleanup`,
    else ''. The status line saves the next reset (~/.claude/state/weekly-reset);
    the one before it is a week earlier. `fanout cleanup` writes its time to
    <ledger dir>/last-cleanup."""
    def num(p):
        try:
            with open(p) as f:
                return float(f.read().split()[0])
        except (OSError, ValueError, IndexError):
            return None
    nxt = num(os.environ.get('FANOUT_WEEKLY_RESET') or
              os.path.join(os.path.expanduser('~'), '.claude', 'state', 'weekly-reset'))
    if nxt is None:
        return ''
    reset = nxt - WEEK if nxt > time.time() else nxt
    last = num(os.path.join(fanout_ledger.home_dir(), 'last-cleanup'))
    if last is not None and last >= reset:
        return ''
    show = lambda t: datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M')
    return CLEANUP_REASON.format(reset=show(reset), last=show(last) if last else 'never')


def session_reason(hook, name, used, crossed, led, ledger, shown, cleanup=True):
    if COORD_NAME.match(name) or name == led['coordinator']:
        if led['coordinator'] and led['coordinator'] != name:
            return ''  # a successor has taken over; this one is retired
        if re.search(r'Delegated by\s+`?' + re.escape(name) + r'(?![\w-])', led['handoff']):
            return ''
        limit = led['limits']['coordinator']
        if used < limit * 1000:
            return cleanup_reason() if cleanup else ''
        return COORD_REASON.format(used=used // 1000, limit=limit, ledger=shown, name=name)
    if name not in led['live']:
        return ''
    limit = led['limits']['session']
    if used < limit * 1000:
        return ''
    cwd = hook.get('cwd') or os.getcwd()
    root = fanout_ledger.main_clone(ledger, cwd)
    # ralph.pid marks a ralph run; an old run (before 2026-12-26) has its files in .ralph/.
    old = os.path.isdir(os.path.join(cwd, '.ralph', name))
    state = ('.ralph/' if old else '.spec/') + name
    ralph = old or os.path.exists(os.path.join(cwd, state, 'ralph.pid'))
    if ralph and os.path.exists(os.path.join(cwd, state, 'HANDOFF')):
        return ''
    since = crossed.get('session')
    for spec in (os.path.join(cwd, '.spec', name, 'handoff.md'),
                 os.path.join(fanout_ledger.worktree_dir(root, name), '.spec', name, 'handoff.md'),
                 os.path.join(root, '.worktree', name, '.spec', name, 'handoff.md')):
        t = mtime(spec)
        if t is not None and since is not None and t >= since:
            return ''
    how = (HOW_RALPH if ralph else HOW_CODE).format(key=name, state=state)
    return SESSION_REASON.format(used=used // 1000, limit=limit, ledger=shown, how=how,
                                 coord=led['coordinator'] or 'named on the ledger\'s Coordinator: line',
                                 key=name)


def alive(pid):
    """True if the process runs. On Windows os.kill(pid, 0) is no check: 0 is
    CTRL_C_EVENT, so it sends a Ctrl+C to the console's processes."""
    if os.name == 'nt':
        import ctypes
        k = ctypes.windll.kernel32
        handle, code = k.OpenProcess(0x1000, False, pid), ctypes.c_ulong()  # QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        ok = k.GetExitCodeProcess(handle, ctypes.byref(code))
        k.CloseHandle(handle)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def slot_reason(hook):
    """SLOT_REASON when the checkout at the session's cwd holds its repo's build
    slot through a `wtbuild run` that is still alive, else ''."""
    cwd = hook.get('cwd') or os.getcwd()
    r = subprocess.run(['git', '-C', cwd, 'rev-parse', '--path-format=absolute', '--show-toplevel',
                        '--git-common-dir'], capture_output=True, text=True, timeout=5)
    if r.returncode != 0:
        return ''
    top, common = r.stdout.splitlines()[:2]
    try:
        with open(os.path.join(common, 'wtbuild.lock')) as f:
            lock = dict(line.strip().split('=', 1) for line in f if '=' in line)
    except OSError:
        return ''
    if os.path.realpath(lock.get('owner', '')) != os.path.realpath(top) or not lock.get('pid', '').isdigit():
        return ''
    if not alive(int(lock['pid'])):
        return ''
    since = int(lock.get('since') or 0)
    return SLOT_REASON.format(since=datetime.fromtimestamp(since).strftime('%H:%M'),
                              minutes=max(0, int(datetime.now().timestamp() - since) // 60))


# A subagent's context limit. Subagents are for run work in a small context (fanout
# RALPH.md § Run work), but in 2026-11-30..12-14 they averaged 148k, and the reads
# above 120k cost $107: a new subagent (~45k start) is cheaper than a long one.
SUB_LIMIT, NUDGE_STEP, TAIL_BYTES = 120, 20, 4 << 20

SUB_REASON = (
    "Your context is at {used}k, at or over the subagent limit of {limit}k (each call sends "
    "it all again). Finish the step in flight, write its evidence where the brief says, and "
    "return your report now: what is done, the evidence paths, and what is left. Do not "
    "start a new step. The parent gives what is left to a new subagent.")


def tail_state(path, sidechain=False):
    """(session name, context of the last reply) from the end of the transcript:
    a main-thread reply, or with sidechain a subagent's own transcript. The name
    line repeats through a transcript, so the tail has it."""
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - TAIL_BYTES))
            lines = f.read().decode('utf-8', 'ignore').splitlines()
    except OSError:
        return '', 0
    name, used = '', 0
    for line in reversed(lines):
        if not used and '"usage"' in line and '"assistant"' in line:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            u = (m.get('message') or {}).get('usage')
            if m.get('type') == 'assistant' and sidechain == bool(m.get('isSidechain')) and isinstance(u, dict):
                used = used_tokens(u)
        elif not name and ('"agent-name"' in line or '"custom-title"' in line):
            try:
                m = json.loads(line)
            except ValueError:
                continue
            name = m.get('agentName') or m.get('customTitle') or ''
        if name and used:
            break
    return name, used


def nudge_due(hook, who, used):
    """True one time for each NUDGE_STEP k of growth, per session and subagent."""
    d = os.path.join(os.path.expanduser('~'), '.claude', 'state', 'context-nudge')
    p = os.path.join(d, re.sub(r'[^\w.-]', '_', '%s-%s' % (hook.get('session_id') or 'x', who)))
    step = used // (NUDGE_STEP * 1000)
    try:
        with open(p) as f:
            if int(f.read().strip() or -1) >= step:
                return False
    except (OSError, ValueError):
        pass
    os.makedirs(d, exist_ok=True)
    with open(p, 'w') as f:
        f.write(str(step))
    return True


def post_tool_reason(hook):
    """The PostToolUse note for a session or subagent over its limit, else ''."""
    path = hook.get('transcript_path')
    if not path:
        return ''
    aid = hook.get('agent_id')
    if aid:
        sub = os.path.join(os.path.splitext(path)[0], 'subagents', 'agent-%s.jsonl' % aid)
        _, used = tail_state(sub, sidechain=True)
        if used >= SUB_LIMIT * 1000 and nudge_due(hook, aid, used):
            return SUB_REASON.format(used=used // 1000, limit=SUB_LIMIT)
        return ''
    name, used = tail_state(path)
    if not name:
        return ''
    found = fanout_ledger.read(hook.get('cwd') or os.getcwd(), CACHE_AGE)
    led = read_ledger(found['text'] if found else None)
    coord = COORD_NAME.match(name) or name == led['coordinator']
    if not coord and name not in led['live']:
        return ''
    if used < led['limits']['coordinator' if coord else 'session'] * 1000:
        return ''
    reason = yield_reason(hook, cleanup=False)
    return reason if reason and nudge_due(hook, 'main', used) else ''


def post_tool(hook):
    try:
        reason = post_tool_reason(hook)
    except Exception:
        reason = ''
    if reason:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse',
                                                 'additionalContext': reason}}))


def main():
    hook = json.load(sys.stdin)
    if hook.get('hook_event_name') == 'PostToolUse':
        post_tool(hook)
        return
    if hook.get('stop_hook_active'):
        return
    try:
        reason = yield_reason(hook)
    except Exception:
        reason = ''
    if reason:
        print(json.dumps({'decision': 'block', 'reason': reason}))
        return
    text = hook.get('last_assistant_message')
    if not isinstance(text, str):
        path = hook.get('transcript_path')
        text = last_text_from_transcript(path) if path else ''
    if ends_on_question(text):
        print(json.dumps({'decision': 'block', 'reason': REASON}))
        return
    try:
        reason = slot_reason(hook)
    except Exception:
        reason = ''
    if reason:
        print(json.dumps({'decision': 'block', 'reason': reason}))


if __name__ == '__main__':  # the test imports alive()
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
