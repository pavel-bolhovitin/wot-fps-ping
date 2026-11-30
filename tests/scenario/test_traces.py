# -*- coding: utf-8 -*-
"""Traces played back: what the game did in a trace, done again against the mod in a FakeWot.

- Round trip: a scenario played, its trace read back into a scenario, played again: the mod changes state the same
  way. This checks that a trace holds all a play back needs.
- Real traces: every tests/traces/*.log (traces of the game, copied from logs/sagtary.fps_ping/ in the game folder)
  played back: the invariants hold, the mod logs no error, and it changes state as it did in the game; then every
  mutation of it (calls doubled, dropped, swapped) keeps the invariants.
"""
import glob
import os
import shutil
import unittest

from tests import support
from tests.support import library
from tests.support import trace as tracing
from tests.support.fake_wot import FakeWot
from tests.support.scenario import Player, allMutations, fromTrace

TRACES_DIR = os.path.join(support.ROOT, 'tests', 'traces')
MUTATION_FPS = 30.0


def play(scenario, traceLevel=3, newest=False):
    # (problems, records of the play back's trace; newest: of its newest file only).
    wot = FakeWot(scenario.fps)
    wot.install()
    try:
        wot.loadMod(traceLevel=traceLevel)
        problems = Player(wot, scenario).play()
        return problems, tracing.parse(wot.traceLines(newest))
    finally:
        wot.unloadMod()
        wot.uninstall()
        shutil.rmtree(wot.traceDir, ignore_errors=True)


class TestRoundTrip(unittest.TestCase):

    def check(self, scenario, traceLevel):
        problems, records = play(scenario, traceLevel)
        self.assertEqual([], problems)
        again = fromTrace(records, scenario.name + '/again')
        problemsAgain, recordsAgain = play(again, traceLevel)
        self.assertEqual([], problemsAgain)
        self.assertEqual(tracing.stateEvents(records), tracing.stateEvents(recordsAgain))
        self.assertEqual([], tracing.errors(recordsAgain))
        return again

    def test_library_at_calls_level(self):
        for scenario in library.all():
            self.check(scenario, 2)

    def test_library_at_frames_level(self):
        for scenario in library.all():
            self.check(scenario, 3)

    def test_values_come_back(self):
        again = self.check(library.replay(), 2)
        values = {}
        for step in again.steps:
            if step.action == 'set':
                values.update(step.args[0])
        # The last read was in the battle: the replay still played.
        self.assertEqual(True, values['replay'])
        self.assertEqual(72.0, values['replayPing'])
        self.assertEqual(60.0, again.fps)
        speeds = [step.args[0]['speed'] for step in again.steps if step.action == 'set' and 'speed' in step.args[0]]
        self.assertLess(min(speeds), 0.3)
        self.assertGreater(max(speeds), 15.0)
        # The seek after the rewind: one frame of 1.5 s.
        self.assertEqual([1.5], [round(step.args[0], 1) for step in again.steps if step.action == 'freeze'])


class TestRealTraces(unittest.TestCase):

    def traces(self):
        return sorted(glob.glob(os.path.join(TRACES_DIR, '*.log')))

    def test_play_back(self):
        failed = []
        for path in self.traces():
            records = tracing.read(path)
            scenario = fromTrace(records, os.path.basename(path))
            # A battle's file is played back with what comes before it: compare the battle's own file.
            battle = any(record.name == 'state' for record in records[:3])
            problems, played = play(scenario, newest=battle)
            if problems:
                failed.append('%s: %s' % (scenario.name, problems[0]))
            elif tracing.errors(played) and not tracing.errors(records):
                failed.append('%s: logged %s' % (scenario.name, tracing.errors(played)[0].text))
            elif tracing.stateEvents(played) != tracing.stateEvents(records):
                failed.append('%s: the mod changed state otherwise than in the game' % scenario.name)
        self.assertEqual([], failed)

    def test_mutations(self):
        # At most MUTATION_FPS: the order of the game's calls matters here, not the frame rate.
        failed = []
        for path in self.traces():
            scenario = fromTrace(tracing.read(path), os.path.basename(path), maxFps=MUTATION_FPS)
            for mutation in allMutations(scenario):
                problems, _ = play(mutation, traceLevel=1)
                if problems:
                    failed.append('%s: %s' % (mutation.name, problems[0]))
        self.assertEqual([], failed)


if __name__ == '__main__':
    unittest.main()
