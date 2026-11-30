# -*- coding: utf-8 -*-
"""Battles and replays as the game runs them, through the whole mod."""
import unittest

from tests import support  # noqa: F401
from tests.support import library
from tests.support import trace as tracing
from tests.support.testcase import WotTestCase


class TestBattle(WotTestCase):

    def test_line_in_battle(self):
        page = self.startBattle()
        self.assertEqual(1, len(page.flash.layers()))
        self.assertFalse(page.flash.panelVisible())
        self.assertEqual(u'60 fps 45 ms 00:00', self.lineText(page))

    def test_extended_key(self):
        page = self.startBattle()
        self.wot.run(2.0)
        self.wot.extendedKey(True)
        self.wot.run(0.1)
        self.assertEqual(u'60 fps / 60 low 45 ms 00:00:03', self.lineText(page))
        self.wot.extendedKey(False)
        self.wot.run(0.1)
        self.assertEqual(u'60 fps 45 ms 00:00', self.lineText(page))

    def test_battle_end_and_page_gone(self):
        page = self.startBattle()
        self.wot.avatarLeave()
        self.assertEqual(u'- fps - ms -', self.lineText(page))
        self.assertEqual(0, self.wot.sim.pending())
        self.assertEqual([], self.wot.keyListeners())
        self.wot.closePage('p1')
        self.assertEqual(1, page.panel.disposed)
        self.wot.run(1.0)

    def test_dispose_removes_the_line(self):
        # The game disposes the panel: the line goes before the game's _dispose runs, while the page is there.
        page = self.startBattle()
        self.wot.avatarLeave()
        self.wot.closePage('p1', flashStays=True)
        self.assertEqual([], page.flash.layers())
        self.assertTrue(page.flash.panelVisible())

    def test_reload_battle_interface(self):
        # The battle interface reloaded: the old page stays on the screen without a line, the new one has the line.
        self.play(library.reload())
        old, new = self.wot.allPages
        self.assertEqual([], old.flash.layers())
        self.assertTrue(old.flash.panelVisible())
        self.assertEqual(2, len(tracing.select(self.records(), 'out', 'DebugPanel.flashObject.parent.removeChild')))

    def test_new_page_before_the_old_one_goes(self):
        # The next page comes while the line is on the one before: that line goes first.
        first = self.startBattle('p1')
        second = self.wot.openPage('p2')
        self.assertEqual([], first.flash.layers())
        self.assertTrue(first.flash.panelVisible())
        self.assertEqual(1, len(second.flash.layers()))
        self.wot.closePage('p1')
        self.assertEqual(1, len(second.flash.layers()))

    def test_game_methods_still_run(self):
        page = self.startBattle()
        self.wot.closePage('p1')
        self.assertEqual((1, 1), (page.panel.populated, page.panel.disposed))

    def test_fini_undoes_everything(self):
        page = self.startBattle()
        self.wot.extendedKey(True)
        self.wot.fini()
        self.assertEqual([], page.flash.layers())
        self.assertTrue(page.flash.panelVisible())
        self.assertEqual(0, self.wot.sim.pending())
        self.assertEqual([], self.wot.keyListeners())
        self.assertEqual({}, self.wot.subscribers())
        self.wot.avatarReady()
        self.wot.run(1.0)
        self.assertEqual([], page.flash.layers())

    def test_api_calls_per_second(self):
        self.startBattle()
        calls = dict(self.wot.calls)
        self.wot.run(10.0)
        delta = dict((name, self.wot.calls[name] - calls.get(name, 0)) for name in self.wot.calls)
        self.assertEqual(50, delta['BigWorld.statPing'])
        self.assertEqual(50, delta['BigWorld.statLagDetected'])
        # One callback a frame, one an update, one a graph point only while extended.
        self.assertEqual(600 + 50, delta['BigWorld.callback'])
        self.assertEqual(0, delta.get('BigWorld.cancelCallback', 0))

    def test_scenario(self):
        self.play(library.battle())

    def test_two_battles(self):
        self.play(library.twoBattles())
        page = self.wot.pages['p2']
        self.assertEqual(2, len(tracing.select(self.records(), 'mod', 'view.attach')))
        self.assertEqual(1, len(tracing.select(self.records(), 'mod', 'view.forget.other')))
        self.assertFalse(page.open)


class TestReplay(WotTestCase):

    def test_recorded_values(self):
        self.wot.replay.playing = True
        self.wot.ping = 999.0
        page = self.startBattle()
        self.assertEqual(u'60 fps / 144 replay 60 ms 00:00', self.lineText(page))
        self.assertEqual(0, self.wot.calls['BigWorld.statPing'])

    def test_no_ping_yet(self):
        self.wot.ping = 999.0
        page = self.startBattle()
        self.assertEqual(u'60 fps - ms 00:00', self.lineText(page))

    def test_fast_replay_keeps_wall_clock(self):
        self.wot.replay.playing = True
        self.wot.sim.speed = 4.0
        page = self.startBattle()
        self.wot.run(5.0)
        self.assertEqual(u'60 fps / 144 replay 60 ms 00:00', self.lineText(page))
        self.wot.extendedKey(True)
        self.wot.run(0.1)
        self.assertTrue(self.lineText(page).endswith(u'00:00:06'))

    def test_scenario(self):
        self.play(library.replay())
        starts = tracing.select(self.records(), 'mod', 'battle.start')
        self.assertEqual(2, len(starts))


class TestTraceFile(WotTestCase):

    TRACE_LEVEL = 2

    def test_contents(self):
        self.play(library.battle())
        lines = self.wot.traceLines()
        self.assertTrue(lines[0].startswith('# sagtary.fps_ping '))
        records = self.records()
        self.assertEqual([], tracing.errors(records))
        self.assertEqual(1, tracing.count(records, 'in', 'init'))
        self.assertEqual(1, tracing.count(records, 'in', 'fini'))
        self.assertEqual(1, tracing.count(records, 'in', 'DebugPanel._populate'))
        self.assertEqual(3, tracing.count(records, 'in', 'GameEvent.SHOW_EXTENDED_INFO'))
        updates = tracing.select(records, 'mod', 'update')
        self.assertGreater(len(updates), 25)
        self.assertEqual(0, tracing.count(records, 'out', 'BigWorld.callback') -
                         len(tracing.select(records, 'out', 'BigWorld.callback', name='update')) -
                         len(tracing.select(records, 'out', 'BigWorld.callback', name='graphs')))

    def test_no_trace(self):
        self.wot.unloadMod()
        self.wot.loadMod(traceLevel=0)
        self.play(library.battle())
        self.assertEqual([], self.wot.traceFiles())


class TestFramesTrace(WotTestCase):

    def test_every_frame(self):
        self.startBattle()
        before = len(self.records())
        self.wot.run(1.0)
        records = self.records()[before:]
        self.assertEqual(60, len(tracing.select(records, 'in', 'BigWorld.callback', name='frame')))


if __name__ == '__main__':
    unittest.main()
