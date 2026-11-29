# -*- coding: utf-8 -*-
"""Frame times: a callback on every frame, current FPS and 1% low."""
import logging
import time
from collections import deque

import BigWorld

from gui.mods.sagtary_fps_ping.config import CLOCK_CHECK_TIME, CLOCK_MIN_RATIO, FPS_WINDOW
from gui.mods.sagtary_fps_ping.features.fps.low_fps import LowFPS

_logger = logging.getLogger('sagtary.fps_ping')


class FrameTimer(object):
    # Runs once per frame: a zero-delay callback that schedules itself again.
    # The time between two calls is one frame. Keeps the frame times of the last FPS_WINDOW seconds.
    # onFrame, if given, is called once per frame after the frame is counted; it must not raise. onFailed, if given,
    # is called once when the timer fails and stops: its FPS would no longer change. Once stopped, a frame callback
    # that still comes (one stop() could not cancel) does nothing.

    def __init__(self, onFrame=None, onFailed=None):
        self._onFrame = onFrame
        self._onFailed = onFailed
        self._running = False
        self._callbackID = None
        self._clock = time.clock
        self._clockName = 'time.clock()'
        # (clock time, time.time()) at the start, until the clock is checked.
        self._clockCheck = None
        self._lastTime = None
        # (end time, frame time) in seconds, and the sum of their frame times.
        self._frames = deque()
        self._framesTime = 0.0
        self.low = LowFPS()

    def start(self):
        self.stop()
        self._clockCheck = (self._clock(), time.time())
        self._resetFrames()
        self._running = True
        self._tick()

    def stop(self):
        self._running = False
        callbackID, self._callbackID = self._callbackID, None
        if callbackID is not None:
            BigWorld.cancelCallback(callbackID)

    def fps(self):
        if not self._frames or self._framesTime <= 0.0:
            return None
        return len(self._frames) / self._framesTime

    def _resetFrames(self):
        self._lastTime = None
        self._frames.clear()
        self._framesTime = 0.0
        self.low.reset()

    def _tick(self):
        self._callbackID = None
        if not self._running:
            return
        try:
            now = self._clock()
            if self._lastTime is not None:
                self._addFrame(now, now - self._lastTime)
            self._lastTime = now
            if self._clockCheck is not None:
                self._checkClock(now)
        except Exception:
            _logger.exception('frame timer failed, stopped')
            self._running = False
            if self._onFailed is not None:
                self._onFailed()
            return
        self._callbackID = BigWorld.callback(0.0, self._tick)
        if self._onFrame is not None:
            self._onFrame()

    def _addFrame(self, now, frameTime):
        self._frames.append((now, frameTime))
        self._framesTime += frameTime
        self.low.add(now, frameTime)
        # Keep only frames that ended within the last FPS_WINDOW seconds.
        while now - self._frames[0][0] >= FPS_WINDOW:
            self._framesTime -= self._frames.popleft()[1]

    def _checkClock(self, now):
        # Checked against the wall clock, time.time(): not BigWorld.time(), which runs at the replay's playback speed.
        clockStart, wallStart = self._clockCheck
        wallElapsed = time.time() - wallStart
        if wallElapsed < CLOCK_CHECK_TIME:
            return
        self._clockCheck = None
        ratio = (now - clockStart) / wallElapsed
        if ratio >= CLOCK_MIN_RATIO:
            return
        _logger.warning('clock %s runs at %.3f of time.time(), using BigWorld.timeExact()', self._clockName, ratio)
        self._clock = BigWorld.timeExact
        self._clockName = 'BigWorld.timeExact()'
        self._resetFrames()
