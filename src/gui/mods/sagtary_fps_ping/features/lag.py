# -*- coding: utf-8 -*-
"""Lag: whether the server's updates come, the lag lamp and the lag ticks."""
import logging

import BigWorld

from gui.mods.sagtary_fps_ping.config import (GRAPH_POINTS, GRAPH_SIZE, GRAPH_Y, LAG_COLOURS, LAMP_OUTLINE,
                                         LAMP_RADIUS, TICK_HEIGHT, TICK_OUTLINE, TICK_WIDTH)
from gui.mods.sagtary_fps_ping.ui.drawing import createVectors, refill

_logger = logging.getLogger('sagtary.fps_ping')


def readLag(replay):
    # Whether the server's updates do not come now, as the game panel's lamp shows; in a replay as recorded in it.
    # replay: the replay controller while a replay plays, else None.
    return bool(replay.isLaggingNow if replay is not None else BigWorld.statLagDetected())


class Lamp(object):
    # The lag lamp, a circle with a dark outline, green or red. Redrawn only when the state changes.

    def __init__(self, factory):
        self.shape = factory.getObject('flash.display.Shape')
        self.shape.y = GRAPH_Y + GRAPH_SIZE[1] / 2.0
        self._lag = None
        self._x = None

    def set(self, lag):
        if lag == self._lag:
            return
        self._lag = lag
        graphics = self.shape.graphics
        graphics.clear()
        graphics.lineStyle(*LAMP_OUTLINE)
        graphics.beginFill(LAG_COLOURS[1 if lag else 0], 1.0)
        graphics.drawCircle(0, 0, LAMP_RADIUS)
        graphics.endFill()

    def place(self, x):
        # x of the lamp's left edge.
        if x != self._x:
            self.shape.x = x + LAMP_RADIUS
            self._x = x


class LagTicks(object):
    # One tick per graph point, newest at the right edge: short and green without lag in that second, full height
    # and red with lag. Each tick has a dark outline under it.

    def __init__(self, factory):
        self.shape = factory.getObject('flash.display.Shape')
        self.shape.y = GRAPH_Y
        self._paths = createVectors(factory)

    def draw(self, points):
        graphics = self.shape.graphics
        graphics.clear()
        if not points:
            return
        width, height = GRAPH_SIZE
        step = float(width) / GRAPH_POINTS
        outlineWidth, outlineColour, outlineAlpha = TICK_OUTLINE
        outlines, ticks = [], ([], [])
        for index, lag in enumerate(points):
            x = width - step * (len(points) - index)
            tickHeight = height if lag else TICK_HEIGHT
            outlines.append((x, height - tickHeight - 0.5, outlineWidth, tickHeight + 0.5))
            ticks[1 if lag else 0].append((x + (outlineWidth - TICK_WIDTH) / 2.0, height - tickHeight, TICK_WIDTH,
                                           tickHeight))
        for rects, colour, alpha in ((outlines, outlineColour, outlineAlpha), (ticks[0], LAG_COLOURS[0], 1.0),
                                     (ticks[1], LAG_COLOURS[1], 1.0)):
            if rects:
                self._fillRects(graphics, rects, colour, alpha)

    def _fillRects(self, graphics, rects, colour, alpha):
        graphics.beginFill(colour, alpha)
        if self._paths is not None:
            try:
                # Each rectangle: moveTo and four lineTo.
                commands, data = self._paths
                refill(commands, [1, 2, 2, 2, 2] * len(rects))
                refill(data, [value for x, y, w, h in rects
                              for value in (x, y, x + w, y, x + w, y + h, x, y + h, x, y)])
                graphics.drawPath(commands, data)
                graphics.endFill()
                return
            except Exception:
                _logger.exception('drawPath failed for the lag ticks, drawing with drawRect')
                self._paths = None
        for rect in rects:
            graphics.drawRect(*rect)
        graphics.endFill()
