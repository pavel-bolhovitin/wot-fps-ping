# -*- coding: utf-8 -*-
"""The error handler of every call from the game into the mod.

The game calls the mod through patches of its methods, player events, event bus listeners, BigWorld callbacks; each of
them calls the mod through Boundary.call(). The core catches no errors: an error comes up to that call, and is handled
there, so it never reaches the game (a patched method of the game runs as without the mod; a callback chain or an
event's other handlers go on).

An error is logged, then:
- the mod recovers: the line is removed (the game's own panel shown again) and the battle's loop stops; it starts
  afresh with the next battle page and battle;
- after config.MAX_ERRORS errors in a game session, or if recovering fails, the mod is off until the game restarts:
  every later call does nothing.
"""
from gui.mods.sagtary_fps_ping import log


class Boundary(object):

    def __init__(self, maxErrors, recover, turnOff):
        # recover(): after an error, while there are fewer than maxErrors. turnOff(): once, when the mod goes off.
        self._maxErrors = maxErrors
        self._recover = recover
        self._turnOff = turnOff
        self.errors = 0
        self.isOn = True

    def call(self, name, func, *args):
        # func(*args) for the game, by the name of the game's call (for the logs); what it returns, None on an error
        # or when the mod is off.
        if not self.isOn:
            log.call('mod', 'off.skip', call=name)
            return None
        try:
            return func(*args)
        except Exception:
            self.errors += 1
            log.exception('%s failed (error %d of %d)', name, self.errors, self._maxErrors)
            if self.errors >= self._maxErrors:
                self.turnOff('errors')
            elif not self.attempt('recover', self._recover):
                self.turnOff('recover failed')
            return None

    def attempt(self, name, func, *args):
        # func(*args), an error logged and not raised: for the steps of undoing, each of which runs whatever the others
        # do. Whether it worked.
        try:
            func(*args)
            return True
        except Exception:
            log.exception('%s failed', name)
            return False

    def turnOff(self, reason):
        # The mod goes off: for good, also when the game shuts down (reason 'fini').
        if not self.isOn:
            return
        self.isOn = False
        log.event('mod', 'off', reason=reason, errors=self.errors)
        if reason != 'fini':
            log.error('the mod is off until the game restarts (%s)', reason)
        self.attempt('turn off', self._turnOff)
