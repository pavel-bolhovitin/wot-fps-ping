# -*- coding: utf-8 -*-
"""Named callbacks of the game's clock, cancelled together."""
from gui.mods.sagtary_fps_ping import log


class Timers(object):
    # Callbacks through the Game by name: at most one of a name waits at a time. cancelAll() cancels all that wait. A
    # callback that comes all the same after it was cancelled (the cancelling failed) does nothing, also when a newer
    # one of its name waits.

    def __init__(self, game):
        self._game = game
        # {name: handle} of the callbacks that wait.
        self._waiting = {}

    def later(self, name, delay, func, traceLevel=log.CALLS):
        # func() after delay seconds (0: in the next frame), unless a callback of this name waits already.
        if name in self._waiting:
            return

        def fired():
            if self._waiting.get(name) != handle:
                log.event('mod', 'timer.stale', name=name, handle=handle)
                return
            del self._waiting[name]
            func()
        handle = self._game.callLater(name, delay, fired, traceLevel)
        self._waiting[name] = handle

    def cancelAll(self):
        # The state is clean first: if a cancelling fails, its callback comes and finds no wait of its own.
        waiting, self._waiting = self._waiting, {}
        for name in sorted(waiting):
            self._game.cancelCallback(waiting[name])

    def waiting(self):
        # Names of the callbacks that wait, sorted.
        return sorted(self._waiting)
