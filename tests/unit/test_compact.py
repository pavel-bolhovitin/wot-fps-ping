# -*- coding: utf-8 -*-
"""Compacting a trace (tests/support/compact.py): the long steady parts go, what the play back needs stays."""
import shutil
import unittest

from tests.support import compact
from tests.support import trace as tracing
from tests.support.fake_wot import FakeWot
from tests.support.scenario import Player, Scenario, fromTrace, steps


def traceOf(scenario, traceLevel=3):
    # The trace lines of a scenario played.
    wot = FakeWot(scenario.fps)
    wot.install()
    try:
        wot.loadMod(traceLevel=traceLevel)
        problems = Player(wot, scenario).play()
        assert not problems, problems
        return wot.traceLines()
    finally:
        wot.unloadMod()
        wot.uninstall()
        shutil.rmtree(wot.traceDir, ignore_errors=True)


def longBattle():
    # A battle of 80 s in which little happens, then 40 s in the hangar.
    return Scenario('long', steps(
        (0.0, 'init'),
        (1.0, 'open', 'p1'),
        (1.5, 'ready'),
        (3.0, 'key', True),
        (4.0, 'key', False),
        (40.0, 'set', {'lag': True}),
        (40.4, 'set', {'lag': False}),
        (60.0, 'set', {'ping': 999.0}),
        (60.4, 'set', {'ping': 45.0}),
        (80.0, 'leave'),
        (80.1, 'close', 'p1'),
        (81.0, 'event', 'onAccountShowGUI'),
        (120.0, 'event', 'onArenaCreated'),
        (121.0, 'fini'),
    ), fps=60.0)


class TestCompact(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.lines = traceOf(longBattle())
        cls.short = compact.compact(cls.lines, 'long.log')
        cls.records = tracing.parse(cls.lines)
        cls.shortRecords = tracing.parse(cls.short)

    def test_header(self):
        self.assertIn(' level=2 ', self.short[0])
        self.assertTrue(self.short[1].startswith('# compacted from long.log: '))

    def test_no_frames(self):
        self.assertEqual([], tracing.select(self.shortRecords, 'in', 'BigWorld.callback', name='frame'))
        self.assertEqual([], tracing.select(self.shortRecords, 'out', 'BigWorld.callback', name='frame'))

    def test_shorter(self):
        seconds = self.shortRecords[-1].time - self.shortRecords[0].time
        self.assertGreater(self.records[-1].time - self.records[0].time, 120.0)
        self.assertLess(seconds, 30.0)
        self.assertLess(len(self.shortRecords), len(self.records) / 10)

    def test_every_event_kept(self):
        def events(records):
            return [(record.kind, record.name, record.fields, record.text) for record in records
                    if (record.kind, record.name) not in compact.LOOP]
        self.assertEqual(events(self.records), events(self.shortRecords))

    def test_odd_ping_and_lag_kept(self):
        updates = tracing.select(self.shortRecords, 'mod', 'update')
        # The mod's update: None for statPing's 999.
        self.assertIn(None, [update.fields['ping'] for update in updates])
        self.assertIn(True, [update.fields['lag'] for update in updates])

    def test_updates_keep_their_interval(self):
        updates = tracing.select(self.shortRecords, 'mod', 'update')
        numbers = [update.fields['n'] for update in updates]
        self.assertNotEqual(range(numbers[0], numbers[0] + len(numbers)), numbers)
        gaps = [second.time - first.time for first, second in zip(updates, updates[1:])]
        self.assertLess(max(gaps), 0.25)
        self.assertGreater(min(gaps), 0.15)

    def test_callback_chain(self):
        asked = set()
        for record in self.shortRecords:
            if record.name != 'BigWorld.callback' or record.fields.get('name') != 'update':
                continue
            if record.kind == 'out':
                asked.add(record.fields['id'])
            elif asked:
                self.assertIn(record.fields['id'], asked)

    def test_silence_shortened(self):
        times = [record.time for record in self.shortRecords]
        self.assertLessEqual(max(second - first for first, second in zip(times, times[1:])), compact.SILENCE + 1e-3)

    def test_plays_back_the_same(self):
        again = traceOf(fromTrace(self.shortRecords, 'long/short'))
        self.assertEqual(tracing.stateEvents(self.records), tracing.stateEvents(tracing.parse(again)))

    def test_traceback_kept(self):
        lines = ['# header level=3 file=start', '0.0000 0.0000 in init version=1',
                 '0.1000 0.1000 log error it failed', '  | Traceback (most recent call last):', '  | Error: x']
        self.assertEqual(lines[1:], compact.compact(lines)[2:])


if __name__ == '__main__':
    unittest.main()
