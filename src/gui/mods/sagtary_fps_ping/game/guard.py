# -*- coding: utf-8 -*-
"""The mod's only way into the game, and its one error handler.

Everything the mod connects to the game goes through the Guard: patches of the game's methods, player events, event
bus listeners, BigWorld callbacks. Each of them calls the mod through the guard, and each one, when connected,
leaves how to undo it in a Scope. The rest of the mod catches no errors and keeps no callback IDs or on/off flags.

The first error turns the mod off until the game restarts: it is logged, every scope is closed (the view is removed,
so the game shows its own panel), and every later call through the guard does nothing. build.py refuses code that
connects to the game outside this module.
"""
import logging
from functools import partial

import BigWorld
from gui.shared import g_eventBus

_logger = logging.getLogger('sagtary.fps_ping')


class Scope(object):
    # What a part of the mod connected to the game, with how to undo each: undone by close(), the last first. A scope
    # can be filled and closed again any number of times (a battle's scope: once per battle). Every scope is closed
    # when the mod turns off; after that nothing connects any more: the code that runs on after an error (as the rest
    # of a start whose first close failed) connects nothing.

    def __init__(self, guard):
        self._guard = guard
        # Functions that undo what was connected, in the order of connecting.
        self._undo = []
        # {name: callback ID} of the callbacks that wait.
        self._callbacks = {}

    def subscribe(self, event, handler):
        # handler, through the guard, on every call of event (a game Event, such as g_playerEvents.onAvatarReady).
        if not self._guard.isOn:
            return
        handler = self._guard.wrap(handler)
        event += handler
        self._undo.append(partial(event.__isub__, handler))

    def listen(self, eventType, handler, busScope):
        # handler, through the guard, on every eventType event of g_eventBus in busScope.
        if not self._guard.isOn:
            return
        handler = self._guard.wrap(handler)
        g_eventBus.addListener(eventType, handler, scope=busScope)
        self._undo.append(partial(g_eventBus.removeListener, eventType, handler, scope=busScope))

    def later(self, name, delay, func):
        # func, through the guard, after delay seconds (0: in the next frame), unless a callback of this name waits
        # already. Cancelled by close() if it has not come yet; one that comes all the same (its cancelling failed)
        # does nothing, also when a newer one of the name waits.
        if not self._guard.isOn or name in self._callbacks:
            return
        guarded = self._guard.wrap(func)

        def run():
            if self._callbacks.get(name) != callbackID:
                return
            del self._callbacks[name]
            guarded()
        callbackID = BigWorld.callback(delay, run)
        self._callbacks[name] = callbackID

    def onClose(self, func):
        # func when the scope is closed: an undo of the mod's own, such as removing the view.
        if self._guard.isOn:
            self._undo.append(func)

    def scope(self):
        # A scope inside this one, closed with it.
        child = Scope(self._guard)
        self._undo.append(child.close)
        return child

    def close(self):
        # Undoes everything, each step on its own, the waiting callbacks first. A step that fails is logged and turns
        # the mod off once all steps have run.
        callbacks, self._callbacks = self._callbacks, {}
        undo, self._undo = self._undo, []
        failed = False
        for step in [partial(BigWorld.cancelCallback, callbackID) for callbackID in callbacks.values()] + undo[::-1]:
            try:
                step()
            except Exception:
                _logger.exception('undo failed: the mod is off until the game restarts')
                failed = True
        if failed:
            self._guard.turnOff()


class Guard(Scope):
    # The mod's root scope and its one switch. Only what the game calls is guarded; the mod's code calls itself
    # directly, so an error always comes up to the call the game made, and is handled there.

    def __init__(self):
        super(Guard, self).__init__(self)
        self._isOn = True

    @property
    def isOn(self):
        return self._isOn

    def call(self, func, *args, **kwargs):
        if not self._isOn:
            return None
        try:
            return func(*args, **kwargs)
        except Exception:
            _logger.exception('%s failed: the mod is off until the game restarts', getattr(func, '__name__', func))
            self.turnOff()
            return None

    def wrap(self, func):
        # func through the guard, for the game to call.
        def guarded(*args, **kwargs):
            return self.call(func, *args, **kwargs)
        guarded.__name__ = getattr(func, '__name__', 'guarded')
        return guarded

    def patchAfter(self, cls, name, after):
        # after(obj), through the guard, after the game's own method cls.name has run on obj.
        original = getattr(cls, name)
        after = self.wrap(after)

        def patched(obj, *args, **kwargs):
            result = original(obj, *args, **kwargs)
            after(obj)
            return result
        self._patch(cls, name, patched)

    def patchBefore(self, cls, name, before):
        # before(obj), through the guard, before the game's own method cls.name runs on obj.
        original = getattr(cls, name)
        before = self.wrap(before)

        def patched(obj, *args, **kwargs):
            before(obj)
            return original(obj, *args, **kwargs)
        self._patch(cls, name, patched)

    @staticmethod
    def _patch(cls, name, patched):
        # The game's method always runs, once, outside the guard: its own errors reach the game as without the mod.
        # A patch is not undone when the mod turns off (the guarded part then does nothing): putting the game's method
        # back would also drop the patches other mods made on top of this one.
        patched.__name__ = name
        setattr(cls, name, patched)

    def turnOff(self):
        # On the first error, and when the client shuts down (fini).
        if not self._isOn:
            return
        self._isOn = False
        self.close()
