# -*- coding: utf-8 -*-
import time
import unittest

from tests import support  # noqa: F401
from gui.mods.sagtary_fps_ping.core.features.clock import SecondTicker, TimeFormat, readTimeFormats
from tests.support.testcase import CoreTestCase

# 21:05:07 and 09:05:07.
EVENING = time.struct_time((2026, 1, 1, 21, 5, 7, 3, 1, 0))
MORNING = time.struct_time((2026, 1, 1, 9, 5, 7, 3, 1, 0))
MARKERS = (u'AM', u'PM')


def text(timeFormat, localTime):
    return u''.join(piece for piece, _ in timeFormat.format(localTime))


class TestTimeFormat(unittest.TestCase):

    def test_24_hour(self):
        self.assertEqual(u'21:05', text(TimeFormat(u'HH:mm', MARKERS), EVENING))
        self.assertEqual(u'09:05:07', text(TimeFormat(u'HH:mm:ss', MARKERS, True), MORNING))
        self.assertEqual(u'9:05', text(TimeFormat(u'H:mm', MARKERS), MORNING))

    def test_12_hour_with_marker(self):
        timeFormat = TimeFormat(u'h:mm tt', MARKERS)
        self.assertEqual([(u'9:05 ', False), (u'PM', True)], timeFormat.format(EVENING))
        self.assertEqual(u'9:05 A', text(TimeFormat(u'h:mm t', MARKERS), MORNING))

    def test_quoted_text(self):
        self.assertEqual(u'21 h 05', text(TimeFormat(u"HH' h 'mm", MARKERS), EVENING))

    def test_valid(self):
        self.assertTrue(TimeFormat(u'HH:mm', MARKERS).valid)
        self.assertFalse(TimeFormat(u'HH:mm', MARKERS, True).valid)
        self.assertFalse(TimeFormat(u'mm:ss', MARKERS).valid)
        self.assertFalse(TimeFormat(None, MARKERS).valid)


class TestReadTimeFormats(CoreTestCase):

    def test_user_formats(self):
        normal, extended = readTimeFormats({'sShortTime': u'h:mm tt', 'sTimeFormat': u'h:mm:ss tt',
                                            's1159': u'am', 's2359': u'pm'})
        self.assertEqual(u'9:05 pm', text(normal, EVENING))
        self.assertEqual(u'9:05:07 pm', text(extended, EVENING))

    def test_nothing_read_is_24_hour(self):
        normal, extended = readTimeFormats({})
        self.assertEqual(u'21:05', text(normal, EVENING))
        self.assertEqual(u'21:05:07', text(extended, EVENING))

    def test_not_understood_is_24_hour(self):
        self.expectMessages()
        normal, extended = readTimeFormats({'sShortTime': u'mm', 'sTimeFormat': u'HH:mm'})
        self.assertEqual(u'21:05:07', text(extended, EVENING))
        self.assertEqual(1, len(self.messages()))

    def test_marker_not_ascii_is_default(self):
        normal, _ = readTimeFormats({'sShortTime': u'tt h:mm', 'sTimeFormat': u'tt h:mm:ss', 's1159': u'오전',
                                     's2359': u'오후'})
        self.assertEqual(u'PM 9:05', text(normal, EVENING))


class TestSecondTicker(CoreTestCase):

    def test_once_a_second(self):
        ticker = SecondTicker(self.game)
        times = []
        for _ in range(250):
            self.sim.frame(0.01)
            localTime = ticker.check()
            if localTime is not None:
                times.append(localTime.tm_sec)
        self.assertEqual([0, 1, 2], times)

    def test_wall_clock_at_any_replay_speed(self):
        self.sim.speed = 8.0
        ticker = SecondTicker(self.game)
        count = 0
        for _ in range(300):
            self.sim.frame(0.01)
            count += ticker.check() is not None
        self.assertEqual(3, count)

    def test_reset_gives_the_time_again(self):
        ticker = SecondTicker(self.game)
        self.assertIsNotNone(ticker.check())
        self.assertIsNone(ticker.check())
        ticker.reset()
        self.assertIsNotNone(ticker.check())


if __name__ == '__main__':
    unittest.main()
