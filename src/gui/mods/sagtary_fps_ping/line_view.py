# -*- coding: utf-8 -*-
"""The line on the battle page: the features' Flash parts laid out in one line, in place of the game's own panel."""
import logging

from gui.mods.sagtary_fps_ping.config import (FPS_GRAPH_COLOUR, GAP_GRAPH, GAP_LAMP, GAP_PART, GAP_TICKS,
                                         GAP_TICKS_LAMP, GRAPH_SIZE, HIDE_GAME_PANEL, LAMP_RADIUS, VIEW_POSITION)
from gui.mods.sagtary_fps_ping.features.clock import ClockText
from gui.mods.sagtary_fps_ping.features.lag import LagTicks, Lamp
from gui.mods.sagtary_fps_ping.features.ping import pingColour
from gui.mods.sagtary_fps_ping.ui.flash_text import createShadow
from gui.mods.sagtary_fps_ping.ui.graph import Graph
from gui.mods.sagtary_fps_ping.ui.value_text import TextWidths, ValueText

_logger = logging.getLogger('sagtary.fps_ping')


class LineView(object):
    # Flash objects on the battle page, in place of the game's own FPS/ping panel, in one line.
    # Normal mode: "372fps    74ms ●    21:05". Extended mode (while Alt is held): each part with its graph before it,
    # 1% low after the fps, the lag ticks before the lamp, seconds in the clock:
    # "<graph> 372fps / 261low    <graph> 74ms <ticks> ●    21:05:37". In a replay the fps part also shows the FPS
    # recorded in the replay: "367fps / 255replay".
    # The ping part and the lamp are hidden while there is no ping, everything while there is no FPS.
    # Python cannot construct Flash objects itself; the game's class factory (App.utils.classFactory) does it.

    def __init__(self):
        self._container = None
        self._extended = False
        self._fps = None
        self._low = None
        self._replayFps = None
        self._ping = None
        self._lag = False
        # Local time for the clock, a time.struct_time.
        self._time = None
        # Visibility of each child as last set.
        self._visible = None
        # The most digits each value has had in this game session, by helper text ("fps", "low", "replay", "ms"): the
        # width of its number's slot. Kept while the client runs, over all battles and replays.
        self._slotDigits = {}
        # The game's own panel (its Flash object) while the view is attached, and whether it is hidden now.
        self._gamePanel = None
        self._gamePanelHidden = False

    @property
    def attached(self):
        return self._container is not None

    @property
    def extended(self):
        return self._extended

    def attach(self, panel):
        self.detach()
        flashObject = panel.flashObject
        factory = flashObject.root.utils.classFactory
        container = factory.getObject('flash.display.Sprite')
        container.x, container.y = VIEW_POSITION
        container.mouseEnabled = False
        container.mouseChildren = False
        shadow = createShadow(factory)
        if shadow is not None:
            filters = [shadow]
        else:
            try:
                # The drop shadow of the game's panel text (a Flash array comes to Python as a list).
                filters = flashObject.fpsTF.filters
            except Exception:
                _logger.exception('cannot read the text filters of the game panel')
                filters = None
        widths = TextWidths(factory)
        self._fpsGraph = Graph(factory, FPS_GRAPH_COLOUR)
        # fps, low, replay.
        self._fpsText = ValueText(factory, filters, widths, 3, self._slotDigits)
        self._pingGraph = Graph(factory, pingColour)
        self._pingText = ValueText(factory, filters, widths, 1, self._slotDigits)
        self._lagTicks = LagTicks(factory)
        self._lamp = Lamp(factory)
        self._clock = ClockText(factory, filters)
        # x of the children placed by _place, as last set.
        self._x = {}
        self._children = (self._fpsGraph.shape, self._fpsText.sprite, self._pingGraph.shape, self._pingText.sprite,
                          self._lagTicks.shape, self._lamp.shape, self._clock.text)
        for child in self._children:
            child.visible = False
            container.addChild(child)
        flashObject.parent.addChild(container)
        self._container = container
        self._visible = (False,) * len(self._children)
        # Hidden by _show only while the line shows something.
        self._gamePanel = flashObject if HIDE_GAME_PANEL else None
        self._gamePanelHidden = False

    def detach(self):
        container = self._container
        if container is None:
            return
        self._container = self._visible = None
        self._extended = False
        try:
            parent = container.parent
            if parent is not None:
                parent.removeChild(container)
        except Exception:
            _logger.exception('cannot remove the view')
        self._hideGamePanel(False)
        self._gamePanel = None

    def setExtended(self, extended):
        self._extended = extended
        self._show()

    def update(self, fps, low, ping, lag, replayFps=None):
        self._fps, self._low, self._ping, self._lag, self._replayFps = fps, low, ping, lag, replayFps
        self._show()

    def setTime(self, localTime):
        self._time = localTime
        self._show()

    def hide(self):
        self.update(None, None, None, False)

    def updateGraphs(self, fpsPoints, pingPoints, lagPoints):
        if self._container is None or not self._extended:
            return
        self._fpsGraph.draw(fpsPoints)
        self._pingGraph.draw(pingPoints)
        self._lagTicks.draw(lagPoints)

    def _show(self):
        # Sets the texts of the current mode, lays the line out from the left and shows only the parts with a value.
        if self._container is None:
            return
        extended, hasFps, hasPing = self._extended, self._fps is not None, self._ping is not None
        x = 0.0
        if hasFps:
            values = [(self._fps, u'fps')]
            if extended and self._low is not None:
                values.append((self._low, u'low'))
            if self._replayFps is not None:
                values.append((self._replayFps, u'replay'))
            self._fpsText.set(values)
            if extended:
                x += GRAPH_SIZE[0] + GAP_GRAPH
            self._fpsText.place(x)
            x += self._fpsText.width + GAP_PART
        if hasFps and hasPing:
            if extended:
                self._place(self._pingGraph.shape, x)
                x += GRAPH_SIZE[0] + GAP_GRAPH
            self._pingText.set([(self._ping, u'ms')])
            self._pingText.place(x)
            x += self._pingText.width
            if extended:
                x += GAP_TICKS
                self._place(self._lagTicks.shape, x)
                x += GRAPH_SIZE[0] + GAP_TICKS_LAMP
            else:
                x += GAP_LAMP
            self._lamp.set(self._lag)
            self._lamp.place(x)
            x += LAMP_RADIUS * 2 + GAP_PART
        hasClock = hasFps and self._time is not None
        if hasClock:
            self._clock.set(self._time, extended)
            self._clock.place(x)
        withPing = hasFps and hasPing
        visible = (extended and hasFps, hasFps, extended and withPing, withPing, extended and withPing, withPing,
                   hasClock)
        if visible != self._visible:
            for child, shown, wasShown in zip(self._children, visible, self._visible):
                if shown != wasShown:
                    child.visible = shown
            self._visible = visible
        self._hideGamePanel(hasFps)

    def _hideGamePanel(self, hidden):
        # The game's own panel is hidden only while the line shows something (it has FPS): whenever the line is empty,
        # the indicator not started, stopped or failed, or the view removed, the player has the game's panel. If the
        # panel cannot be changed, it is left as it is from then on.
        if self._gamePanel is None or hidden == self._gamePanelHidden:
            return
        try:
            self._gamePanel.visible = not hidden
            self._gamePanelHidden = hidden
        except Exception:
            _logger.exception('cannot %s the game debug panel', 'hide' if hidden else 'show')
            self._gamePanel = None

    def _place(self, child, x):
        # Sets child.x only when it changes.
        if self._x.get(id(child)) != x:
            child.x = x
            self._x[id(child)] = x
