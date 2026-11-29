# -*- coding: utf-8 -*-
"""Battle loop: measures frames, reads ping and lag, updates the view."""
from collections import deque

from gui.shared import EVENT_BUS_SCOPE
from gui.shared.events import GameEvent
from PlayerEvents import g_playerEvents

from gui.mods.sagtary_fps_ping.config import GRAPH_EVERY, GRAPH_POINTS, UPDATE_INTERVAL
from gui.mods.sagtary_fps_ping.features.clock import SecondTicker
from gui.mods.sagtary_fps_ping.features.fps.frame_counter import FrameCounter
from gui.mods.sagtary_fps_ping.features.lag import readLag
from gui.mods.sagtary_fps_ping.features.ping import readPing
from gui.mods.sagtary_fps_ping.game.replay import playingReplay, recordedFps


class Indicator(object):
    # Runs from the start to the end of a battle or a replay, on callbacks of the battle's scope: every frame counts
    # the frame and checks the clock; every UPDATE_INTERVAL reads the values and updates the texts and the lag lamp.
    # The graphs get a point every GRAPH_EVERY updates and are redrawn in the next frame, so one frame does not get
    # both. The graphs, the lag ticks, 1% low and the seconds are shown while the game's extended info key is held
    # (Alt by default, the same key that shows extra info on vehicle markers). The clock is updated in the first frame
    # of each second, by the computer's clock, so it keeps the real time at any replay speed.
    # Nothing here catches errors: the guard turns the whole mod off (see guard.py).

    def __init__(self, view, guard):
        self._view = view
        self._guard = guard
        # The extended info key listener and the callbacks of the battle; closed at its end.
        self._battle = guard.scope()
        self._frames = FrameCounter()
        self._secondTicker = SecondTicker()
        self._updates = 0
        # FPS and ping shown at every GRAPH_EVERY update, newest last: the graph points.
        self._fpsPoints = deque(maxlen=GRAPH_POINTS)
        self._pingPoints = deque(maxlen=GRAPH_POINTS)
        # Whether there was lag at any update since the last point, and the lag of each point.
        self._lagSincePoint = False
        self._lagPoints = deque(maxlen=GRAPH_POINTS)

    def install(self):
        # Runs in every battle and replay from now on.
        self._guard.subscribe(g_playerEvents.onAvatarReady, self.start)
        self._guard.subscribe(g_playerEvents.onAvatarBecomeNonPlayer, self.stop)

    def start(self):
        # A battle or a replay begins (also again, as after a replay is rewound): everything from the beginning.
        self._battle.close()
        self._frames.reset()
        self._secondTicker.reset()
        self._updates = 0
        for points in (self._fpsPoints, self._pingPoints, self._lagPoints):
            points.clear()
        self._lagSincePoint = False
        self._view.setExtended(False)
        self._battle.listen(GameEvent.SHOW_EXTENDED_INFO, self._onExtendedInfo, EVENT_BUS_SCOPE.BATTLE)
        self._onFrame()
        self._update()

    def stop(self):
        # The battle ends (or a replay is rewound): the line shows "-" until the next start or until it is removed.
        self._battle.close()
        self._view.clear()

    def _onFrame(self):
        self._frames.frame()
        localTime = self._secondTicker.check()
        if localTime is not None:
            self._view.setTime(localTime)
        self._battle.later('frame', 0.0, self._onFrame)

    def _update(self):
        fps = self._frames.fps()
        low = self._frames.low.fps()
        replay = playingReplay()
        ping = readPing(replay)
        lag = readLag(replay)
        self._lagSincePoint = self._lagSincePoint or lag
        newPoint = self._updates % GRAPH_EVERY == 0
        if newPoint:
            if fps is not None:
                self._fpsPoints.append(fps)
            if ping is not None:
                self._pingPoints.append(ping)
                self._lagPoints.append(self._lagSincePoint)
            self._lagSincePoint = False
        # A replay also shows the FPS of the battle as recorded in it. The FPS, its graph and 1% low are measured for
        # the playback.
        self._view.update(fps, low, ping, lag, replay is not None, recordedFps(replay))
        if newPoint and self._view.extended:
            self._battle.later('graphs', 0.0, self._drawGraphs)
        self._updates += 1
        self._battle.later('update', UPDATE_INTERVAL, self._update)

    def _onExtendedInfo(self, event):
        extended = bool(event.ctx.get('isDown'))
        if extended != self._view.extended:
            self._view.setExtended(extended)
            if extended:
                self._battle.later('graphs', 0.0, self._drawGraphs)

    def _drawGraphs(self):
        self._view.updateGraphs(self._fpsPoints, self._pingPoints, self._lagPoints)
