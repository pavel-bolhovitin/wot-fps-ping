# -*- coding: utf-8 -*-
import time
import unittest

from tests import support  # noqa: F401
from gui.mods.sagtary_fps_ping.core.features.clock import readTimeFormats
from gui.mods.sagtary_fps_ping.core.line_view import LineView
from tests.support.fake_flash import FlashError
from tests.support.sim import FakePage
from tests.support.testcase import CoreTestCase

EVENING = time.struct_time((2026, 1, 1, 21, 5, 7, 3, 1, 0))


class _Creator(object):
    # What App.onPanelCreated does, for a view alone.

    def __init__(self, view):
        self.view = view

    def onPanelCreated(self, page):
        self.view.attach(page, readTimeFormats({}))


class TestLineView(CoreTestCase):

    def attach(self, view, page=None):
        page = page or FakePage()
        page.create(_Creator(view))
        return page

    def texts(self, page):
        found = []

        def walk(obj):
            html = obj.prop('htmlText')
            if html is not None and obj.prop('visible', True):
                import re
                stripped = re.sub(u'<[^>]+>', u'', html).strip()
                if stripped:
                    found.append(stripped)
            for child in obj.children():
                if child.prop('visible', True):
                    walk(child)
        for layer in page.flash.layers():
            walk(layer)
        return found

    def test_attach_takes_the_game_panel_place(self):
        view = LineView()
        page = self.attach(view)
        self.assertTrue(view.attached)
        self.assertEqual(1, len(page.flash.layers()))
        self.assertFalse(page.flash.panelVisible())
        self.assertEqual([u'-', u'fps', u'-', u'ms', u'-'], self.texts(page))

    def test_values_and_extended(self):
        view = LineView()
        page = self.attach(view)
        view.update(372.4, 261.0, 74.0, False, False, None)
        view.setTime(EVENING)
        self.assertEqual([u'372', u'fps', u'74', u'ms', u'21:05'], self.texts(page))
        view.setExtended(True)
        self.assertEqual([u'372', u'fps', u'/', u'261', u'low', u'74', u'ms', u'21:05:07'], self.texts(page))

    def test_replay(self):
        view = LineView()
        page = self.attach(view)
        view.update(367.0, 290.0, 45.0, False, True, 255)
        self.assertEqual([u'367', u'fps', u'/', u'255', u'replay', u'45', u'ms', u'-'], self.texts(page))

    def test_clear(self):
        view = LineView()
        page = self.attach(view)
        view.update(60.0, 50.0, 40.0, True, False, None)
        view.setExtended(True)
        view.clear()
        self.assertFalse(view.extended)
        self.assertEqual([u'-', u'fps', u'-', u'ms', u'-'], self.texts(page))

    def test_detach_gives_the_place_back(self):
        view = LineView()
        page = self.attach(view)
        view.detach()
        self.assertFalse(view.attached)
        self.assertEqual([], page.flash.layers())
        self.assertTrue(page.flash.panelVisible())
        view.detach()

    def test_full_numbers_over_999(self):
        # No cap: a number of 4 digits and more shows whole, its slot as wide as it needs.
        view = LineView()
        page = self.attach(view)
        view.update(1234.0, 1001.0, 1500.0, False, True, 2048)
        view.setExtended(True)
        self.assertEqual([u'1234', u'fps', u'/', u'1001', u'low', u'/', u'2048', u'replay', u'1500', u'ms', u'-'],
                         self.texts(page))

    def test_remove_takes_the_line_off(self):
        # The game disposes the panel: the line goes now, while the page is there (it may stay: the battle interface
        # reloaded), and the game's panel is shown.
        view = LineView()
        page = self.attach(view)
        view.remove(page)
        self.assertFalse(view.attached)
        self.assertEqual([], page.flash.layers())
        self.assertTrue(page.flash.panelVisible())
        view.update(60.0, 50.0, 40.0, False, False, None)
        view.remove(page)
        self.assertEqual([], page.flash.layers())

    def test_remove_with_dead_flash_lets_go_all_the_same(self):
        view = LineView()
        page = self.attach(view)
        page.flash.stage.invalidate()
        self.assertRaises(FlashError, view.remove, page)
        self.assertFalse(view.attached)

    def test_forget_touches_no_flash(self):
        view = LineView()
        page = self.attach(view)
        view.forget()
        page.flash.stage.invalidate()
        view.update(60.0, 50.0, 40.0, False, False, None)
        view.setExtended(True)
        view.updateGraphs([1.0, 2.0], [1.0, 2.0], [False])
        view.detach()
        self.assertFalse(view.attached)

    def test_remove_other_page_keeps_the_view(self):
        view = LineView()
        old = self.attach(view)
        view.detach()
        new = self.attach(view)
        view.remove(old)
        self.assertTrue(view.attached)
        self.assertEqual(1, len(new.flash.layers()))
        view.remove(new)
        self.assertFalse(view.attached)
        self.assertEqual([], new.flash.layers())

    def test_detach_with_dead_flash_lets_go_all_the_same(self):
        view = LineView()
        page = self.attach(view)
        page.flash.stage.invalidate()
        self.assertRaises(FlashError, view.detach)
        self.assertFalse(view.attached)
        view.update(60.0, 50.0, 40.0, False, False, None)

    def test_slot_digits_kept_over_pages(self):
        view = LineView()
        page = self.attach(view)
        view.update(1234.0, None, 5.0, False, False, None)
        view.remove(page)
        second = self.attach(view)
        view.update(60.0, None, 5.0, False, False, None)
        fps = [field for field in view._fpsText._fields[0]][0]
        self.assertAlmostEqual(8.25 * 4, fps.text.prop('width') - 4)
        self.assertEqual(1, len(second.flash.layers()))


if __name__ == '__main__':
    unittest.main()
