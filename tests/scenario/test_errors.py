# -*- coding: utf-8 -*-
"""Failures: the game's API fails, the Flash goes early, the mod's init cannot connect. No error may reach the game;
the game's own panel must be back whenever the line is gone; the mod recovers with the next battle, and after
MAX_ERRORS errors it is off."""
import unittest

from tests import support  # noqa: F401
from tests.support import trace as tracing
from tests.support.testcase import WotTestCase


class FailureCase(WotTestCase):

    def setUp(self):
        super(FailureCase, self).setUp()
        self.expectMessages()

    def assertClean(self, page):
        # The game's own panel back, no line, no callbacks.
        self.assertEqual([], page.flash.layers())
        self.assertTrue(page.flash.panelVisible())
        self.assertEqual(0, self.wot.sim.pending())
        self.assertEqual([], self.wot.errors)

    def errorCount(self):
        return len([record for record in tracing.errors(self.records()) if record.name == 'error'])


class TestApiFailures(FailureCase):

    MAX_ERRORS = 3

    def test_ping_fails_then_next_battle_works(self):
        page = self.startBattle()
        self.wot.faults.add('statPing')
        self.wot.run(0.5)
        self.assertClean(page)
        self.assertTrue(self.wot.hooks.boundary.isOn)
        self.assertEqual(1, self.wot.hooks.boundary.errors)
        # The battle goes on with the game's panel; the next one has the line again.
        self.wot.run(2.0)
        self.wot.avatarLeave()
        self.wot.closePage('p1')
        self.wot.faults.discard('statPing')
        second = self.startBattle('p2')
        self.assertEqual(u'60 fps 45 ms 00:00', self.lineText(second))

    def test_too_many_errors_turn_the_mod_off(self):
        self.wot.faults.add('statPing')
        for number in range(1, 5):
            page = self.startBattle('p%d' % number)
            self.assertClean(page)
            self.wot.avatarLeave()
            self.wot.closePage('p%d' % number)
        boundary = self.wot.hooks.boundary
        self.assertFalse(boundary.isOn)
        self.assertEqual(3, boundary.errors)
        self.assertEqual({}, self.wot.subscribers())
        self.assertIn('the mod is off until the game restarts (errors)', self.messages())
        # The game's methods still run, the mod does nothing.
        self.wot.faults.discard('statPing')
        page = self.wot.openPage('p9')
        self.wot.avatarReady()
        self.wot.run(1.0)
        self.assertClean(page)
        self.assertEqual(1, page.panel.populated)

    def test_callback_fails(self):
        self.wot.init()
        page = self.wot.openPage('p1')
        self.wot.faults.add('callback')
        self.wot.avatarReady()
        self.wot.run(1.0)
        self.assertClean(page)
        self.assertEqual(1, self.errorCount())
        # The start failed at the first frame's callback, before the first update: nothing polls the game.
        self.assertEqual(0, self.wot.calls['BigWorld.statPing'])

    def test_lag_fails_in_extended(self):
        page = self.startBattle()
        self.wot.extendedKey(True)
        self.wot.faults.add('statLagDetected')
        self.wot.run(1.0)
        self.assertClean(page)
        self.wot.extendedKey(False)
        self.wot.run(1.0)
        self.assertEqual([], self.wot.errors)

    def test_registry_fails_clock_is_24_hour(self):
        self.wot.registry = None
        page = self.startBattle()
        self.assertEqual(u'60 fps 45 ms 00:00', self.lineText(page))
        self.assertEqual(['cannot read the Windows time format, using 24-hour'], self.messages())
        self.assertTrue(self.wot.hooks.boundary.isOn)

    def test_slow_frame_clock_and_exact_clock_failing(self):
        self.wot.sim.frameClockRate = 0.3
        self.wot.faults.add('timeExact')
        page = self.startBattle()
        self.wot.run(2.0)
        self.assertClean(page)
        self.assertEqual(1, self.errorCount())


class TestFlashFailures(FailureCase):

    def test_flash_gone_before_dispose(self):
        # The page's Flash is gone while the battle still runs: the next change on the line fails, the mod lets go of
        # the page. (While nothing changes the line touches no Flash.)
        page = self.startBattle()
        page.flash.stage.invalidate()
        self.wot.run(0.5)
        self.assertEqual(2, self.wot.sim.pending())
        self.wot.ping = 80.0
        self.wot.run(0.5)
        self.assertEqual(0, self.wot.sim.pending())
        self.assertEqual([], self.wot.errors)
        self.assertFalse(self.wot.app.view.attached)
        self.wot.closePage('p1')
        second = self.startBattle('p2')
        self.assertEqual(1, len(second.flash.layers()))

    def test_dispose_with_flash_gone_first(self):
        # The line cannot be removed (it went with the Flash): logged, not an error of the mod; the next battle has
        # its line.
        page = self.startBattle()
        self.wot.avatarLeave()
        self.wot.closePage('p1', flashFirst=True)
        self.assertEqual([], self.wot.errors)
        self.assertEqual(['removing the line failed'], self.messages())
        self.assertEqual(0, self.wot.hooks.boundary.errors)
        self.assertFalse(page.open)
        second = self.startBattle('p2')
        self.assertEqual(u'60 fps 45 ms 00:00', self.lineText(second))

    def test_factory_returns_nothing(self):
        # Another game version: the class factory knows no Flash vectors.
        self.wot.init()
        page = self.wot.pages.setdefault('p1', None)
        from tests.support.fake_wot import WotPage
        page = WotPage(self.wot, 'p1')
        self.wot.pages['p1'] = page
        page.open = True
        page.flash.factory.getObject = lambda name: None
        page.flash.stage.populating = True
        page.panel._populate()
        page.flash.stage.populating = False
        self.assertClean(page)
        self.assertEqual(1, page.panel.populated)


class TestInitFailures(FailureCase):

    def test_missing_player_event(self):
        del self.wot.playerEvents.onAvatarBecomeNonPlayer
        self.wot.init()
        self.assertFalse(self.wot.hooks.boundary.isOn)
        self.assertEqual({}, self.wot.subscribers())
        self.assertIn('the mod is off until the game restarts (init failed)', self.messages())
        page = self.wot.openPage('p1')
        self.wot.avatarReady()
        self.wot.run(1.0)
        self.assertClean(page)

    def test_trace_folder_cannot_be_made(self):
        import os
        blocker = os.path.join(self.wot.traceDir, 'file')
        open(blocker, 'w').close()
        self.wot.unloadMod()
        self.wot.loadMod(traceDir=os.path.join(blocker, 'sub'))
        page = self.startBattle()
        self.assertEqual(u'60 fps 45 ms 00:00', self.lineText(page))
        self.assertEqual(['trace failed'], self.messages())


if __name__ == '__main__':
    unittest.main()
