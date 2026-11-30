# -*- coding: utf-8 -*-
"""Frame times: the current FPS and 1% low."""
from collections import deque

from gui.mods.sagtary_fps_ping import log
from gui.mods.sagtary_fps_ping.config import CLOCK_CHECK_TIME, CLOCK_MIN_RATIO, FPS_WINDOW
from gui.mods.sagtary_fps_ping.core.features.fps.low_fps import LowFPS


class FrameCounter(object):
    # frame() is called once per frame; the time between two calls is one frame. Keeps the frame times of the last
    # FPS_WINDOW seconds, for the FPS, and the 1% low. Frames are timed by the Game's frame clock, time.clock(): wall
    # time only on Windows. It is checked against the wall clock in the first CLOCK_CHECK_TIME seconds after a reset;
    # if it runs slower than CLOCK_MIN_RATIO of it, the game's exact clock is used from then on.

    def __init__(self, game):
        self._game = game
        self._clock = game.frameClock
        self._clockName = 'frame'
        # (clock time, wall time) at the reset, until the clock is checked.
        self._clockCheck = None
        self._lastTime = None
        # (end time, frame time) in seconds, and the sum of their frame times.
        self._frames = deque()
        self._framesTime = 0.0
        # Frames since the last call of takeCount(): for the trace.
        self._count = 0
        self.low = LowFPS()

    def reset(self):
        # No frames yet; the clock is checked again in the first CLOCK_CHECK_TIME seconds.
        self._clockCheck = (self._clock(), self._game.wallClock())
        self._resetFrames()
        log.call('mod', 'frames.reset', clock=self._clockName)

    def frame(self):
        now = self._clock()
        self._count += 1
        if self._lastTime is not None:
            self._addFrame(now, now - self._lastTime)
        self._lastTime = now
        if self._clockCheck is not None:
            self._checkClock(now)

    def fps(self):
        if not self._frames or self._framesTime <= 0.0:
            return None
        return len(self._frames) / self._framesTime

    def takeCount(self):
        # Frames counted since the last call.
        count, self._count = self._count, 0
        return count

    def _resetFrames(self):
        self._lastTime = None
        self._frames.clear()
        self._framesTime = 0.0
        self.low.reset()

    def _addFrame(self, now, frameTime):
        if frameTime < 0.0:
            # The clock went back: the frame is not counted.
            log.event('mod', 'frames.clockBack', clock=self._clockName, step=frameTime)
            return
        self._frames.append((now, frameTime))
        self._framesTime += frameTime
        self.low.add(now, frameTime)
        # Keep only frames that ended within the last FPS_WINDOW seconds.
        while now - self._frames[0][0] >= FPS_WINDOW:
            self._framesTime -= self._frames.popleft()[1]

    def _checkClock(self, now):
        # Checked against the wall clock: not the game's time, which runs at the replay's playback speed.
        clockStart, wallStart = self._clockCheck
        wallElapsed = self._game.wallClock() - wallStart
        if wallElapsed < CLOCK_CHECK_TIME:
            return
        self._clockCheck = None
        ratio = (now - clockStart) / wallElapsed
        log.event('mod', 'frames.clockCheck', clock=self._clockName, ratio=ratio)
        if ratio >= CLOCK_MIN_RATIO:
            return
        log.warning('frame clock runs at %.3f of the wall clock, using the exact clock', ratio)
        self._clock = self._game.exactClock
        self._clockName = 'exact'
        self._resetFrames()
