# -*- coding: utf-8 -*-
"""Battle loop: measures frames, reads ping and lag, updates the view."""
from collections import deque

from gui.mods.sagtary_fps_ping import log
from gui.mods.sagtary_fps_ping.config import GRAPH_EVERY, GRAPH_POINTS, UPDATE_INTERVAL
from gui.mods.sagtary_fps_ping.core.features.clock import SecondTicker
from gui.mods.sagtary_fps_ping.core.features.fps.frame_counter import FrameCounter
from gui.mods.sagtary_fps_ping.core.timers import Timers


class BattleLoop(object):
    # Runs from the start to the end of a battle or a replay, on callbacks of the game's clock: every frame counts the
    # frame and checks the clock; every UPDATE_INTERVAL reads the values and updates the texts and the lag lamp. The
    # graphs get a point every GRAPH_EVERY updates and are redrawn in the next frame, so one frame does not get both.
    # The graphs, the lag ticks, 1% low and the seconds are shown while the game's extended info key is held (Alt by
    # default, the same key that shows extra info on vehicle markers). The clock is updated in the first frame of each
    # second, by the computer's clock, so it keeps the real time at any replay speed.

    def __init__(self, game, view):
        self._game = game
        self._view = view
        self._timers = Timers(game)
        self._frames = FrameCounter(game)
        self._secondTicker = SecondTicker(game)
        self.running = False
        self._updates = 0
        # FPS and ping shown at every GRAPH_EVERY update, newest last: the graph points.
        self._fpsPoints = deque(maxlen=GRAPH_POINTS)
        self._pingPoints = deque(maxlen=GRAPH_POINTS)
        # Whether there was lag at any update since the last point, and the lag of each point.
        self._lagSincePoint = False
        self._lagPoints = deque(maxlen=GRAPH_POINTS)

    def start(self):
        # A battle or a replay begins (also again, as after a replay is rewound): everything from the beginning.
        log.event('mod', 'battle.start', restart=self.running)
        self._timers.cancelAll()
        self._frames.reset()
        self._secondTicker.reset()
        self._updates = 0
        for points in (self._fpsPoints, self._pingPoints, self._lagPoints):
            points.clear()
        self._lagSincePoint = False
        self.running = True
        self._view.setExtended(False)
        self._onFrame()
        self._update()

    def stop(self):
        # The battle ends (or a replay is rewound): the line shows "-" until the next start or until it is removed.
        log.event('mod', 'battle.stop', running=self.running, updates=self._updates)
        self._timers.cancelAll()
        self.running = False
        self._view.clear()

    def setExtended(self, extended):
        # The extended info key is pressed or let go; heard only in battle.
        if not self.running:
            log.event('mod', 'key.ignored', extended=extended)
            return
        if extended == self._view.extended:
            return
        log.event('mod', 'mode', extended=extended)
        self._view.setExtended(extended)
        if extended:
            self._timers.later('graphs', 0.0, self._drawGraphs)

    def _onFrame(self):
        self._frames.frame()
        localTime = self._secondTicker.check()
        if localTime is not None:
            self._view.setTime(localTime)
        self._timers.later('frame', 0.0, self._onFrame, log.FRAMES)

    def _update(self):
        # Only while the loop runs: the first update follows the first frame's callback in start(), and polls nothing
        # if the loop was stopped by then.
        if not self.running:
            log.event('mod', 'update.skipped')
            return
        fps = self._frames.fps()
        low = self._frames.low.fps()
        sample = self._game.sample()
        self._lagSincePoint = self._lagSincePoint or sample.lag
        newPoint = self._updates % GRAPH_EVERY == 0
        if newPoint:
            if fps is not None:
                self._fpsPoints.append(fps)
            if sample.ping is not None:
                self._pingPoints.append(sample.ping)
                self._lagPoints.append(self._lagSincePoint)
            self._lagSincePoint = False
        log.call('mod', 'update', n=self._updates, frames=self._frames.takeCount(), fps=fps, low=low,
                 ping=sample.ping, lag=sample.lag, replay=sample.replay, replayFps=sample.replayFps,
                 extended=self._view.extended)
        # A replay also shows the FPS of the battle as recorded in it. The FPS, its graph and 1% low are measured for
        # the playback.
        self._view.update(fps, low, sample.ping, sample.lag, sample.replay, sample.replayFps)
        if newPoint and self._view.extended:
            self._timers.later('graphs', 0.0, self._drawGraphs)
        self._updates += 1
        self._timers.later('update', UPDATE_INTERVAL, self._update)

    def _drawGraphs(self):
        log.call('mod', 'graphs', fps=len(self._fpsPoints), ping=len(self._pingPoints), lag=len(self._lagPoints))
        self._view.updateGraphs(self._fpsPoints, self._pingPoints, self._lagPoints)
