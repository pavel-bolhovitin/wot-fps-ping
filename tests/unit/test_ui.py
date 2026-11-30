# -*- coding: utf-8 -*-
import unittest

from tests import support  # noqa: F401
from gui.mods.sagtary_fps_ping.config import GRAPH_POINTS, LAG_COLOURS, PING_ZONES, TEXT_WIDTHS
from gui.mods.sagtary_fps_ping.core.features.lag import LagTicks, Lamp
from gui.mods.sagtary_fps_ping.core.features.ping import pingColour
from gui.mods.sagtary_fps_ping.core.ui.drawing import createVectors
from gui.mods.sagtary_fps_ping.core.ui.graph import Graph
from gui.mods.sagtary_fps_ping.core.ui.value_text import TextWidths, ValueText
from tests.support.fake_flash import FlashError, PageFlash
from tests.support.testcase import CoreTestCase


class FlashCase(CoreTestCase):

    def setUp(self):
        super(FlashCase, self).setUp()
        self.flash = PageFlash()
        self.flash.stage.populating = True
        self.factory = self.flash.factory


class TestTextWidths(FlashCase):

    def test_measured(self):
        widths = TextWidths(self.factory)
        self.assertAlmostEqual(8.25 * 3, widths.slot(3))
        self.assertAlmostEqual(40.6, widths.unit(u'replay'))

    def test_nothing_measured_gives_the_defaults(self):
        self.expectMessages()
        self.flash.stage.measure = False
        widths = TextWidths(self.factory)
        self.assertEqual(TEXT_WIDTHS[0] * 2, widths.slot(2))
        self.assertEqual(TEXT_WIDTHS[1][u'fps'], widths.unit(u'fps'))
        self.assertEqual(1, len(self.messages()))


class TestValueText(FlashCase):

    def make(self, count=3, slotDigits=None):
        return ValueText(self.factory, [], TextWidths(self.factory), count, {} if slotDigits is None else slotDigits)

    def shown(self, valueText):
        return [field.text.prop('htmlText') for fields in valueText._fields for field in fields
                if field is not None and field.text.prop('visible')]

    def test_values_and_dash(self):
        valueText = self.make()
        valueText.set([(372.4, u'fps'), (None, u'low')])
        shown = self.shown(valueText)
        self.assertEqual(5, len(shown))
        self.assertIn(u'>372<', shown[0])
        self.assertIn(u'>-<', shown[3])

    def test_slot_widens_for_the_session(self):
        slotDigits = {}
        valueText = self.make(1, slotDigits)
        valueText.set([(99, u'fps')])
        narrow = valueText.width
        valueText.set([(1000, u'fps')])
        wide = valueText.width
        valueText.set([(5, u'fps')])
        self.assertAlmostEqual(8.25 * 2, wide - narrow)
        self.assertEqual(wide, valueText.width)
        self.assertEqual({u'fps': 4}, slotDigits)
        self.assertEqual(1, len([r for r in self.traceRecords() if r.name == 'slot.widen']))

    def test_same_values_touch_nothing(self):
        valueText = self.make()
        valueText.set([(60, u'fps')])
        before = self.flash.stage.accessCount
        valueText.set([(60.2, u'fps')])
        self.assertEqual(before, self.flash.stage.accessCount)


class TestGraphs(FlashCase):

    def test_ping_colours(self):
        self.assertEqual(PING_ZONES[0][1], pingColour(59))
        self.assertEqual(PING_ZONES[1][1], pingColour(60))
        self.assertEqual(PING_ZONES[2][1], pingColour(500))

    def test_graph_needs_two_points(self):
        graph = Graph(self.factory, 0xFFFFFF)
        graph.draw([100.0])
        self.assertEqual([('clear',)], graph.shape.graphics.calls)

    def test_graph_colours_by_segment(self):
        graph = Graph(self.factory, pingColour)
        graph.draw([40.0, 50.0, 130.0, 45.0])
        fills = [call[1] for call in graph.shape.graphics.calls if call[0] == 'beginFill']
        # Segments green (40-50), red (50-130 and 130-45: their higher end); the dot green (the newest value).
        self.assertEqual(set([PING_ZONES[0][1], PING_ZONES[2][1]]), set(fills[:-1]))
        self.assertEqual(PING_ZONES[0][1], fills[-1])

    def test_full_graph(self):
        graph = Graph(self.factory, 0xFFFFFF)
        graph.draw([float(value) for value in range(GRAPH_POINTS)])
        paths = [call for call in graph.shape.graphics.calls if call[0] == 'drawPath']
        self.assertTrue(paths)

    def test_lag_ticks(self):
        ticks = LagTicks(self.factory)
        ticks.draw([False, True, False])
        fills = [call[1] for call in ticks.shape.graphics.calls if call[0] == 'beginFill']
        self.assertEqual(LAG_COLOURS, tuple(fills[1:]))

    def test_lamp_redrawn_only_on_change(self):
        lamp = Lamp(self.factory)
        lamp.set(False)
        lamp.set(False)
        lamp.set(True)
        fills = [call[1] for call in lamp.shape.graphics.calls if call[0] == 'beginFill']
        self.assertEqual([LAG_COLOURS[1]], fills)
        self.assertEqual(2, len([r for r in self.traceRecords() if r.name == 'lamp']))

    def test_vectors_missing(self):
        self.flash.factory.getObject = lambda name: None
        self.assertRaises(RuntimeError, createVectors, self.flash.factory)

    def test_factory_only_while_populating(self):
        self.flash.stage.populating = False
        self.assertRaises(FlashError, Graph, self.factory, 0xFFFFFF)


if __name__ == '__main__':
    unittest.main()
