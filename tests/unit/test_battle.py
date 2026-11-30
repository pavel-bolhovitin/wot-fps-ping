# -*- coding: utf-8 -*-
"""The battle loop and the App against the core's ports: FakeGame and FakePage."""
import unittest

from tests import support  # noqa: F401
from gui.mods.sagtary_fps_ping.config import GRAPH_POINTS
from gui.mods.sagtary_fps_ping.core.app import App
from gui.mods.sagtary_fps_ping.core.ports import Sample
from tests.support.fake_flash import FlashError
from tests.support.sim import FakePage
from tests.support.testcase import CoreTestCase


class AppCase(CoreTestCase):

    def setUp(self):
        super(AppCase, self).setUp()
        self.app = App(self.game)

    def page(self):
        page = FakePage()
        page.create(self.app)
        return page

    def run_(self, seconds, fps=100.0):
        self.sim.run(seconds, fps)

    def shown(self):
        view = self.app.view
        return view._fps, view._ping, view._lag


class TestBattleLoop(AppCase):

    def test_values_every_update(self):
        self.page()
        self.app.onBattleStart()
        self.run_(1.0)
        fps, ping, lag = self.shown()
        self.assertAlmostEqual(100.0, fps, delta=1.0)
        self.assertEqual((45.0, False), (ping, lag))
        self.assertEqual(6, self.game.calls['sample'])
        self.assertEqual(['frame', 'update'], self.app.battle._timers.waiting())

    def test_stop_cancels_everything(self):
        self.page()
        self.app.onBattleStart()
        self.run_(0.5)
        self.app.onBattleEnd()
        self.assertEqual(0, self.sim.pending())
        self.assertEqual((None, None, False), self.shown())
        samples = self.game.calls['sample']
        self.run_(1.0)
        self.assertEqual(samples, self.game.calls['sample'])

    def test_start_again_restarts(self):
        self.page()
        self.app.onBattleStart()
        self.run_(0.5)
        self.app.onBattleStart()
        self.assertLessEqual(self.sim.pending(), 2)
        self.run_(0.5)
        self.assertLessEqual(self.sim.pending(), 3)

    def test_ping_none_and_lag(self):
        self.page()
        self.game.values = Sample(ping=None, lag=True, replay=False, replayFps=None)
        self.app.onBattleStart()
        self.run_(0.3)
        self.assertEqual((None, True), self.shown()[1:])

    def test_graphs_drawn_while_extended(self):
        page = self.page()
        self.app.onBattleStart()
        self.run_(2.0)
        self.app.onExtendedInfo(True)
        self.run_(0.05)
        drawn = [r for r in self.traceRecords() if r.name == 'graphs']
        self.assertEqual(1, len(drawn))
        self.run_(GRAPH_POINTS + 5)
        battle = self.app.battle
        self.assertEqual(GRAPH_POINTS, len(battle._fpsPoints))
        self.assertTrue(page.flash.layers())

    def test_key_outside_battle_is_ignored(self):
        self.page()
        self.app.onExtendedInfo(True)
        self.assertFalse(self.app.view.extended)
        self.assertEqual(0, self.sim.pending())

    def test_battle_without_page(self):
        self.app.onBattleStart()
        self.run_(1.0)
        self.app.onExtendedInfo(True)
        self.run_(1.0)
        self.app.onBattleEnd()
        self.assertEqual(0, self.sim.pending())

    def test_page_comes_during_battle(self):
        self.app.onBattleStart()
        self.run_(0.5)
        page = self.page()
        self.run_(0.5)
        self.assertEqual(1, len(page.flash.layers()))
        self.assertIsNotNone(self.shown()[0])

    def test_replay_values(self):
        self.page()
        self.game.values = Sample(ping=70.0, lag=False, replay=True, replayFps=144)
        self.app.onBattleStart()
        self.run_(0.3)
        self.assertEqual((True, 144), (self.app.view._replay, self.app.view._replayFps))


class TestApp(AppCase):

    def test_reset_removes_the_line_and_stops(self):
        page = self.page()
        self.app.onBattleStart()
        self.run_(0.5)
        self.app.reset()
        self.assertEqual([], page.flash.layers())
        self.assertTrue(page.flash.panelVisible())
        self.assertEqual(0, self.sim.pending())
        self.assertFalse(self.app.battle.running)

    def test_reset_with_dead_flash_still_stops(self):
        page = self.page()
        self.app.onBattleStart()
        self.run_(0.5)
        page.flash.stage.invalidate()
        self.assertRaises(FlashError, self.app.reset)
        self.assertEqual(0, self.sim.pending())
        self.assertFalse(self.app.view.attached)

    def test_dispose_then_battle_goes_on_unseen(self):
        page = self.page()
        self.app.onBattleStart()
        self.run_(0.5)
        page.destroy(self.app)
        self.assertEqual([], page.flash.layers())
        self.assertTrue(page.flash.panelVisible())
        self.run_(1.0)
        self.app.onExtendedInfo(True)
        self.run_(0.5)
        self.app.onBattleEnd()

    def test_first_frame_callback_fails_nothing_polls(self):
        # Asking the first frame's callback fails as the battle starts: the start fails before the first update, the
        # API layer resets the App. Nothing is read from the game, nothing waits, the game's panel is back.
        page = self.page()
        callLater = self.game.callLater

        def failingFrame(name, delay, func, traceLevel=None):
            if name == 'frame':
                raise RuntimeError('simulated: no callback')
            return callLater(name, delay, func, traceLevel)
        self.game.callLater = failingFrame
        self.assertRaises(RuntimeError, self.app.onBattleStart)
        self.app.reset()
        self.run_(1.0)
        self.assertEqual(0, self.game.calls['sample'])
        self.assertEqual(0, self.sim.pending())
        self.assertEqual([], page.flash.layers())
        self.assertTrue(page.flash.panelVisible())

    def test_update_after_stop_polls_nothing(self):
        self.page()
        self.app.onBattleStart()
        self.app.onBattleEnd()
        samples = self.game.calls['sample']
        self.app.battle._update()
        self.assertEqual(samples, self.game.calls['sample'])
        self.assertEqual(0, self.sim.pending())

    def test_any_order(self):
        # Each call in any state: nothing fails, nothing leaks.
        page = self.page()
        for call in (self.app.onBattleEnd, self.app.onBattleEnd, self.app.onBattleStart, self.app.onBattleStart,
                     lambda: self.app.onExtendedInfo(True), lambda: self.app.onExtendedInfo(True),
                     lambda: self.app.onPanelDisposed(page), lambda: self.app.onPanelDisposed(page),
                     self.app.shutdown, self.app.onBattleStart, self.app.reset, self.app.reset):
            call()
            self.run_(0.3)
        self.app.onBattleEnd()
        self.assertEqual(0, self.sim.pending())


if __name__ == '__main__':
    unittest.main()
