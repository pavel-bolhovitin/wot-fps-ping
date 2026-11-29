# -*- coding: utf-8 -*-
"""A line graph of the last values."""
import logging

from gui.mods.sagtary_fps_ping.config import (GRAPH_DOT, GRAPH_FILL_ALPHA, GRAPH_HEADROOM, GRAPH_LINE, GRAPH_OUTLINE,
                                         GRAPH_POINTS, GRAPH_SIZE, GRAPH_Y)
from gui.mods.sagtary_fps_ping.ui.drawing import createVectors, refill

_logger = logging.getLogger('sagtary.fps_ping')


class Graph(object):
    # A line graph of the last GRAPH_POINTS values, newest at the right edge: fill under the line, a light dark
    # outline, the line, a dot on the newest point. colour: one colour, or a function of a value that gives its colour;
    # then each segment between two points, with the fill under it, gets the colour of its higher end, so a spike is
    # coloured down to the bottom, and the dot the colour of the newest value. Segments of one colour in a row are
    # drawn as one run; all runs of one colour in one Graphics.drawPath call.

    def __init__(self, factory, colour):
        self.shape = factory.getObject('flash.display.Shape')
        self.shape.y = GRAPH_Y
        self._colourOf = colour if callable(colour) else (lambda value: colour)
        self._paths = createVectors(factory)

    def draw(self, points):
        graphics = self.shape.graphics
        width, height = GRAPH_SIZE
        graphics.clear()
        scale = max(points) * GRAPH_HEADROOM if len(points) >= 2 else 0.0
        if scale <= 0.0:
            return
        step = float(width) / (GRAPH_POINTS - 1)
        left = width - step * (len(points) - 1)
        coords = [(left + i * step, height * (1.0 - value / scale)) for i, value in enumerate(points)]
        # {colour: [(first point, last point) of each run]}
        runs = {}
        colours = [self._colourOf(max(points[i], points[i + 1])) for i in range(len(points) - 1)]
        start = 0
        for index in range(1, len(colours) + 1):
            if index == len(colours) or colours[index] != colours[start]:
                runs.setdefault(colours[start], []).append((start, index))
                start = index
        dot = self._colourOf(points[-1])
        # Each run as a polyline of its points, and as a polygon closed along the bottom for the fill.
        lines = dict((colour, [coords[first:last + 1] for first, last in spans]) for colour, spans in runs.items())
        fills = dict((colour, [[(coords[first][0], height)] + coords[first:last + 1] + [(coords[last][0], height)]
                               for first, last in spans]) for colour, spans in runs.items())
        if self._paths is not None:
            try:
                self._drawAll(graphics, coords, fills, lines, dot, self._drawShapesPath)
                return
            except Exception:
                _logger.exception('drawPath failed, drawing with lineTo')
                self._paths = None
                graphics.clear()
        self._drawAll(graphics, coords, fills, lines, dot, self._drawShapesLines)

    def _drawAll(self, graphics, coords, fills, lines, dot, drawShapes):
        for colour, shapes in fills.items():
            graphics.beginFill(colour, GRAPH_FILL_ALPHA)
            drawShapes(graphics, shapes)
            graphics.endFill()
        # The line's dark outline: the whole line drawn wider under the coloured runs.
        graphics.lineStyle(*GRAPH_OUTLINE)
        drawShapes(graphics, [coords])
        for colour, shapes in lines.items():
            graphics.lineStyle(GRAPH_LINE, colour, 1.0)
            drawShapes(graphics, shapes)
        graphics.lineStyle()
        graphics.beginFill(dot, 1.0)
        graphics.drawCircle(coords[-1][0], coords[-1][1], GRAPH_DOT)
        graphics.endFill()

    def _drawShapesPath(self, graphics, shapes):
        # All shapes in one call: Graphics.drawPath takes all points at once (command 1 = moveTo, 2 = lineTo).
        commands, data = self._paths
        refill(commands, [command for shape in shapes for command in [1] + [2] * (len(shape) - 1)])
        refill(data, [value for shape in shapes for point in shape for value in point])
        graphics.drawPath(commands, data)

    @staticmethod
    def _drawShapesLines(graphics, shapes):
        # Fallback: one Flash call per point.
        for shape in shapes:
            graphics.moveTo(*shape[0])
            for x, y in shape[1:]:
                graphics.lineTo(x, y)
