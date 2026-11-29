# -*- coding: utf-8 -*-
"""The line on the battle page: the features' Flash parts laid out in one line, in place of the game's own panel."""
from gui.mods.sagtary_fps_ping.config import (FPS_GRAPH_COLOUR, GAP_GRAPH, GAP_LAMP, GAP_PART, GAP_TICKS,
                                         GAP_TICKS_LAMP, GRAPH_SIZE, HIDE_GAME_PANEL, LAMP_RADIUS, VIEW_POSITION)
from gui.mods.sagtary_fps_ping.features.clock import ClockText
from gui.mods.sagtary_fps_ping.features.lag import LagTicks, Lamp
from gui.mods.sagtary_fps_ping.features.ping import pingColour
from gui.mods.sagtary_fps_ping.ui.flash_text import createShadow
from gui.mods.sagtary_fps_ping.ui.graph import Graph
from gui.mods.sagtary_fps_ping.ui.value_text import TextWidths, ValueText


class LineView(object):
    # Flash objects on the battle page, in place of the game's own FPS/ping panel, in one line, all of it from when the
    # view is attached until it is removed; a value not known yet shows as "-".
    # Normal mode: "372fps    74ms ●    21:05". Extended mode (while Alt is held): each part with its graph before it,
    # 1% low after the fps, the lag ticks before the lamp, seconds in the clock:
    # "<graph> 372fps / 261low    <graph> 74ms <ticks> ●    21:05:37". In a replay the fps part also shows the FPS
    # recorded in the replay: "367fps / 255replay".
    # Python cannot construct Flash objects itself; the game's class factory (App.utils.classFactory) does it.

    def __init__(self):
        # The game's panel the view is on, the line's Flash objects and the game's own panel's Flash object (hidden by
        # the view while it is attached), set by attach().
        self._panel = None
        self.forget()
        # The most digits each value has had in this game session, by helper text ("fps", "low", "replay", "ms"): the
        # width of its number's slot. Kept while the client runs, over all battles and replays.
        self._slotDigits = {}

    @property
    def extended(self):
        return self._extended

    def attach(self, panel):
        # A new battle page; a page before it, if any, is gone.
        self.forget()
        flashObject = panel.flashObject
        factory = flashObject.root.utils.classFactory
        container = factory.getObject('flash.display.Sprite')
        container.x, container.y = VIEW_POSITION
        container.mouseEnabled = False
        container.mouseChildren = False
        filters = [createShadow(factory)]
        widths = TextWidths(factory)
        self._fpsGraph = Graph(factory, FPS_GRAPH_COLOUR)
        # fps, low, replay.
        self._fpsText = ValueText(factory, filters, widths, 3, self._slotDigits)
        self._pingGraph = Graph(factory, pingColour)
        self._pingText = ValueText(factory, filters, widths, 1, self._slotDigits)
        self._lagTicks = LagTicks(factory)
        self._lamp = Lamp(factory)
        self._clock = ClockText(factory, filters)
        # Shown only in extended mode.
        self._extendedParts = (self._fpsGraph.shape, self._pingGraph.shape, self._lagTicks.shape)
        # x of the children placed by _place, as last set.
        self._x = {}
        for child in self._extendedParts + (self._fpsText.sprite, self._pingText.sprite, self._lamp.shape,
                                            self._clock.text):
            container.addChild(child)
        flashObject.parent.addChild(container)
        self._container = container
        self._panel = panel
        if HIDE_GAME_PANEL:
            flashObject.visible = False
            self._gamePanel = flashObject
        self.setExtended(False)

    def detach(self):
        # The mod turns off while the battle page is still there: the game's panel is shown again if the view hid it,
        # and the line is removed. Nothing when not attached.
        container, gamePanel = self._container, self._gamePanel
        self.forget()
        if gamePanel is not None:
            gamePanel.visible = True
        if container is not None and container.parent is not None:
            container.parent.removeChild(container)

    def forget(self, panel=None):
        # The battle page goes (the game disposes its panel): the game destroys its panel and the line with the page,
        # and makes a new panel, shown, with the next page. So no Flash object is touched; the view only lets go of
        # them, and from now on does nothing until it is attached again. panel: the game's panel being disposed; then
        # only if the view is on that one, as the next page's panel may come before the last one goes.
        if panel is not None and panel is not self._panel:
            return
        self._panel = self._container = self._gamePanel = None
        self._fpsGraph = self._fpsText = self._pingGraph = self._pingText = None
        self._lagTicks = self._lamp = self._clock = None
        self._extendedParts = ()
        self._extended = False
        self._clearValues()

    def setExtended(self, extended):
        self._extended = extended
        if self._container is not None:
            for part in self._extendedParts:
                part.visible = extended
        self._show()

    def update(self, fps, low, ping, lag, replay, replayFps):
        # replay: whether a replay plays; replayFps: the FPS recorded in it, None if not known.
        self._fps, self._low, self._ping, self._lag = fps, low, ping, lag
        self._replay, self._replayFps = replay, replayFps
        self._show()

    def setTime(self, localTime):
        self._time = localTime
        self._show()

    def clear(self):
        # No values: each number and the clock "-", in normal mode (the extended info key is no longer heard), as
        # before a battle.
        self._clearValues()
        self.setExtended(False)

    def _clearValues(self):
        self._fps = self._low = self._ping = self._replayFps = None
        self._replay = False
        self._lag = False
        # Local time for the clock, a time.struct_time.
        self._time = None

    def updateGraphs(self, fpsPoints, pingPoints, lagPoints):
        if self._container is None or not self._extended:
            return
        self._fpsGraph.draw(fpsPoints)
        self._pingGraph.draw(pingPoints)
        self._lagTicks.draw(lagPoints)

    def _show(self):
        # Sets the texts of the current mode and lays the line out from the left.
        if self._container is None:
            return
        extended = self._extended
        x = 0.0
        values = [(self._fps, u'fps')]
        if extended:
            values.append((self._low, u'low'))
        if self._replay:
            values.append((self._replayFps, u'replay'))
        self._fpsText.set(values)
        if extended:
            x += GRAPH_SIZE[0] + GAP_GRAPH
        self._fpsText.place(x)
        x += self._fpsText.width + GAP_PART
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
        self._clock.set(self._time, extended)
        self._clock.place(x)

    def _place(self, child, x):
        # Sets child.x only when it changes.
        if self._x.get(id(child)) != x:
            child.x = x
            self._x[id(child)] = x
