# -*- coding: utf-8 -*-
"""What the core needs from the outside: the game, the computer's clocks and settings, the battle page.

The core never imports the game's modules. It gets a Game and Pages from the WoT API layer (wot_api/game.py), or, in
the tests, from a simulated game; both implement these classes. The calls the other way, from the game into the core,
are the methods of core.app.App.
"""
from collections import namedtuple

# The values of one update, read from the game together:
# - ping: ms as the game's own panel shows it; None while there is none yet (connecting, loading);
# - lag: whether the server's updates do not come now (the game panel's lag lamp);
# - replay: whether a replay plays; then ping and lag are the ones recorded in it;
# - replayFps: the FPS recorded in the replay (the game panel's counter when the battle was played); None if none.
Sample = namedtuple('Sample', 'ping lag replay replayFps')


class Game(object):
    # The game and the computer, as the core sees them.

    def callLater(self, name, delay, func, traceLevel):
        # func() after delay seconds (0: in the next frame); a handle for cancelCallback(). name and traceLevel: for
        # the trace only. Errors out of func are the API layer's (see wot_api/boundary.py).
        raise NotImplementedError

    def cancelCallback(self, handle):
        raise NotImplementedError

    def sample(self):
        # The values of an update now: a Sample.
        raise NotImplementedError

    def frameClock(self):
        # Seconds of the clock frames are timed by, fine-grained: time.clock().
        raise NotImplementedError

    def exactClock(self):
        # Seconds of the game's own clock, in 1 ms steps: the frame clock's stand-in where it is not wall time.
        raise NotImplementedError

    def wallClock(self):
        # Seconds of the computer's clock, time.time(): the real time at any replay speed.
        raise NotImplementedError

    def localTime(self, seconds):
        # A wall clock time as the computer's local time, a time.struct_time.
        raise NotImplementedError

    def timeFormatSettings(self):
        # The user's Windows time settings: {name: value} of those that exist of 'sShortTime', 'sTimeFormat',
        # 's1159', 's2359'; {} if they cannot be read.
        raise NotImplementedError


class Page(object):
    # The game's own FPS/ping panel on one battle page, where the line goes. Two Pages of one panel are equal.

    # A number that tells pages apart in the trace.
    id = None

    @property
    def factory(self):
        # The game's Flash class factory: getObject(class name) gives a new Flash object. Valid only while the game
        # creates the panel (Game calls App.onPanelCreated then).
        raise NotImplementedError

    def addLayer(self, sprite):
        # Puts a Flash display object on the page, over the game's panel.
        raise NotImplementedError

    def removeLayer(self, sprite):
        # Takes a Flash display object put by addLayer off the page; nothing if it is not on it.
        raise NotImplementedError

    def setGamePanelVisible(self, visible):
        raise NotImplementedError
