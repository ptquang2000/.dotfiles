#!/usr/bin/env python3
"""claude-usage: what the sessions of this machine spent, and the limit reading.

  usage.py sum SINCE UNTIL [--by model|kind|session|day|tool]
      Token sums from ~/.claude/projects transcripts. SINCE and UNTIL are ISO times
      in UTC (UNTIL is exclusive). Each API response counts one time. --by tool puts
      each call under the tools it called (main or sub thread, Bash by its first
      word, read-only commands as 'read'); a call with two tools counts half in each.
  usage.py now
      The limit reading of the status line (~/.claude/state/rate-limits.log): the
      5-hour and 7-day used %, the reset, and a projection to the reset at the
      rate since the window start. USAGE_RESETS (rig.conf) adds the plan's extra
      resets: it plans to the next one and counts from the last one that passed.

The '$' figures are API list prices. They weight the token classes the way the bill
does, not the way the plan limit does: see USAGE.md § What one limit is.
"""
import collections, datetime as dt, glob, json, os, sys

# $ per MTok: input, output, cache read. A cache write is 1.25x input (5m) or 2x (1h).
PRICE = {
    'claude-fable-5-2': (8, 40, 0.20), 'claude-fable-5-1': (10, 50, 1.0),
    'claude-opus-5-5': (4, 20, 0.20), 'claude-opus-5': (5, 25, 0.50),
    'claude-sonnet-5-5': (2, 10, 0.10), 'claude-sonnet-5': (2, 10, 0.20),
    'claude-haiku-5-5': (0.10, 0.50, 0.01), 'claude-haiku-4-5-20251001': (1, 5, 0.10),
}
HOME = os.path.expanduser('~/.claude')


def cost(model, u):
    p = PRICE.get(model)
    if not p:
        return 0.0
    cc = u.get('cache_creation') or {}
    w1h = cc.get('ephemeral_1h_input_tokens') or 0
    w5m = cc.get('ephemeral_5m_input_tokens') or 0
    if not cc:
        w5m = u.get('cache_creation_input_tokens') or 0
    return ((u.get('input_tokens') or 0) * p[0] + (u.get('output_tokens') or 0) * p[1]
            + (u.get('cache_read_input_tokens') or 0) * p[2]
            + w5m * p[0] * 1.25 + w1h * p[0] * 2) / 1e6


def kind(proj, title):
    t, p = (title or '').lower(), proj.lower()
    if t.startswith('fanout-') or p.endswith('-work--fanout'):
        return 'coordinator'
    if 'review' in t or '-review' in p:
        return 'review'
    if '-fanout-' in p or '-worktree-' in p:
        return 'ticket'
    return 'other'


READ_CMDS = {'cat', 'sed', 'grep', 'rg', 'head', 'tail', 'ls', 'wc', 'awk', 'find', 'for'}


def tool_key(b):
    """A tool_use block as a short key: Bash by its first word, reads as 'read'."""
    name, inp = b.get('name') or '?', b.get('input') or {}
    if name != 'Bash':
        return name.split('__')[-1] if name.startswith('mcp__') else name
    words = [w for w in (inp.get('command') or '').replace(';', ' ').split()
             if '=' not in w.split('/')[0]]
    while words[:1] == ['cd'] or words[:1] == ['&&']:
        words = words[2:] if words[:1] == ['cd'] else words[1:]
    w = os.path.basename(words[0]) if words else ''
    return 'Bash read' if w in READ_CMDS else 'Bash ' + w


def calls(since, until):
    """Yield one dict per API response in [since, until)."""
    root = os.path.join(HOME, 'projects')
    oldest = dt.datetime.fromisoformat(since).replace(tzinfo=dt.timezone.utc).timestamp() - 86400
    seen = set()
    for f in glob.glob(root + '/**/*.jsonl', recursive=True):
        if os.path.getmtime(f) < oldest:
            continue
        rel = os.path.relpath(f, root)
        proj = rel.split(os.sep)[0]
        sid = rel.split(os.sep)[1] if '/subagents/' in rel else os.path.basename(f)[:-6]
        title = None
        tools = {}  # message id -> tool keys; one response is split over lines
        out = []
        for line in open(f, errors='replace'):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            ty = d.get('type')
            if ty in ('custom-title', 'agent-name') and not title:
                title = d.get('customTitle') or d.get('agentName')
            if ty != 'assistant':
                continue
            m = d.get('message') or {}
            tools.setdefault(m.get('id'), []).extend(
                tool_key(b) for b in m.get('content') or []
                if isinstance(b, dict) and b.get('type') == 'tool_use')
            u, ts = m.get('usage'), d.get('timestamp', '')
            key = (m.get('id'), d.get('requestId'))
            if not u or m.get('model') == '<synthetic>' or not (since <= ts < until) or key in seen:
                continue
            seen.add(key)
            out.append(dict(ts=ts, model=m.get('model'), u=u, proj=proj, sid=sid, title=title,
                            kind=kind(proj, title), usd=cost(m.get('model'), u),
                            tools=tools[m.get('id')], sub='/subagents/' in rel))
        for c in out:
            c['title'] = c['title'] or title
            c['kind'] = kind(proj, c['title'])
            yield c


def cmd_sum(since, until, by='model'):
    tot = collections.defaultdict(collections.Counter)
    names = {}
    for c in calls(since, until):
        u = c['u']
        thread = 'sub ' if c['sub'] else 'main '
        keys = ([thread + t for t in sorted(set(c['tools'])) or ['(text)']] if by == 'tool' else
                [{'model': c['model'], 'kind': c['kind'], 'day': c['ts'][:10],
                  'session': (c['proj'], c['sid'])}[by]])
        for k in keys:
            names[k] = c['title'] or c['proj'][-40:] if by == 'session' else k
            t, w = tot[k], 1 / len(keys)
            t['calls'] += 1
            t['out'] += w * (u.get('output_tokens') or 0)
            t['read'] += w * (u.get('cache_read_input_tokens') or 0)
            t['write'] += w * ((u.get('cache_creation_input_tokens') or 0) + (u.get('input_tokens') or 0))
            t['usd'] += w * c['usd']
    all_usd = sum(t['usd'] for t in tot.values()) or 1
    print(f"{'':34} {'calls':>6} {'read M':>8} {'write M':>8} {'out M':>7} {'$':>8}   %")
    for k, t in sorted(tot.items(), key=lambda x: -x[1]['usd'])[:30]:
        print(f"{str(names[k])[:34]:34} {t['calls']:6} {t['read']/1e6:8.1f} {t['write']/1e6:8.2f} "
              f"{t['out']/1e6:7.2f} {t['usd']:8.2f} {100*t['usd']/all_usd:5.1f}")
    print(f"{'total':34} {sum(t['calls'] for t in tot.values()):6} {'':26} {all_usd:8.2f}")


def readings():
    """The status line's readings, oldest first. Each session writes its own last
    response's figures, so a stale one can follow a newer one."""
    path = os.path.join(HOME, 'state', 'rate-limits.log')
    out = []
    for line in open(path):
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def conf(key):
    """A rig setting: KEY from the environment, else the last KEY=VALUE line of
    rig.conf (RIG_CONF, default ~/.config/rig/rig.conf), as rig reads it."""
    if os.environ.get(key):
        return os.environ[key]
    val = None
    try:
        for line in open(os.environ.get('RIG_CONF') or os.path.expanduser('~/.config/rig/rig.conf')):
            k, _, v = line.partition('=')
            if k.strip() == key and v.strip():
                val = v.strip()
    except OSError:
        pass
    return val


def extra_resets():
    """USAGE_RESETS (rig.conf): the plan's extra resets of the limits, local
    times, as epoch seconds."""
    out = []
    for t in (conf('USAGE_RESETS') or '').split(','):
        if t.strip():
            out.append(dt.datetime.fromisoformat(t.strip()).timestamp())
    return sorted(out)


def when(t):
    return dt.datetime.fromtimestamp(t).strftime('%a %m-%d %H:%M')


def cmd_now():
    r = readings()
    if not r:
        sys.exit('no reading yet: the status line writes ~/.claude/state/rate-limits.log')
    now = dt.datetime.now(dt.timezone.utc).timestamp()
    extra = extra_resets()
    for win, hours in (('five_hour', 5), ('seven_day', 168)):
        reset = max(x[win]['resets_at'] for x in r if win in x)
        start = reset - hours * 3600
        # An extra reset that passed sets the used % to 0: count from it.
        start = max([start] + [e for e in extra if start < e <= now])
        # The used % only rises inside a window, so the highest reading of this
        # window is the freshest one.
        cur = [x for x in r if win in x and x[win]['resets_at'] == reset and x['at'] >= start]
        used = max([x[win]['used_percentage'] for x in cur] or [0])
        at = max([x['at'] for x in cur if x[win]['used_percentage'] == used] or [now])
        # Plan to the next reset: an extra one before Claude Code's, else that one.
        nxt = min([e for e in extra if now < e < reset] or [reset])
        el = max(at - start, 1)
        proj = used * (nxt - start) / el
        tag = '' if nxt == reset else ' (USAGE_RESETS)'
        print(f"{win:10} used {used:3}% at {dt.datetime.fromtimestamp(at):%m-%d %H:%M}, "
              f"window {100*el/(nxt-start):4.0f}% gone, resets {when(nxt)}{tag}; "
              f"at this rate {proj:5.0f}% at the reset"
              + ('' if proj < 100 else f", 100% at {when(start + el*100/max(used,1))}")
              + ('' if cur else '; no reading since the last reset'))
        if win == 'seven_day':
            since = dt.datetime.fromtimestamp(start, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
            usd = sum(c['usd'] for c in calls(since, '9999'))
            print(f"{'':10} this machine since the window start: ${usd:.0f} at API prices; "
                  f"left per day to the reset: {(100-used)/max((nxt-now)/86400, 0.01):.0f}%")
            if nxt != reset:
                print(f"{'':10} after it: 100% from {when(nxt)} to {when(reset)}: "
                      f"{100/max((reset-nxt)/86400, 0.01):.0f}% a day")


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['sum'] and len(a) >= 3:
        cmd_sum(a[1], a[2], a[a.index('--by') + 1] if '--by' in a else 'model')
    elif a[:1] == ['now']:
        cmd_now()
    else:
        print(__doc__)
