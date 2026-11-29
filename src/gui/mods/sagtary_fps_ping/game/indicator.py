# -*- coding: utf-8 -*-
"""Battle loop: measures frames, reads ping and lag, updates the view."""
import logging
from collections import deque

import BigWorld
from gui.shared import EVENT_BUS_SCOPE, g_eventBus
from gui.shared.events import GameEvent
from PlayerEvents import g_playerEvents

from gui.mods.sagtary_fps_ping.config import GRAPH_EVERY, GRAPH_POINTS, UPDATE_INTERVAL
from gui.mods.sagtary_fps_ping.features.clock import SecondTicker
from gui.mods.sagtary_fps_ping.features.fps.frame_timer import FrameTimer
from gui.mods.sagtary_fps_ping.features.lag import readLag
from gui.mods.sagtary_fps_ping.features.ping import readPing
from gui.mods.sagtary_fps_ping.game.replay import playingReplay, recordedFps

_logger = logging.getLogger('sagtary.fps_ping')


class Indicator(object):
    # Runs from the start to the end of a battle. Texts and the lag lamp every UPDATE_INTERVAL; the graphs get a point
    # and are redrawn every GRAPH_EVERY updates, in the frame after the texts, so one frame does not get both. The
    # graphs, the lag ticks and 1% low are shown while the game's extended info key is held (Alt by default, the same
    # key that shows extra info on vehicle markers). The clock is checked on every frame and updated in the first
    # frame of each second, by the computer's clock, so it keeps the real time at any replay speed.

    def __init__(self, view):
        self._view = view
        self._running = False
        self._callbackID = None
        self._graphCallbackID = None
        self._updates = 0
        self._frameTimer = FrameTimer(onFrame=self._onFrame)
        self._secondTicker = SecondTicker()
        # FPS and ping shown at every GRAPH_EVERY update, newest last: the graph points.
        self._fpsPoints = deque(maxlen=GRAPH_POINTS)
        self._pingPoints = deque(maxlen=GRAPH_POINTS)
        # Whether there was lag at any update since the last point, and the lag of each point.
        self._lagSincePoint = False
        self._lagPoints = deque(maxlen=GRAPH_POINTS)

    def install(self):
        # Runs in every battle and replay from now on.
        g_playerEvents.onAvatarReady += self.start
        g_playerEvents.onAvatarBecomeNonPlayer += self.stop

    def uninstall(self):
        # Also when not installed.
        g_playerEvents.onAvatarReady -= self.start
        g_playerEvents.onAvatarBecomeNonPlayer -= self.stop
        self.stop()

    def start(self):
        if self._running:
            return
        self._running = True
        self._updates = 0
        self._secondTicker.reset()
        self._fpsPoints.clear()
        self._pingPoints.clear()
        self._lagPoints.clear()
        self._lagSincePoint = False
        self._runView(self._view.setExtended, False)
        g_eventBus.addListener(GameEvent.SHOW_EXTENDED_INFO, self._onExtendedInfo, scope=EVENT_BUS_SCOPE.BATTLE)
        self._frameTimer.start()
        self._update()

    def stop(self):
        self._frameTimer.stop()
        for name in ('_callbackID', '_graphCallbackID'):
            callbackID = getattr(self, name)
            if callbackID is not None:
                BigWorld.cancelCallback(callbackID)
                setattr(self, name, None)
        if self._running:
            self._running = False
            self._runView(self._view.hide)
            g_eventBus.removeListener(GameEvent.SHOW_EXTENDED_INFO, self._onExtendedInfo, scope=EVENT_BUS_SCOPE.BATTLE)

    def _update(self):
        self._callbackID = None
        try:
            fps = self._frameTimer.fps()
            low = self._frameTimer.low.fps()
            replay = playingReplay()
            ping = readPing(replay)
            lag = readLag(replay)
            self._lagSincePoint = self._lagSincePoint or lag
            # A replay also shows the FPS of the battle as recorded in it. The FPS, its graph and 1% low are measured
            # for the playback.
            replayFps = recordedFps(replay)
            newPoint = self._updates % GRAPH_EVERY == 0
            if newPoint:
                if fps is not None:
                    self._fpsPoints.append(fps)
                if ping is not None:
                    self._pingPoints.append(ping)
                    self._lagPoints.append(self._lagSincePoint)
                self._lagSincePoint = False
            self._runView(self._view.update, fps, low, ping, lag, replayFps)
            if self._view.extended and newPoint:
                self._scheduleGraphs()
            self._updates += 1
        except Exception:
            _logger.exception('update failed, indicator stopped')
            self.stop()
            return
        self._callbackID = BigWorld.callback(UPDATE_INTERVAL, self._update)

    def _onFrame(self):
        try:
            localTime = self._secondTicker.check()
        except Exception:
            _logger.exception('cannot read the local time')
            return
        if localTime is not None:
            self._runView(self._view.setTime, localTime)

    def _onExtendedInfo(self, event):
        extended = bool(event.ctx.get('isDown'))
        if extended == self._view.extended:
            return
        self._runView(self._view.setExtended, extended)
        if extended:
            self._scheduleGraphs()

    def _scheduleGraphs(self):
        if self._view.attached and self._graphCallbackID is None:
            self._graphCallbackID = BigWorld.callback(0.0, self._updateGraphs)

    def _updateGraphs(self):
        self._graphCallbackID = None
        self._runView(self._view.updateGraphs, self._fpsPoints, self._pingPoints, self._lagPoints)

    def _runView(self, update, *args):
        try:
            update(*args)
        except Exception:
            _logger.exception('view update failed, view removed')
            self._view.detach()
