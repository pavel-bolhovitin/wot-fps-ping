# -*- coding: utf-8 -*-
"""The error handler of the API layer. It imports no game module itself, so it is tested without the FakeWot."""
import unittest

from tests import support  # noqa: F401
from gui.mods.sagtary_fps_ping.wot_api.boundary import Boundary
from tests.support.testcase import CoreTestCase


def fail():
    raise ValueError('boom')


class TestBoundary(CoreTestCase):

    def setUp(self):
        super(TestBoundary, self).setUp()
        self.recovered = 0
        self.turnedOff = 0
        self.boundary = Boundary(3, self.recover, self.turnOff)

    def recover(self):
        self.recovered += 1

    def turnOff(self):
        self.turnedOff += 1

    def test_passes_through(self):
        self.assertEqual(5, self.boundary.call('x', lambda a, b: a + b, 2, 3))
        self.assertEqual((0, 0, 0), (self.boundary.errors, self.recovered, self.turnedOff))

    def test_error_recovers(self):
        self.expectMessages()
        self.assertIsNone(self.boundary.call('update', fail))
        self.assertEqual((1, 1, 0), (self.boundary.errors, self.recovered, self.turnedOff))
        self.assertTrue(self.boundary.isOn)
        self.assertEqual(['update failed (error 1 of 3)'], self.messages())

    def test_too_many_errors_turn_off(self):
        self.expectMessages()
        for _ in range(5):
            self.boundary.call('update', fail)
        self.assertEqual((3, 2, 1), (self.boundary.errors, self.recovered, self.turnedOff))
        self.assertFalse(self.boundary.isOn)
        called = []
        self.assertIsNone(self.boundary.call('later', called.append, 1))
        self.assertEqual([], called)

    def test_recover_failing_turns_off(self):
        self.expectMessages()
        self.boundary = Boundary(3, fail, self.turnOff)
        self.boundary.call('update', fail)
        self.assertFalse(self.boundary.isOn)
        self.assertEqual(1, self.turnedOff)

    def test_turn_off_once(self):
        self.boundary.turnOff('fini')
        self.boundary.turnOff('fini')
        self.assertEqual(1, self.turnedOff)
        self.assertEqual([], self.messages())

    def test_turn_off_failing_is_logged(self):
        self.expectMessages()
        self.boundary = Boundary(3, self.recover, fail)
        self.boundary.turnOff('fini')
        self.assertFalse(self.boundary.isOn)
        self.assertEqual(['turn off failed'], self.messages())

    def test_attempt(self):
        self.expectMessages()
        self.assertTrue(self.boundary.attempt('ok', lambda: None))
        self.assertFalse(self.boundary.attempt('step', fail))
        self.assertTrue(self.boundary.isOn)


if __name__ == '__main__':
    unittest.main()
