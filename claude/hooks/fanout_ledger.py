# fanout_ledger.py -- find and read a fanout's ledger for the hooks
# (allow-pr.py, no-ask-stop.py), following a frozen local copy to the
# live ledger on a Windows host.
#
# The ledger is FANOUT.md in .fanout of the work hub (one per machine, for all repos).
# The hub is WORKHUB_DIR, in the environment or in rig.conf, else ~/work. FANOUT_HOME
# overrides the .fanout folder, the tests use it. Without it, the old
# place: the first .worktree/FANOUT.md (or FANOUT.md) at or above the session's
# cwd, so a fanout started before the move keeps working. When the coordinator moves the live ledger to a host and the
# local one stays as a frozen copy, the local copy's head (its first 20 lines)
# names the live one, the way fanout SESSIONS.md § Ledger says:
#
#   Live ledger: WINHOST-1 C:\Users\me\work\.fanout\FANOUT.md
#
# (the older prose "> FROZEN ...: the live ledger is HOST PATH" counts too).
# Then read() fetches that file through winssh (one shared ssh connection, no
# retries, a 20 s cap) and returns its text. Only the head is searched, so a
# quoted reply row deeper in the file cannot redirect it, and the live ledger's
# own pointer is not followed (one hop). Anything that fails -- no winssh, a
# host that is down, a missing file, empty output -- returns no text: the
# callers then allow nothing / block nothing (fail closed).
#
# A fetched copy is cached under ~/.cache/fanout-ledger/ so the Stop hook,
# which runs on every turn of every session, can take one up to max_age
# seconds old; allow-pr.py always fetches fresh (max_age 0).
#
# FANOUT_WINSSH names the winssh to run (the tests use a fake); default
# winssh on PATH (rig's, rig/src/winssh.c). Tests: test_fanout_ledger.py.

import hashlib
import os
import re
import shutil
import subprocess
import time

HEAD_LINES = 20
POINTER = (
    re.compile(r'^Live ledger:\s*([A-Za-z0-9._-]+)\s+(\S.*?)\s*$'),
    re.compile(r'live ledger is\s+`?([A-Za-z0-9._-]+)`?\s+`?([A-Za-z]:\\[^\s`]*FANOUT\.md)'),
)
SAFE_PATH = re.compile(r'^[A-Za-z]:\\[^"\'`$;|&<>\r\n]*FANOUT\.md$')


def conf(key):
    """A setting as rig and workhub read it: the environment, else the last KEY=VALUE of
    rig.conf (RIG_CONF, default ~/.config/rig/rig.conf). '' when there is none."""
    v = os.environ.get(key)
    if not v:
        text = read_text(os.environ.get('RIG_CONF') or os.path.expanduser(os.path.join('~', '.config', 'rig', 'rig.conf'))) or ''
        found = re.findall(r'^[ \t]*%s[ \t]*=[ \t]*(\S.*?)[ \t]*$' % re.escape(key), text, re.M)
        v = found[-1] if found else ''
    return os.path.expanduser(v)


def home_dir():
    """The directory of the machine's one ledger, its archive and prompt files."""
    return conf('FANOUT_HOME') or os.path.join(conf('WORKHUB_DIR') or os.path.join(os.path.expanduser('~'), 'work'), '.fanout')


def is_home(local):
    a = os.path.normcase(os.path.abspath(os.path.dirname(local)))
    return a == os.path.normcase(os.path.abspath(home_dir()))


def find_local(cwd):
    home = os.path.join(home_dir(), 'FANOUT.md')
    if os.path.isfile(home):
        return home
    d = os.path.abspath(cwd or '.')
    while True:
        for p in (os.path.join(d, '.worktree', 'FANOUT.md'), os.path.join(d, 'FANOUT.md')):
            if os.path.isfile(p):
                return p
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


def worktree_dir(clone, key):
    """Where `fanout worktree` puts KEY's worktree of a clone:
    <ledger dir>/<clone's folder name>/KEY (fanout SKILL.md step 2)."""
    return os.path.join(home_dir(), os.path.basename(os.path.normpath(clone)), key)


def clone_of(cwd):
    """The main clone a directory is in: for a worktree, the clone its .git file
    names (gitdir: <clone>/.git/worktrees/KEY); for an old one, the part before a
    .worktree component; else the nearest directory at or above it with a .git
    entry, else cwd."""
    d = os.path.abspath(cwd or '.')
    parts = d.split(os.sep)
    if '.worktree' in parts[1:]:
        return os.sep.join(parts[:parts.index('.worktree', 1)]) or os.sep
    up = d
    while True:
        g = os.path.join(up, '.git')
        if os.path.isfile(g):
            try:
                with open(g, encoding='utf-8') as f:
                    m = re.match(r'gitdir:\s*(.+?)[\\/]\.git[\\/]worktrees[\\/]', f.read())
                if m:
                    return os.path.normpath(m.group(1))
            except OSError:
                pass
        if os.path.exists(g):
            return up
        nxt = os.path.dirname(up)
        if nxt == up:
            return d
        up = nxt


def main_clone(local, cwd=None):
    """The main clone a ledger belongs to (.spec/, .worktree/ live there). An
    old ledger names it by its own place; the home ledger serves all repos, so
    the session's cwd names it."""
    d = os.path.dirname(local)
    if os.path.basename(d) == '.worktree':
        return os.path.dirname(d)
    if is_home(local):
        return clone_of(cwd)
    return d


def clones(local, cwd=None):
    """Main clones to look in for a clone's files (.spec/...), first the one
    main_clone() names; with the home ledger, then every clone beside its
    directory (~/work/*), since the coordinator's cwd can be any repo."""
    first = main_clone(local, cwd)
    out = [first]
    if is_home(local):
        base = os.path.dirname(os.path.abspath(home_dir()))
        try:
            names = sorted(os.listdir(base))
        except OSError:
            names = []
        for n in names:
            c = os.path.join(base, n)
            if c != first and os.path.exists(os.path.join(c, '.git')):
                out.append(c)
    return out


def read_text(p):
    try:
        with open(p, encoding='utf-8', errors='ignore') as f:
            return f.read()
    except OSError:
        return None


def pointer(text):
    """(host, path) of the live ledger a frozen copy names, else None."""
    for line in text.splitlines()[:HEAD_LINES]:
        for pat in POINTER:
            m = pat.search(line)
            if m and SAFE_PATH.match(m.group(2)):
                return m.group(1), m.group(2)
    return None


def winssh():
    exe = os.environ.get('FANOUT_WINSSH')
    if exe:
        return exe
    return shutil.which('winssh')


def cache_path(host, path):
    base = os.environ.get('XDG_CACHE_HOME') or os.path.expanduser(os.path.join('~', '.cache'))
    h = hashlib.sha1(('%s\n%s' % (host, path)).encode('utf-8')).hexdigest()[:16]
    return os.path.join(base, 'fanout-ledger', '%s-%s.md' % (host, h))


def fetch(host, path, max_age):
    """The remote ledger's text, or None. A cached copy younger than max_age
    seconds is used instead of a fetch."""
    cache = cache_path(host, path)
    if max_age > 0:
        try:
            if time.time() - os.path.getmtime(cache) <= max_age:
                text = read_text(cache)
                if text:
                    return text
        except OSError:
            pass
    exe = winssh()
    if os.name == 'nt' or not exe:
        return None
    env = dict(os.environ, WINSSH_RETRY_DELAYS='')
    try:
        r = subprocess.run([exe, host, 'Get-Content', '-Raw', '-Encoding', 'utf8', path],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=20, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    text = r.stdout.decode('utf-8', errors='ignore')
    if r.returncode != 0 or not text.strip():
        return None
    try:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        tmp = '%s.%d' % (cache, os.getpid())
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(text)
        os.replace(tmp, cache)
    except OSError:
        pass
    return text


def read(cwd, max_age=0):
    """{'local': the local ledger path, 'source': what was read ('HOST PATH'
    for a live remote one), 'remote': bool, 'text': its text or None}; None
    without a local ledger. text is None when the live ledger could not be read."""
    local = find_local(cwd)
    if not local:
        return None
    text = read_text(local)
    led = {'local': local, 'source': local, 'remote': False, 'text': text}
    p = pointer(text) if text else None
    if p:
        led.update(source='%s %s' % p, remote=True, text=fetch(p[0], p[1], max_age))
    return led
