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
    # A failure of the start, of the measuring (the update, the frame timer, the clock) or of the view stops the
    # indicator for the battle and removes the view, which shows the game's own panel again: the player is never left
    # without FPS and ping, and nothing keeps running for a view that is gone.

    def __init__(self, view):
        self._view = view
        self._running = False
        self._callbackID = None
        self._graphCallbackID = None
        self._updates = 0
        self._frameTimer = FrameTimer(onFrame=self._onFrame, onFailed=self._onFailed)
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
        try:
            self._start()
        except Exception:
            _logger.exception('start failed, indicator stopped')
            self._onFailed()

    def _start(self):
        self._running = True
        self._updates = 0
        self._secondTicker.reset()
        self._fpsPoints.clear()
        self._pingPoints.clear()
        self._lagPoints.clear()
        self._lagSincePoint = False
        # Called directly: a failure here is the start's.
        self._view.setExtended(False)
        g_eventBus.addListener(GameEvent.SHOW_EXTENDED_INFO, self._onExtendedInfo, scope=EVENT_BUS_SCOPE.BATTLE)
        self._frameTimer.start()
        self._update()

    def stop(self):
        # Marked as stopped first, so it is stopped whatever fails below: the updates check it, start() in the next
        # battle sees it, and a failure of the view here (_runView calls stop() again) does not loop. Then the
        # listener and the view, then the callbacks.
        wasRunning, self._running = self._running, False
        if wasRunning:
            g_eventBus.removeListener(GameEvent.SHOW_EXTENDED_INFO, self._onExtendedInfo, scope=EVENT_BUS_SCOPE.BATTLE)
            self._runView(self._view.hide)
        self._frameTimer.stop()
        for name in ('_callbackID', '_graphCallbackID'):
            callbackID = getattr(self, name)
            if callbackID is not None:
                setattr(self, name, None)
                BigWorld.cancelCallback(callbackID)

    def _update(self):
        self._callbackID = None
        # Nothing once stopped. The first update comes from the start right after the frame timer's first frame, and
        # a failure of that frame (the timer, the clock or the view's time) stops the indicator already. Later, a
        # callback that stop() could not cancel may still come.
        if not self._running:
            return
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
            # Called directly: a failure of the view here is the update's, so the update is not scheduled again.
            self._view.update(fps, low, ping, lag, replayFps)
            if self._view.extended and newPoint:
                self._scheduleGraphs()
            self._updates += 1
        except Exception:
            _logger.exception('update failed, indicator stopped')
            self._onFailed()
            return
        self._callbackID = BigWorld.callback(UPDATE_INTERVAL, self._update)

    def _onFailed(self):
        # The start or the measuring failed: the indicator stops for this battle and the view is removed, which shows
        # the game's own panel again. Each step on its own, so a failure of one does not keep the other from running.
        try:
            self.stop()
        except Exception:
            _logger.exception('cannot stop the indicator')
        self._detachView()

    def _detachView(self):
        try:
            self._view.detach()
        except Exception:
            _logger.exception('cannot remove the view')

    def _onFrame(self):
        # The clock fails like the measuring: a frozen time would be wrong, and the error would come every frame.
        try:
            localTime = self._secondTicker.check()
        except Exception:
            _logger.exception('cannot read the local time, indicator stopped')
            self._onFailed()
            return
        if localTime is not None:
            self._runView(self._view.setTime, localTime)

    def _onExtendedInfo(self, event):
        extended = bool(event.ctx.get('isDown'))
        if not self._running or extended == self._view.extended:
            return
        self._runView(self._view.setExtended, extended)
        if extended:
            self._scheduleGraphs()

    def _scheduleGraphs(self):
        if self._view.attached and self._graphCallbackID is None:
            self._graphCallbackID = BigWorld.callback(0.0, self._updateGraphs)

    def _updateGraphs(self):
        self._graphCallbackID = None
        if not self._running:
            return
        self._runView(self._view.updateGraphs, self._fpsPoints, self._pingPoints, self._lagPoints)

    def _runView(self, update, *args):
        # A call of the view outside the start and the update: a failure stops the indicator for this battle and
        # removes the view. Also from stop(): the indicator is already marked as stopped there, so this does not loop.
        try:
            update(*args)
        except Exception:
            _logger.exception('view update failed, indicator stopped')
            self._onFailed()
