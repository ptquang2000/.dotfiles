#!/usr/bin/env python3
# stops.py -- where did Claude sessions on this machine stop and wait for you?
#
#   python3 ~/.claude/stops.py [days]        (default 14; macOS / Linux / Windows)
#
# Reads the session transcripts under ~/.claude/projects and attention.log, and
# lists the three ways a session stops before it's done:
#   1. auto mode denied an action (classifier reason + the action),
#   2. a turn ended on a question and you answered it,
#   3. a permission prompt waited for you (older attention.log entries; the
#      hook that wrote them is gone, so nothing new lands there).
# Every line is something to allow, reword in a skill, or accept as a real stop.

import glob
import json
import os
import re
import sys
import time

CLAUDE = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude')
DAYS = float(sys.argv[1]) if len(sys.argv) > 1 else 14
CUT = time.time() - DAYS * 86400
DENIED = 'Permission for this action was denied'


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return ' '.join(b.get('text', '') for b in content if isinstance(b, dict))
    return ''


def short(s, n=150):
    return re.sub(r'\s+', ' ', s or '')[:n]


def scan(path):
    project = os.path.basename(os.path.dirname(path))
    uses, last, denials, questions = {}, None, [], []
    for line in open(path, errors='ignore'):
        try:
            m = json.loads(line)
        except ValueError:
            continue
        msg = m.get('message') or {}
        content = msg.get('content')
        if m.get('type') == 'user' and isinstance(content, str):
            if not content.startswith('<') and last and last.rstrip(' *_`').endswith('?'):
                questions.append((m.get('timestamp', '')[:16], project, short(last[-150:])))
            last = None
            continue
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get('type') == 'text' and m.get('type') == 'assistant' and b['text'].strip():
                last = b['text'].strip()
            elif b.get('type') == 'tool_use':
                uses[b['id']] = (b.get('name'), json.dumps(b.get('input')))
            elif b.get('type') == 'tool_result':
                t = text_of(b.get('content'))
                if t.startswith(DENIED):
                    r = re.search(r'Reason: \[([^\]]+)\]', t)
                    name, inp = uses.get(b.get('tool_use_id'), ('?', ''))
                    denials.append((m.get('timestamp', '')[:16], project, r.group(1) if r else '?', name, short(inp, 110)))
    return denials, questions


def main():
    denials, questions, n = [], [], 0
    for path in glob.glob(os.path.join(CLAUDE, 'projects', '*', '*.jsonl')):
        if os.path.getmtime(path) < CUT:
            continue
        n += 1
        d, q = scan(path)
        denials += d
        questions += q
    print(f'{n} sessions in the last {DAYS:g} days\n')
    print(f'Auto mode denials: {len(denials)}')
    for row in sorted(denials):
        print('  ', ' | '.join(row))
    print(f'\nTurns that ended on a question you answered: {len(questions)}')
    for row in sorted(questions):
        print('  ', ' | '.join(row))
    prompts = []
    try:
        for line in open(os.path.join(CLAUDE, 'attention.log')):
            e = json.loads(line)
            if time.mktime(time.strptime(e['ts'], '%Y-%m-%dT%H:%M:%S')) >= CUT:
                prompts.append(e)
    except (OSError, ValueError, KeyError):
        pass
    print(f'\nPermission prompts that waited for you: {len(prompts)}')
    for e in prompts:
        print('  ', e['ts'], '|', os.path.basename(e.get('cwd') or ''), '|', short(e.get('message')))


if __name__ == '__main__':
    main()
