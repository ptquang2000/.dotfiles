#!/usr/bin/env python3
# Tests for fanout_ledger.py: a frozen local ledger read through to the live one
# on a host, with a fake winssh. FakeHost is shared with test_allow_pr.py
# and test_no_ask_stop.py.
#
#   python3 ~/.claude/hooks/test_fanout_ledger.py

import os
import shutil
import stat
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fanout_ledger  # noqa: E402

# The machine's real ~/work/.fanout/FANOUT.md must not reach a test: every test
# (and the hooks it runs as subprocesses) sees a home that does not exist,
# unless a test sets its own.
os.environ['FANOUT_HOME'] = os.path.join(tempfile.gettempdir(), 'fanout-home-test-none-%d' % os.getpid())

REMOTE = r'C:\Users\me\work\web\.worktree\FANOUT.md'

FAKE = r'''#!/bin/sh
# fake winssh: HOST Get-Content -Raw -Encoding utf8 PATH -> $FAKE_HOSTS/HOST/<PATH with \ and : as _>
echo "$*" >> "$FAKE_HOSTS/calls.log"
[ "$1" = DOWN-HOST ] && exit 255
[ "${WINSSH_RETRY_DELAYS-unset}" = "" ] || exit 3
[ "$2 $3 $4 $5" = "Get-Content -Raw -Encoding utf8" ] || exit 2
f="$FAKE_HOSTS/$1/$(printf %s "$6" | tr '\\:' '__')"
[ -f "$f" ] || exit 1
cat "$f"
'''


class FakeHost:
    """A fake winssh and the files on its fake hosts, set in os.environ (the
    hooks run as subprocesses and inherit it) until stop()."""

    def __init__(self):
        self.dir = tempfile.mkdtemp()
        self.exe = os.path.join(self.dir, 'winssh')
        with open(self.exe, 'w') as f:
            f.write(FAKE)
        os.chmod(self.exe, os.stat(self.exe).st_mode | stat.S_IXUSR)
        self.saved = {k: os.environ.get(k) for k in ('FANOUT_WINSSH', 'FAKE_HOSTS', 'XDG_CACHE_HOME')}
        os.environ.update(FANOUT_WINSSH=self.exe, FAKE_HOSTS=self.dir,
                          XDG_CACHE_HOME=os.path.join(self.dir, 'cache'))

    def put(self, text, host='UP-HOST', path=REMOTE):
        d = os.path.join(self.dir, host)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, path.replace('\\', '_').replace(':', '_')), 'w', encoding='utf-8') as f:
            f.write(text)

    def calls(self):
        try:
            with open(os.path.join(self.dir, 'calls.log')) as f:
                return f.read().splitlines()
        except OSError:
            return []

    def stop(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.dir)


def frozen(host='UP-HOST', path=REMOTE, prose=False):
    """A frozen local ledger's head naming the live one."""
    if prose:
        head = '> FROZEN 2026-11-06 ~17:25 by fanout-24: the live ledger is %s %s (coordinator fanout-25). Do not resume from this copy.\n\n' % (host, path)
    else:
        head = 'Live ledger: %s %s\n\n' % (host, path)
    return head + '# Fanout — web (frozen copy)\nCoordinator: fanout-24\n'


@unittest.skipIf(os.name == 'nt', 'remote ledgers are read from macOS/Linux only')
class Read(unittest.TestCase):
    def setUp(self):
        self.host = FakeHost()
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, '.worktree', 'K-1'))
        self.cwd = os.path.join(self.root, '.worktree', 'K-1')

    def tearDown(self):
        self.host.stop()
        shutil.rmtree(self.root)

    def local(self, text):
        with open(os.path.join(self.root, '.worktree', 'FANOUT.md'), 'w', encoding='utf-8') as f:
            f.write(text)

    def test_no_ledger(self):
        self.assertIsNone(fanout_ledger.read(self.cwd))

    def test_plain_local_ledger(self):
        self.local('# Fanout\nCoordinator: fanout-7\n')
        led = fanout_ledger.read(self.cwd)
        self.assertFalse(led['remote'])
        self.assertIn('fanout-7', led['text'])
        self.assertEqual(fanout_ledger.main_clone(led['local']), self.root)
        self.assertEqual(self.host.calls(), [])

    def test_live_ledger_line(self):
        self.local(frozen())
        self.host.put('# Fanout — live\nCoordinator: fanout-32 —\n')
        led = fanout_ledger.read(self.cwd)
        self.assertTrue(led['remote'])
        self.assertEqual(led['source'], 'UP-HOST ' + REMOTE)
        self.assertIn('fanout-32 —', led['text'])
        self.assertEqual(led['local'], os.path.join(self.root, '.worktree', 'FANOUT.md'))

    def test_frozen_prose(self):
        self.local(frozen(prose=True))
        self.host.put('Coordinator: fanout-32\n')
        self.assertIn('fanout-32', fanout_ledger.read(self.cwd)['text'])

    def test_unreachable_reads_nothing(self):
        for host in ('DOWN-HOST', 'UP-HOST'):
            self.local(frozen(host=host))
            led = fanout_ledger.read(self.cwd)
            self.assertTrue(led['remote'])
            self.assertIsNone(led['text'], host)
        self.host.put('   \n')
        self.assertIsNone(fanout_ledger.read(self.cwd)['text'])  # empty output

    def test_no_winssh_reads_nothing(self):
        self.local(frozen())
        self.host.put('Coordinator: fanout-32\n')
        os.environ['FANOUT_WINSSH'] = os.path.join(self.root, 'missing-winssh')
        self.assertIsNone(fanout_ledger.read(self.cwd)['text'])

    def test_pointer_only_in_head(self):
        self.local('# Fanout\n' + 'x\n' * 30 + 'Live ledger: UP-HOST %s\n' % REMOTE)
        self.host.put('Coordinator: fanout-32\n')
        led = fanout_ledger.read(self.cwd)
        self.assertFalse(led['remote'])
        self.assertEqual(self.host.calls(), [])

    def test_unsafe_pointer_ignored(self):
        for line in ('Live ledger: UP-HOST C:\\x\\notes.md', 'Live ledger: UP-HOST /tmp/FANOUT.md',
                     'Live ledger: UP-HOST C:\\x;rm\\FANOUT.md', 'Live ledger: UP;HOST C:\\x\\FANOUT.md'):
            self.local(line + '\n')
            self.assertFalse(fanout_ledger.read(self.cwd)['remote'], line)
        self.assertEqual(self.host.calls(), [])

    def test_cache(self):
        self.local(frozen())
        self.host.put('Coordinator: fanout-32\n')
        self.assertIn('fanout-32', fanout_ledger.read(self.cwd, max_age=120)['text'])
        self.host.put('Coordinator: fanout-33\n')
        # Within max_age: the cached copy, no new call.
        self.assertIn('fanout-32', fanout_ledger.read(self.cwd, max_age=120)['text'])
        self.assertEqual(len(self.host.calls()), 1)
        # max_age 0 always fetches, and refreshes the cache.
        self.assertIn('fanout-33', fanout_ledger.read(self.cwd)['text'])
        self.assertIn('fanout-33', fanout_ledger.read(self.cwd, max_age=120)['text'])
        # An old cache is fetched again.
        cache = fanout_ledger.cache_path('UP-HOST', REMOTE)
        old = time.time() - 600
        os.utime(cache, (old, old))
        self.host.put('Coordinator: fanout-34\n')
        self.assertIn('fanout-34', fanout_ledger.read(self.cwd, max_age=120)['text'])

    def test_cache_not_used_when_host_down_and_fresh_asked(self):
        self.local(frozen())
        self.host.put('Coordinator: fanout-32\n')
        fanout_ledger.read(self.cwd)
        shutil.rmtree(os.path.join(self.host.dir, 'UP-HOST'))
        self.assertIsNone(fanout_ledger.read(self.cwd)['text'])


class Home(unittest.TestCase):
    """The home ledger ~/work/.fanout/FANOUT.md (FANOUT_HOME here): read first,
    the old <clone>/.worktree/FANOUT.md only without it."""

    def setUp(self):
        self.saved = os.environ['FANOUT_HOME']
        self.work = tempfile.mkdtemp()
        self.home = os.path.join(self.work, '.fanout')
        os.environ['FANOUT_HOME'] = self.home
        self.clone = os.path.join(self.work, 'web')
        self.other = os.path.join(self.work, 'app-ios')
        for c in (self.clone, self.other):
            os.makedirs(os.path.join(c, '.git'))
            os.makedirs(os.path.join(c, '.worktree', 'K-1', 'src'))
        self.cwd = os.path.join(self.clone, '.worktree', 'K-1', 'src')

    def tearDown(self):
        os.environ['FANOUT_HOME'] = self.saved
        shutil.rmtree(self.work)

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)

    def test_home_first(self):
        self.write(os.path.join(self.clone, '.worktree', 'FANOUT.md'), 'Coordinator: fanout-old\n')
        self.write(os.path.join(self.home, 'FANOUT.md'), 'Coordinator: fanout-new\n')
        led = fanout_ledger.read(self.cwd)
        self.assertEqual(led['local'], os.path.join(self.home, 'FANOUT.md'))
        self.assertIn('fanout-new', led['text'])

    def test_old_ledger_without_home(self):
        self.write(os.path.join(self.clone, '.worktree', 'FANOUT.md'), 'Coordinator: fanout-old\n')
        led = fanout_ledger.read(self.cwd)
        self.assertIn('fanout-old', led['text'])
        self.assertEqual(fanout_ledger.main_clone(led['local'], self.cwd), self.clone)

    def test_home_found_from_any_cwd(self):
        self.write(os.path.join(self.home, 'FANOUT.md'), 'Coordinator: fanout-new\n')
        self.assertIn('fanout-new', fanout_ledger.read(tempfile.gettempdir())['text'])

    def test_main_clone_from_cwd(self):
        led = os.path.join(self.home, 'FANOUT.md')
        self.assertEqual(fanout_ledger.main_clone(led, self.cwd), self.clone)
        self.assertEqual(fanout_ledger.main_clone(led, self.other), self.other)
        self.assertEqual(fanout_ledger.main_clone(led, os.path.join(self.other, '.git')), self.other)

    def test_clones_lists_work_siblings(self):
        led = os.path.join(self.home, 'FANOUT.md')
        self.assertEqual(fanout_ledger.clones(led, self.cwd), [self.clone, self.other])
        self.assertEqual(fanout_ledger.clones(led, self.work)[1:], [self.other, self.clone])
        old = os.path.join(self.clone, '.worktree', 'FANOUT.md')
        self.assertEqual(fanout_ledger.clones(old, self.cwd), [self.clone])


class Worktrees(unittest.TestCase):
    """A worktree in the coordinator's folder (<home>/<clone name>/KEY) names its
    clone by its .git file; an old one by the .worktree component."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.saved = os.environ.get('FANOUT_HOME')
        os.environ['FANOUT_HOME'] = os.path.join(self.root, '.fanout')
        self.clone = os.path.join(self.root, 'repo')
        os.makedirs(os.path.join(self.clone, '.git', 'worktrees', 'K-1'))

    def tearDown(self):
        if self.saved is None:
            os.environ.pop('FANOUT_HOME', None)
        else:
            os.environ['FANOUT_HOME'] = self.saved
        shutil.rmtree(self.root)

    def test_new_place(self):
        wt = fanout_ledger.worktree_dir(self.clone, 'K-1')
        self.assertEqual(wt, os.path.join(self.root, '.fanout', 'repo', 'K-1'))
        os.makedirs(os.path.join(wt, 'src'))
        with open(os.path.join(wt, '.git'), 'w') as f:
            f.write('gitdir: %s\n' % os.path.join(self.clone, '.git', 'worktrees', 'K-1'))
        self.assertEqual(fanout_ledger.clone_of(os.path.join(wt, 'src')), self.clone)

    def test_work_hub(self):
        conf = os.path.join(self.root, 'rig.conf')
        with open(conf, 'w') as f:
            f.write('WORKHUB_DIR=~/old\nWORKHUB_DIR = ~/hub \n')
        with mock.patch.dict(os.environ, {'RIG_CONF': conf}):
            del os.environ['FANOUT_HOME']
            os.environ.pop('WORKHUB_DIR', None)
            self.assertEqual(fanout_ledger.home_dir(), os.path.join(os.path.expanduser('~'), 'hub', '.fanout'))
            os.environ['WORKHUB_DIR'] = self.root
            self.assertEqual(fanout_ledger.home_dir(), os.path.join(self.root, '.fanout'))
            os.environ.update(RIG_CONF=os.devnull, WORKHUB_DIR='')
            self.assertEqual(fanout_ledger.home_dir(), os.path.join(os.path.expanduser('~'), 'work', '.fanout'))

    def test_old_place(self):
        self.assertEqual(fanout_ledger.clone_of(os.path.join(self.clone, '.worktree', 'K-1', 'src')), self.clone)


if __name__ == '__main__':
    unittest.main()
