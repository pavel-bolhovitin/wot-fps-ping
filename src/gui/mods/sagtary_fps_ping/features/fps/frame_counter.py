# -*- coding: utf-8 -*-
"""Frame times: the current FPS and 1% low."""
import logging
import time
from collections import deque

import BigWorld

from gui.mods.sagtary_fps_ping.config import CLOCK_CHECK_TIME, CLOCK_MIN_RATIO, FPS_WINDOW
from gui.mods.sagtary_fps_ping.features.fps.low_fps import LowFPS

_logger = logging.getLogger('sagtary.fps_ping')


class FrameCounter(object):
    # frame() is called once per frame; the time between two calls is one frame. Keeps the frame times of the last
    # FPS_WINDOW seconds, for the FPS, and the 1% low.

    def __init__(self):
        self._clock = time.clock
        self._clockName = 'time.clock()'
        # (clock time, time.time()) at the reset, until the clock is checked.
        self._clockCheck = None
        self._lastTime = None
        # (end time, frame time) in seconds, and the sum of their frame times.
        self._frames = deque()
        self._framesTime = 0.0
        self.low = LowFPS()

    def reset(self):
        # No frames yet; the clock is checked again in the first CLOCK_CHECK_TIME seconds.
        self._clockCheck = (self._clock(), time.time())
        self._resetFrames()

    def frame(self):
        now = self._clock()
        if self._lastTime is not None:
            self._addFrame(now, now - self._lastTime)
        self._lastTime = now
        if self._clockCheck is not None:
            self._checkClock(now)

    def fps(self):
        if not self._frames or self._framesTime <= 0.0:
            return None
        return len(self._frames) / self._framesTime

    def _resetFrames(self):
        self._lastTime = None
        self._frames.clear()
        self._framesTime = 0.0
        self.low.reset()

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
