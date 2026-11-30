# -*- coding: utf-8 -*-
"""The mod as the game sees it: what the WoT API layer calls when something happens in the game."""
from gui.mods.sagtary_fps_ping import log
from gui.mods.sagtary_fps_ping.core.battle import BattleLoop
from gui.mods.sagtary_fps_ping.core.features.clock import readTimeFormats
from gui.mods.sagtary_fps_ping.core.line_view import LineView


class App(object):
    # Made once, when the game starts the mod. game: core/ports.py, Game. Each method is one thing that happens in the
    # game; the API layer calls them in the order the game does, any number of times, also in an order that makes no
    # sense (twice, or one without the other): each one is safe in any state. Errors are not caught here: an error out
    # of a method comes up to the API layer (wot_api/boundary.py), which calls reset().

    def __init__(self, game):
        self._game = game
        self._view = LineView()
        self._battle = BattleLoop(game, self._view)

    @property
    def view(self):
        return self._view

    @property
    def battle(self):
        return self._battle

    def onPanelCreated(self, page):
        # The game made its FPS/ping panel on a new battle page (core/ports.py, Page): the line goes there. The API
        # layer first removes the line from a page before it, if it is still there (removeLine).
        self._view.attach(page, readTimeFormats(self._game.timeFormatSettings()))

    def onPanelDisposed(self, page):
        # The game is about to dispose the panel of a battle page: the line on it is removed (LineView.remove).
        self._view.remove(page)

    def onBattleStart(self):
        # The player's vehicle is ready: a battle or a replay begins, also again after a replay is rewound.
        self._battle.start()

    def onBattleEnd(self):
        # The player leaves the battle or the replay, or a replay is rewound.
        self._battle.stop()

    def onExtendedInfo(self, isDown):
        # The game's extended info key (Alt) is pressed or let go.
        self._battle.setExtended(isDown)

    def removeLine(self):
        # The line is removed, the game's own panel shown again; nothing if there is no line. If the page's Flash
        # fails here, the view has let go of it all the same (see LineView.detach): the mod can go on.
        self._view.detach()

    def stopBattle(self):
        self._battle.stop()

    def reset(self):
        # After an error: the line is removed and the battle's loop stops; the mod goes on with the next battle page
        # and battle. The loop stops also when removing the line fails. (The API layer runs the two steps itself, to
        # tell their failures apart: wot_api/hooks.py.)
        log.event('mod', 'reset')
        try:
            self.removeLine()
        finally:
            self.stopBattle()

    def shutdown(self):
        # The mod stops for good: when the game shuts down, or after too many errors.
        log.event('mod', 'shutdown')
        try:
            self.removeLine()
        finally:
            self.stopBattle()
