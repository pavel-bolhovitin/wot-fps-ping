# -*- coding: utf-8 -*-
import unittest

from tests import support  # noqa: F401
from gui.mods.sagtary_fps_ping.core.timers import Timers
from tests.support.testcase import CoreTestCase


class TestTimers(CoreTestCase):

    def test_one_of_a_name(self):
        timers = Timers(self.game)
        fired = []
        timers.later('a', 0.0, lambda: fired.append(1))
        timers.later('a', 0.0, lambda: fired.append(2))
        self.assertEqual(['a'], timers.waiting())
        self.sim.frame(0.01)
        self.assertEqual([1], fired)
        self.assertEqual([], timers.waiting())

    def test_delay(self):
        timers = Timers(self.game)
        fired = []
        timers.later('u', 0.2, lambda: fired.append(self.sim.gameTime))
        self.sim.run(0.15, 100)
        self.assertEqual([], fired)
        self.sim.run(0.1, 100)
        self.assertEqual(1, len(fired))

    def test_zero_delay_is_next_frame(self):
        timers = Timers(self.game)
        fired = []

        def again():
            fired.append(self.sim.frameNo)
            timers.later('f', 0.0, again)
        timers.later('f', 0.0, again)
        self.sim.run(0.05, 100)
        self.assertEqual([1, 2, 3, 4, 5], fired)

    def test_cancel_all(self):
        timers = Timers(self.game)
        fired = []
        timers.later('a', 0.0, lambda: fired.append('a'))
        timers.later('b', 0.5, lambda: fired.append('b'))
        timers.cancelAll()
        self.sim.run(1.0, 100)
        self.assertEqual([], fired)
        self.assertEqual(0, self.sim.pending())

    def test_stale_callback_does_nothing(self):
        # The cancelling fails: the old callback still comes, while a newer one of its name waits.
        timers = Timers(self.game)
        fired = []
        self.sim.cancelIgnored = True
        timers.later('u', 0.1, lambda: fired.append('old'))
        timers.cancelAll()
        timers.later('u', 0.3, lambda: fired.append('new'))
        self.sim.run(1.0, 100)
        self.assertEqual(['new'], fired)
        self.assertEqual(1, len([r for r in self.traceRecords() if r.name == 'timer.stale']))


if __name__ == '__main__':
    unittest.main()
