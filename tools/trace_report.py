# -*- coding: utf-8 -*-
"""A report of a trace file of the mod: what the game called, in what order and how often.

Run with Python 2.7 from the repository folder:
    C:\\Python27\\python.exe tools\\trace_report.py <trace file>... [--all]
Several files of one game session are read one after another (their time goes on from file to file).

- Timeline: the game's events and the mod's state changes, in order (--all: also the callbacks and the values read).
- Counts: each kind and name, in all and per battle (from one onAvatarReady to the next onAvatarBecomeNonPlayer).
- Timing: the time between updates (asked every 0.2 s of game time), frames per update, the game speed (replays).
"""
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.support import trace as tracing  # noqa: E402

_CALLS = ('BigWorld.callback', 'BigWorld.cancelCallback', 'BigWorld.statPing', 'BigWorld.statLagDetected',
          'BattleReplay.g_replayCtrl.isPlaying', 'BattleReplay.g_replayCtrl')
_NOISE = ('update', 'graphs', 'lamp', 'view.extended', 'view.clear', 'frames.reset', 'slot.widen')


def _fields(record):
    return ' '.join('%s=%s' % (key, record.fields[key]) for key in sorted(record.fields))


def timeline(records, everything):
    print('== Timeline (time, game time)')
    for record in records:
        if record.kind == 'log':
            print('%9.3f %9.3f  LOG %s %s' % (record.time, record.gameTime, record.name, record.text))
            continue
        if not everything and (record.name in _CALLS or record.name in _NOISE):
            continue
        print('%9.3f %9.3f  %-3s %s %s' % (record.time, record.gameTime, record.kind, record.name, _fields(record)))


def counts(records):
    print('\n== Counts')
    total = Counter((record.kind, record.name) for record in records)
    for (kind, name), number in sorted(total.items()):
        print('%8d  %-3s %s' % (number, kind, name))
    battles = []
    current = None
    for record in records:
        if record.kind == 'in' and record.name == 'g_playerEvents.onAvatarReady':
            current = {'start': record.time, 'counts': Counter()}
            battles.append(current)
        if current is not None:
            current['counts'][(record.kind, record.name)] += 1
            current['end'] = record.time
        if record.kind == 'in' and record.name == 'g_playerEvents.onAvatarBecomeNonPlayer':
            current = None
    for number, battle in enumerate(battles, 1):
        seconds = max(battle['end'] - battle['start'], 1e-9)
        print('\n-- Battle %d: %.1f s from %.3f' % (number, seconds, battle['start']))
        for (kind, name), count in sorted(battle['counts'].items()):
            print('%8d  %7.2f/s  %-3s %s' % (count, count / seconds, kind, name))


def timing(records):
    updates = [record for record in records if record.kind == 'mod' and record.name == 'update']
    if len(updates) < 2:
        return
    print('\n== Updates: %d' % len(updates))
    gaps, frames, speeds = defaultdict(int), defaultdict(int), defaultdict(int)
    for previous, record in zip(updates, updates[1:]):
        if record.fields.get('n') != previous.fields.get('n', -2) + 1:
            continue
        wall = record.time - previous.time
        gaps[round(wall, 2)] += 1
        frames[record.fields.get('frames')] += 1
        if wall > 0:
            speeds[round((record.gameTime - previous.gameTime) / wall, 1)] += 1
    for title, table in (('seconds between updates', gaps), ('frames per update', frames),
                         ('game speed', speeds)):
        print('-- %s: count' % title)
        for key in sorted(table, key=lambda value: (value is None, value)):
            print('%10s: %d' % (key, table[key]))


def main():
    arguments = [argument for argument in sys.argv[1:] if not argument.startswith('--')]
    if not arguments:
        sys.exit(__doc__)
    lines = []
    for path in sorted(arguments):
        with open(path) as f:
            lines.extend(f.read().splitlines())
    print('\n'.join(line for line in lines if line.startswith('#')))
    records = tracing.parse(lines)
    timeline(records, '--all' in sys.argv)
    counts(records)
    timing(records)


if __name__ == '__main__':
    main()
