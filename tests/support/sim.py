# -*- coding: utf-8 -*-
"""Simulated time and the game's callbacks; the core's ports over them, for the small tests.

Sim: the clocks move only when a test runs frames. BigWorld.callback(delay, func) as the game's: func runs in the
first frame after the one it was asked in, once the game time reached its due time; the game time runs at the replay
speed. An error out of a callback reaches the game: it is kept in Sim.errors (a test then fails).
"""
import time
import traceback
from collections import defaultdict

from tests import support  # noqa: F401  (the mod's package importable)
from gui.mods.sagtary_fps_ping.core.ports import Game, Page, Sample
from tests.support.fake_flash import PageFlash

# 2026-01-01 00:00:00 UTC: the wall clock's start, so local times (UTC in the tests) are known.
WALL_START = 1767225600.0


class Sim(object):

    def __init__(self):
        self.wall = WALL_START
        # time.clock(): its own start; runs at frameClockRate of the wall clock (a CPU time clock runs slower).
        self.frameClock = 1000.0
        self.frameClockRate = 1.0
        # BigWorld.time(): runs at speed of the wall clock (replay speed; 0 when paused).
        self.gameTime = 0.0
        self.speed = 1.0
        self.frameNo = 0
        # {id: (due game time, frame asked in, func)}
        self._callbacks = {}
        self._nextId = 0
        # Faults: cancelCallback() does nothing (the callback still comes).
        self.cancelIgnored = False
        self.errors = []
        # Functions run after every frame (the tests' checks).
        self.afterFrame = []
        self.calls = defaultdict(int)

    def exactClock(self):
        # BigWorld.timeExact(): the wall clock in 1 ms steps.
        return int((self.wall - WALL_START) * 1000) / 1000.0

    def callback(self, delay, func):
        self.calls['callback'] += 1
        self._nextId += 1
        self._callbacks[self._nextId] = (self.gameTime + delay, self.frameNo, func)
        return self._nextId

    def cancelCallback(self, callbackID):
        self.calls['cancelCallback'] += 1
        if not self.cancelIgnored:
            self._callbacks.pop(callbackID, None)

    def pending(self):
        return len(self._callbacks)

    def frame(self, frameTime):
        self.frameNo += 1
        self.wall += frameTime
        self.frameClock += frameTime * self.frameClockRate
        self.gameTime += frameTime * self.speed
        due = sorted((dueTime, callbackID) for callbackID, (dueTime, asked, func) in self._callbacks.items()
                     if dueTime <= self.gameTime + 1e-9 and asked < self.frameNo)
        for _, callbackID in due:
            entry = self._callbacks.pop(callbackID, None)
            if entry is None:
                continue
            try:
                entry[2]()
            except Exception:
                self.errors.append(traceback.format_exc())
        for check in self.afterFrame:
            check()

    def run(self, seconds, fps):
        for _ in range(int(round(seconds * fps))):
            self.frame(1.0 / fps)


class FakeGame(Game):
    # core/ports.py Game over a Sim: values set by the test.

    def __init__(self, sim=None):
        self.sim = sim or Sim()
        self.values = Sample(ping=45.0, lag=False, replay=False, replayFps=None)
        self.settings = {'sShortTime': u'HH:mm', 'sTimeFormat': u'HH:mm:ss', 's1159': u'AM', 's2359': u'PM'}
        self.calls = defaultdict(int)

    def callLater(self, name, delay, func, traceLevel=None):
        self.calls['callLater.' + name] += 1
        return self.sim.callback(delay, func)

    def cancelCallback(self, handle):
        self.calls['cancelCallback'] += 1
        self.sim.cancelCallback(handle)

    def sample(self):
        self.calls['sample'] += 1
        return self.values

    def frameClock(self):
        return self.sim.frameClock

    def exactClock(self):
        return self.sim.exactClock()

    def wallClock(self):
        return self.sim.wall

    def localTime(self, seconds):
        return time.gmtime(seconds)

    def timeFormatSettings(self):
        return dict(self.settings)


class FakePage(Page):
    # core/ports.py Page over a PageFlash.

    _count = 0

    def __init__(self, name=None):
        FakePage._count += 1
        self.id = FakePage._count
        self.flash = PageFlash(name or 'page %d' % self.id)

    def __eq__(self, other):
        return other is self

    def __ne__(self, other):
        return other is not self

    def __hash__(self):
        return self.id

    @property
    def factory(self):
        return self.flash.factory

    def addLayer(self, sprite):
        self.flash.root.addChild(sprite)

    def removeLayer(self, sprite):
        if sprite.parent is not None:
            sprite.parent.removeChild(sprite)

    def setGamePanelVisible(self, visible):
        self.flash.panel.visible = visible

    def create(self, app):
        # The game creates the panel: the factory works only now.
        self.flash.stage.populating = True
        try:
            app.onPanelCreated(self)
        finally:
            self.flash.stage.populating = False

    def destroy(self, app):
        # The game disposes the panel, then the page's Flash is gone.
        app.onPanelDisposed(self)
        self.flash.stage.invalidate()
