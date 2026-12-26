#!/usr/bin/env python3
# Tests for no-ask-stop.py: feed it Stop hook JSON on stdin, as Claude Code
# does, and check whether it blocks the stop.
#
#   python3 ~/.claude/hooks/test_no_ask_stop.py

import ctypes
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_fanout_ledger import FakeHost, frozen  # noqa: E402

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'no-ask-stop.py')


# A 1M compact window by default, so the ledger figures below (400k/300k) stand
# uncapped; the Compact tests set their own window.
WINDOW = {'CLAUDE_CODE_AUTO_COMPACT_WINDOW': '1M', 'FANOUT_WEEKLY_RESET': os.devnull}


def run(data, window=None, **extra_env):
    env = {**os.environ, **WINDOW, **extra_env}
    if 'HOME' in extra_env:
        env['USERPROFILE'] = extra_env['HOME']  # the home of Python on Windows
    if window:
        env['CLAUDE_CODE_AUTO_COMPACT_WINDOW'] = window
    r = subprocess.run([sys.executable, '-I', HOOK], input=data if isinstance(data, str) else json.dumps(data),
                       capture_output=True, text=True, timeout=30, env=env)
    return r.returncode, r.stdout.strip()


def blocks(text, **extra):
    code, out = run({'hook_event_name': 'Stop', 'stop_hook_active': False,
                     'last_assistant_message': text, **extra})
    assert code == 0
    return bool(out) and json.loads(out)['decision'] == 'block'


class Stop(unittest.TestCase):
    def test_should_i(self):
        self.assertTrue(blocks('Build passed.\n\nShould I commit and push this?'))

    def test_want_me_to_bold(self):
        self.assertTrue(blocks('Done with the fix.\n\n**Want me to rerun the build?**'))

    def test_done_statement(self):
        self.assertFalse(blocks('Committed 3f2a1c and posted the UAT comment on ABC-6039.'))

    def test_question_mid_answer(self):
        self.assertFalse(blocks('You asked "why does it fail?"\n\nIt fails because JAVA_HOME is unset. Fixed in setup.sh.'))

    def test_needs_user_statement(self):
        self.assertFalse(blocks('Blocked: the CI server needs you to sign in (`ci login`). Everything else is done.'))

    def test_second_stop_allowed(self):
        code, out = run({'stop_hook_active': True, 'last_assistant_message': 'Should I go ahead?'})
        self.assertEqual((code, out), (0, ''))

    def slot(self, owner_is_cwd=True, pid=None):
        """A repo whose build slot is held; returns the cwd to stop in."""
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        subprocess.run(['git', 'init', '-q', d], check=True)
        owner = os.path.realpath(d) if owner_is_cwd else '/somewhere/else'
        with open(os.path.join(d, '.git', 'wtbuild.lock'), 'w') as f:
            f.write('owner=%s\ncommit=abc\nsince=1795068228\nhost=h\npid=%s\n' % (owner, os.getpid() if pid is None else pid))
        return d

    def test_own_running_slot_job_blocks_once(self):
        d = self.slot()
        self.assertTrue(blocks('Tests are running in the build slot; I will read them when they finish.', cwd=d))
        code, out = run({'hook_event_name': 'Stop', 'stop_hook_active': True,
                         'last_assistant_message': 'Still waiting on the slot job.', 'cwd': d})
        self.assertEqual(out, '')

    def test_slot_held_by_another_or_finished_allows(self):
        self.assertFalse(blocks('Waiting for the slot.', cwd=self.slot(owner_is_cwd=False)))
        dead = subprocess.Popen([sys.executable, '-c', 'pass'])
        dead.wait()
        self.assertFalse(blocks('Build finished.', cwd=self.slot(pid=dead.pid)))
        self.assertFalse(blocks('Acquired by hand.', cwd=self.slot(pid='')))
        self.assertFalse(blocks('Not a repo.', cwd=tempfile.gettempdir()))

    def test_bad_input_allows(self):
        self.assertEqual(run('not json'), (0, ''))

    def test_reads_transcript(self):
        lines = [
            {'type': 'user', 'message': {'role': 'user', 'content': 'fix it'}},
            {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Fixed.\n\nShall I push?'}]}},
            {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Bash', 'id': 'x', 'input': {}}]}},
        ]
        with tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False) as f:
            f.write('\n'.join(json.dumps(l) for l in lines))
        try:
            code, out = run({'stop_hook_active': False, 'transcript_path': f.name})
            self.assertIn('block', out)
        finally:
            os.unlink(f.name)


LEDGER = """# Fanout -- demo
Coordinator: {coord}   Pane: %68 (work:2)   Tokens (at): 95k
Token threshold: sessions {s}k, coordinator {c}k

## Sessions
| Key | Window | Pane | Branch | Kind | State | Jira status | Tokens (at) |
|---|---|---|---|---|---|---|---|
| ABC-1 | 3 | %70 | ABC-1 | code | live 2026-11-04 | Triage | 10k |
| ABC-2 | — | — | ABC-2 | code | closed 2026-11-03 | Triage | 20k |

## Handoff

{handoff}

### R1 2026-11-04 -- a round kept under Handoff, as real ledgers do
Delegated by fanout-99 at 310k (an old handoff quoted in a round, not the Handoff itself)
"""


class Alive(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('no_ask_stop', HOOK)
        self.hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.hook)

    def test_live_and_dead_pid(self):
        self.assertTrue(self.hook.alive(os.getpid()))
        dead = subprocess.Popen([sys.executable, '-c', ''])
        dead.wait()
        self.assertFalse(self.hook.alive(dead.pid))

    def test_windows_sends_no_signal(self):
        # os.kill(pid, 0) is a Ctrl+C there: it ended the test run itself.
        def exit_code(value):
            def get(handle, ref):
                ref._obj.value = value
                return 1
            return get
        for handle, value, want in ((7, 259, True), (7, 0, False), (0, 259, False)):
            windll = mock.Mock()
            windll.kernel32.OpenProcess.return_value = handle
            windll.kernel32.GetExitCodeProcess.side_effect = exit_code(value)
            with mock.patch.object(ctypes, 'windll', windll, create=True), \
                    mock.patch.object(os, 'name', 'nt'), mock.patch.object(os, 'kill') as kill:
                self.assertEqual(self.hook.alive(42), want)
            kill.assert_not_called()
            self.assertEqual(windll.kernel32.CloseHandle.call_count, 1 if handle else 0)


class Yield(unittest.TestCase):
    """Token yield: a fanout session over its threshold is held until it hands off."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, '.worktree', 'ABC-1'))

    def tearDown(self):
        shutil.rmtree(self.root)

    def ledger(self, coord='fanout-7', s=400, c=300, handoff='(empty)', threshold=True):
        text = LEDGER.format(coord=coord, s=s, c=c, handoff=handoff)
        if not threshold:
            text = text.replace('Token threshold: sessions %dk, coordinator %dk\n' % (s, c), '')
        with open(os.path.join(self.root, '.worktree', 'FANOUT.md'), 'w') as f:
            f.write(text)

    def transcript(self, name, *used_k):
        lines = [{'type': 'agent-name', 'agentName': name, 'sessionId': 's'}]
        for i, k in enumerate(used_k):
            lines.append({'type': 'assistant', 'isSidechain': False, 'timestamp': '2026-11-04T0%d:00:00.000Z' % i,
                          'message': {'content': [{'type': 'text', 'text': 'Recorded the replies.'}],
                                      'usage': {'input_tokens': 2, 'cache_creation_input_tokens': 1000,
                                                'cache_read_input_tokens': k * 1000}}})
        path = os.path.join(self.root, 'transcript.jsonl')
        with open(path, 'w') as f:
            f.write('\n'.join(json.dumps(l) for l in lines) + '\n')
        return path

    def stop(self, name, used_k, cwd=None, active=False, earlier=(), window=None, **env):
        code, out = run({'hook_event_name': 'Stop', 'stop_hook_active': active,
                         'transcript_path': self.transcript(name, *earlier, used_k),
                         'cwd': cwd or self.root, 'last_assistant_message': 'Recorded the replies.'},
                        window=window, **env)
        self.assertEqual(code, 0)
        return json.loads(out)['reason'] if out else ''

    def test_coordinator_over_threshold_blocks(self):
        self.ledger()
        reason = self.stop('fanout-7', 487)
        self.assertIn('488k', reason)
        self.assertIn('300k', reason)
        self.assertIn('Coordinator handoff', reason)
        self.assertIn('Delegated by fanout-7', reason)

    def test_coordinator_under_threshold_allows(self):
        self.ledger()
        self.assertEqual(self.stop('fanout-7', 250), '')

    def weekly(self, reset, last=None):
        p = os.path.join(self.root, 'weekly-reset')
        with open(p, 'w') as f:
            f.write('%d\n' % reset)
        if last is not None:
            with open(os.path.join(self.root, 'last-cleanup'), 'w') as f:
                f.write('%d\n' % last)
        return {'FANOUT_WEEKLY_RESET': p, 'FANOUT_HOME': self.root}

    def test_coordinator_weekly_cleanup_due(self):
        self.ledger()
        now = int(time.time())
        reason = self.stop('fanout-7', 250, **self.weekly(now + 86400))  # last reset 6 days ago
        self.assertIn('fanout cleanup', reason)
        self.assertIn('never', reason)
        self.assertIn('fanout cleanup', self.stop('fanout-7', 250, **self.weekly(now + 86400, now - 8 * 86400)))

    def test_coordinator_weekly_cleanup_done(self):
        self.ledger()
        now = int(time.time())
        self.assertEqual(self.stop('fanout-7', 250, **self.weekly(now + 86400, now - 86400)), '')
        # A reset already passed whose file the status line has not renewed yet.
        self.assertIn('fanout cleanup', self.stop('fanout-7', 250, **self.weekly(now - 60, now - 3 * 86400)))

    def test_session_gets_no_cleanup(self):
        self.ledger()
        self.assertEqual(self.stop('ABC-1', 100, cwd=os.path.join(self.root, '.worktree', 'ABC-1'),
                                   **self.weekly(int(time.time()) + 86400)), '')

    def test_coordinator_ledger_threshold(self):
        self.ledger(c=200)
        self.assertIn('200k', self.stop('fanout-7', 250))

    def test_coordinator_default_threshold_without_line(self):
        self.ledger(c=500, threshold=False)
        self.assertIn('280k', self.stop('fanout-7', 290, window='400k'))

    def test_session_default_threshold_without_line(self):
        self.ledger(s=500, threshold=False)
        wt = os.path.join(self.root, '.worktree', 'ABC-1')
        self.assertEqual(self.stop('ABC-1', 190, cwd=wt, window='400000'), '')
        self.assertIn('200k', self.stop('ABC-1', 210, cwd=wt, window='400000'))

    def test_defaults_follow_a_1m_window(self):
        self.ledger(s=500, c=500, threshold=False)
        self.assertEqual(self.stop('fanout-7', 870, window='1M'), '')
        self.assertIn('880k', self.stop('fanout-7', 890, window='1M'))

    def test_ledger_threshold_capped_under_compaction(self):
        self.ledger(s=400)  # 400k is past the ~367k compaction of a 400K window
        wt = os.path.join(self.root, '.worktree', 'ABC-1')
        self.assertIn('347k', self.stop('ABC-1', 350, cwd=wt, window='400k'))

    def test_coordinator_named_on_ledger_line(self):
        self.ledger(coord='coord-work')
        self.assertIn('Coordinator handoff', self.stop('coord-work', 310))

    def test_coordinator_without_ledger_uses_default(self):
        other = tempfile.mkdtemp()
        try:
            self.assertIn('280k', self.stop('fanout-3', 310, cwd=other, window='400k'))
        finally:
            shutil.rmtree(other)

    def test_delegated_allows(self):
        self.ledger(handoff='User asked: x. Next step: y. Delegated by fanout-7 at 310k')
        self.assertEqual(self.stop('fanout-7', 320), '')

    def test_delegated_by_other_name_still_blocks(self):
        # fanout-7's own name is not fanout-70's, nor a Delegated line outside ## Handoff.
        self.ledger(coord='fanout-7', handoff='Delegated by fanout-70 at 310k')
        self.assertIn('Coordinator handoff', self.stop('fanout-7', 320))
        self.ledger(coord='fanout-99')
        self.assertEqual(self.stop('fanout-99', 100), '')
        self.assertIn('Coordinator handoff', self.stop('fanout-99', 320))

    def test_successor_on_ledger_retires_old_coordinator(self):
        self.ledger(coord='fanout-8')
        self.assertEqual(self.stop('fanout-7', 500), '')

    def test_renamed_session_goes_by_its_last_name(self):
        # `fanout rename` types /rename, which appends a custom-title and an
        # agent-name record: the last agent-name is the session's name.
        self.ledger()
        path = self.transcript('work-06', 487)
        with open(path, 'a') as f:
            for rec in ({'type': 'custom-title', 'customTitle': 'fanout-7', 'sessionId': 's'},
                        {'type': 'agent-name', 'agentName': 'fanout-7', 'sessionId': 's'}):
                f.write(json.dumps(rec) + '\n')
        code, out = run({'hook_event_name': 'Stop', 'stop_hook_active': False, 'transcript_path': path,
                         'cwd': self.root, 'last_assistant_message': 'Recorded the replies.'})
        self.assertEqual(code, 0)
        self.assertIn('Delegated by fanout-7', json.loads(out)['reason'])

    def test_stop_hook_active_allows(self):
        self.ledger()
        self.assertEqual(self.stop('fanout-7', 487, active=True), '')

    def test_session_over_threshold_blocks(self):
        self.ledger()
        reason = self.stop('ABC-1', 410, cwd=os.path.join(self.root, '.worktree', 'ABC-1'))
        self.assertIn('400k', reason)
        self.assertIn('.spec/ABC-1/handoff.md', reason)
        self.assertIn('ABC-1 | HANDED-OFF', reason)
        self.assertIn('fanout-7', reason)

    def test_session_under_threshold_allows(self):
        self.ledger()
        self.assertEqual(self.stop('ABC-1', 350, cwd=os.path.join(self.root, '.worktree', 'ABC-1')), '')

    def test_closed_row_or_unknown_session_allows(self):
        self.ledger()
        self.assertEqual(self.stop('ABC-2', 900), '')
        self.assertEqual(self.stop('scratch', 900), '')

    def test_session_handoff_written_after_crossing_allows(self):
        self.ledger()
        wt = os.path.join(self.root, '.worktree', 'ABC-1')
        spec = os.path.join(wt, '.spec', 'ABC-1')
        os.makedirs(spec)
        handoff = os.path.join(spec, 'handoff.md')
        with open(handoff, 'w') as f:
            f.write('task, done, in flight, next step')
        # Crossed at 01:00; handoff written at 02:00 -> handed off.
        t = datetime_ts('2026-11-04T02:00:00Z')
        os.utime(handoff, (t, t))
        self.assertEqual(self.stop('ABC-1', 420, cwd=wt, earlier=(300, 405)), '')
        # Written before the crossing (the handoff this session resumed from) -> still blocks.
        t = datetime_ts('2026-11-04T00:30:00Z')
        os.utime(handoff, (t, t))
        self.assertIn('HANDED-OFF', self.stop('ABC-1', 420, cwd=wt, earlier=(300, 405)))

    def test_ralph_session(self):
        self.ledger()
        wt = os.path.join(self.root, '.worktree', 'ABC-1')
        # The run's folder is .spec/KEY; .ralph/KEY, while it is there, is an old run's.
        for top, mark in (('.spec', 'ralph.pid'), ('.ralph', 'PROGRESS.md')):
            state = os.path.join(wt, top, 'ABC-1')
            os.makedirs(state)
            open(os.path.join(state, mark), 'w').close()
            reason = self.stop('ABC-1', 410, cwd=wt)
            self.assertIn('RALPH.md', reason)
            self.assertIn(top + '/ABC-1/HANDOFF', reason)
            open(os.path.join(state, 'HANDOFF'), 'w').close()
            self.assertEqual(self.stop('ABC-1', 410, cwd=wt), '')

    def test_sidechain_usage_ignored(self):
        self.ledger()
        path = self.transcript('fanout-7', 100)
        with open(path, 'a') as f:
            f.write(json.dumps({'type': 'assistant', 'isSidechain': True,
                                'message': {'usage': {'input_tokens': 900000}}}) + '\n')
        code, out = run({'stop_hook_active': False, 'transcript_path': path, 'cwd': self.root,
                         'last_assistant_message': 'ok.'})
        self.assertEqual(out, '')

    def test_question_still_blocks_under_threshold(self):
        self.ledger()
        code, out = run({'stop_hook_active': False, 'transcript_path': self.transcript('fanout-7', 100),
                         'cwd': self.root, 'last_assistant_message': 'Should I send it?'})
        self.assertIn('question', json.loads(out)['reason'])


class HostColumn(Yield):
    """SESSIONS.md's table has a Host column before Window: State is found by its header."""

    def ledger(self, **kw):
        super().ledger(**kw)
        p = os.path.join(self.root, '.worktree', 'FANOUT.md')
        with open(p) as f:
            text = f.read()
        text = text.replace('| Key | Window |', '| Key | Host | Window |').replace('|---|', '|---|---|', 1)
        text = text.replace('| ABC-1 | 3 |', '| ABC-1 | local | 3 |').replace('| ABC-2 | — |', '| ABC-2 | local | — |')
        with open(p, 'w') as f:
            f.write(text)


@unittest.skipIf(os.name == 'nt', 'remote ledgers are read from macOS/Linux only')
class RemoteLedger(Yield):
    """The local ledger is a frozen copy (an old coordinator, no live rows); the live
    one is on a host and names this coordinator and the live sessions."""

    def setUp(self):
        super().setUp()
        self.host = FakeHost()
        with open(os.path.join(self.root, '.worktree', 'FANOUT.md'), 'w') as f:
            f.write(frozen() + '## Sessions\n| Key | Window | Pane | Branch | Kind | State |\n')

    def tearDown(self):
        self.host.stop()
        super().tearDown()

    def live(self, **kw):
        self.host.put(LEDGER.format(**dict(dict(coord='fanout-32', s=400, c=300, handoff='(empty)'), **kw)))

    def test_coordinator_over_threshold_blocks(self):
        self.live()
        reason = self.stop('fanout-32', 310)
        self.assertIn('Coordinator handoff', reason)
        self.assertIn('UP-HOST C:\\Users', reason)

    def test_coordinator_under_threshold_and_delegated_allow(self):
        self.live()
        self.assertEqual(self.stop('fanout-32', 250), '')
        self.live(handoff='Delegated by fanout-32 at 310k')
        self.assertEqual(self.stop('fanout-32', 320), '')

    def test_live_session_row(self):
        self.live()
        wt = os.path.join(self.root, '.worktree', 'ABC-1')
        self.assertIn('HANDED-OFF', self.stop('ABC-1', 410, cwd=wt))
        self.assertIn('fanout-32', self.stop('ABC-1', 410, cwd=wt))
        self.assertEqual(self.stop('ABC-2', 900), '')

    def test_live_row_key_with_ref(self):
        # The Key cell carries the session's SendMessage ref (fanout MESSAGES.md § Addressing).
        self.host.put(LEDGER.format(coord='fanout-32', s=400, c=300, handoff='(empty)')
                      .replace('| ABC-1 | 3 |', '| ABC-1 [44d716] | 3 |'))
        wt = os.path.join(self.root, '.worktree', 'ABC-1')
        self.assertIn('HANDED-OFF', self.stop('ABC-1', 410, cwd=wt))

    def test_unreachable_skips_the_check(self):
        with open(os.path.join(self.root, '.worktree', 'FANOUT.md'), 'w') as f:
            f.write(frozen(host='DOWN-HOST'))
        self.assertEqual(self.stop('fanout-32', 900), '')
        self.assertEqual(self.stop('fanout-24', 900), '')

    def test_cached_copy_refetched_before_blocking(self):
        self.live()
        self.assertEqual(self.stop('fanout-32', 250), '')  # fetched, cached
        calls = len(self.host.calls())
        self.assertEqual(self.stop('fanout-32', 250), '')
        self.assertEqual(len(self.host.calls()), calls)  # the cache, no fetch
        # Handed off since the cache was filled: the fresh read before the block sees it.
        self.live(handoff='Delegated by fanout-32 at 310k')
        self.assertEqual(self.stop('fanout-32', 320), '')
        self.assertEqual(len(self.host.calls()), calls + 1)

    def test_question_still_blocks(self):
        with open(os.path.join(self.root, '.worktree', 'FANOUT.md'), 'w') as f:
            f.write(frozen(host='DOWN-HOST'))
        code, out = run({'stop_hook_active': False, 'transcript_path': self.transcript('fanout-32', 100),
                         'cwd': self.root, 'last_assistant_message': 'Should I send it?'})
        self.assertIn('question', json.loads(out)['reason'])


def datetime_ts(iso):
    from datetime import datetime
    return datetime.fromisoformat(iso.replace('Z', '+00:00')).timestamp()


class PostTool(Yield):
    """Mid-turn: after a tool call, a note (never a block) to a fanout session over its
    threshold and to a subagent over SUB_LIMIT, again only after 20k more."""

    def post(self, name, used_k, cwd=None, agent=None, sub_k=None):
        path = self.transcript(name, used_k)
        hook = {'hook_event_name': 'PostToolUse', 'session_id': 'sess1', 'tool_name': 'Bash',
                'transcript_path': path, 'cwd': cwd or self.root}
        if agent:
            hook['agent_id'] = agent
            d = os.path.join(os.path.splitext(path)[0], 'subagents')
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, 'agent-%s.jsonl' % agent), 'w') as f:
                f.write(json.dumps({'type': 'assistant', 'isSidechain': True, 'message': {
                    'usage': {'input_tokens': 1, 'cache_read_input_tokens': sub_k * 1000}}}) + '\n')
        code, out = run(hook, HOME=self.root)
        self.assertEqual(code, 0)
        if not out:
            return ''
        o = json.loads(out)
        self.assertNotIn('decision', o)
        return o['hookSpecificOutput']['additionalContext']

    def test_session_over_threshold_told_once_per_20k(self):
        self.ledger()
        wt = os.path.join(self.root, '.worktree', 'ABC-1')
        self.assertIn('Hand off now', self.post('ABC-1', 410, cwd=wt))
        self.assertEqual(self.post('ABC-1', 415, cwd=wt), '')
        self.assertIn('Hand off now', self.post('ABC-1', 421, cwd=wt))

    def test_session_under_threshold_or_not_live(self):
        self.ledger()
        self.assertEqual(self.post('ABC-1', 390, cwd=os.path.join(self.root, '.worktree', 'ABC-1')), '')
        self.assertEqual(self.post('ABC-2', 450), '')
        self.assertEqual(self.post('', 450), '')

    def test_coordinator_gets_no_cleanup_mid_turn(self):
        self.ledger()
        env = self.weekly(int(time.time()) + 86400)
        path = self.transcript('fanout-7', 250)
        code, out = run({'hook_event_name': 'PostToolUse', 'session_id': 's', 'transcript_path': path,
                         'cwd': self.root}, HOME=self.root, **env)
        self.assertEqual(out, '')

    def test_subagent_over_limit(self):
        self.assertIn('return your report now', self.post('ABC-1', 50, agent='a1', sub_k=125))
        self.assertEqual(self.post('ABC-1', 50, agent='a1', sub_k=130), '')
        self.assertIn('at 141k', self.post('ABC-1', 50, agent='a1', sub_k=141))
        self.assertEqual(self.post('ABC-1', 50, agent='a2', sub_k=100), '')


if __name__ == '__main__':
    unittest.main()
