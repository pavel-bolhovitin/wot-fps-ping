# -*- coding: utf-8 -*-
import unittest

from tests import support  # noqa: F401
from gui.mods.sagtary_fps_ping.core.features.fps.frame_counter import FrameCounter
from gui.mods.sagtary_fps_ping.core.features.fps.low_fps import LowFPS
from tests.support.testcase import CoreTestCase


class TestLowFPS(CoreTestCase):

    def feed(self, low, frameTimes, now=0.0):
        for frameTime in frameTimes:
            now += frameTime
            low.add(now, frameTime)
        return now

    def test_no_frames(self):
        self.assertIsNone(LowFPS().fps())

    def test_steady_frames(self):
        low = LowFPS()
        self.feed(low, [0.01] * 500)
        self.assertAlmostEqual(100.0, low.fps(), delta=1.0)

    def test_slow_frames_set_the_low(self):
        # 1% of 10.15 s is 0.1015 s: three 50 ms frames make it.
        low = LowFPS()
        self.feed(low, [0.01] * 500 + [0.05] * 3 + [0.01] * 500)
        self.assertAlmostEqual(20.0, low.fps(), delta=0.5)

    def test_window_slides(self):
        low = LowFPS()
        now = self.feed(low, [0.05, 0.05] + [0.01] * 100)
        self.feed(low, [0.01] * 4000, now)
        self.assertAlmostEqual(100.0, low.fps(), delta=1.0)

    def test_gap_starts_again(self):
        low = LowFPS()
        now = self.feed(low, [0.01] * 100)
        self.feed(low, [0.02] * 100, now + 60.0)
        self.assertAlmostEqual(50.0, low.fps(), delta=1.0)
        self.assertEqual(1, len([r for r in self.traceRecords() if r.name == 'low.gap']))


class TestFrameCounter(CoreTestCase):

    def frames(self, counter, count, frameTime):
        for _ in range(count):
            self.sim.frame(frameTime)
            counter.frame()

    def test_fps(self):
        counter = FrameCounter(self.game)
        counter.reset()
        self.assertIsNone(counter.fps())
        self.frames(counter, 200, 1.0 / 144)
        self.assertAlmostEqual(144.0, counter.fps(), delta=0.5)
        self.assertAlmostEqual(144.0, counter.low.fps(), delta=0.5)
        self.assertEqual(200, counter.takeCount())
        self.assertEqual(0, counter.takeCount())

    def test_only_last_second(self):
        counter = FrameCounter(self.game)
        counter.reset()
        self.frames(counter, 100, 0.005)
        self.frames(counter, 100, 0.02)
        self.assertAlmostEqual(50.0, counter.fps(), delta=0.5)

    def test_slow_clock_switches_to_exact(self):
        # A CPU time clock at 30% of the wall clock: after the check the exact clock (1 ms steps) is used.
        self.expectMessages()
        self.sim.frameClockRate = 0.3
        counter = FrameCounter(self.game)
        counter.reset()
        self.frames(counter, 200, 0.01)
        self.assertAlmostEqual(100.0, counter.fps(), delta=2.0)
        self.assertEqual(['frame clock runs at 0.300 of the wall clock, using the exact clock'], self.messages())
        checks = [r for r in self.traceRecords() if r.name == 'frames.clockCheck']
        self.assertEqual(1, len(checks))

    def test_good_clock_stays(self):
        counter = FrameCounter(self.game)
        counter.reset()
        self.frames(counter, 200, 0.01)
        self.assertEqual('frame', counter._clockName)

    def test_clock_going_back_is_not_a_frame(self):
        counter = FrameCounter(self.game)
        counter.reset()
        self.frames(counter, 50, 0.01)
        self.sim.frameClock -= 0.5
        self.frames(counter, 50, 0.01)
        self.assertAlmostEqual(100.0, counter.fps(), delta=1.0)


if __name__ == '__main__':
    unittest.main()
