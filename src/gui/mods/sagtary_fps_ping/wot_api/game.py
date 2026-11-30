# -*- coding: utf-8 -*-
"""The core's ports over the game: WotGame (values, callbacks, clocks) and WotPage (the battle page's panel).

Every call into the game is traced: "out <API> ..." with what it gave.
"""
import time

import BattleReplay
import BigWorld

from gui.mods.sagtary_fps_ping import log
from gui.mods.sagtary_fps_ping.core.ports import Game, Page, Sample
from gui.mods.sagtary_fps_ping.wot_api import system

# BigWorld.statPing() gives this while there is no ping yet (connecting, loading the battle).
PING_NONE = 999.0


class WotGame(Game):

    def __init__(self, boundary):
        self._boundary = boundary

    def callLater(self, name, delay, func, traceLevel=log.CALLS):
        # BigWorld.callback; func runs through the boundary, the trace line too.
        def run():
            log.write(traceLevel, 'in', 'BigWorld.callback', name=name, id=handle)
            func()

        def fired():
            self._boundary.call(name, run)
        handle = BigWorld.callback(delay, fired)
        log.write(traceLevel, 'out', 'BigWorld.callback', name=name, delay=delay, id=handle)
        return handle

    def cancelCallback(self, handle):
        log.call('out', 'BigWorld.cancelCallback', id=handle)
        BigWorld.cancelCallback(handle)

    def sample(self):
        # As the game's own panel (debug_ctrl.DebugController): while a replay plays there is no connection
        # (statPing() stays at PING_NONE), so the ping and the lag recorded in the replay.
        replayCtrl = BattleReplay.g_replayCtrl
        playing = bool(replayCtrl is not None and replayCtrl.isPlaying)
        log.call('out', 'BattleReplay.g_replayCtrl.isPlaying', value=playing, ctrl=replayCtrl is not None)
        if playing:
            ping, lag, fps = replayCtrl.ping, replayCtrl.isLaggingNow, replayCtrl.fps
            log.call('out', 'BattleReplay.g_replayCtrl', ping=ping, isLaggingNow=lag, fps=fps)
        else:
            ping = BigWorld.statPing()
            log.call('out', 'BigWorld.statPing', value=ping)
            lag = BigWorld.statLagDetected()
            log.call('out', 'BigWorld.statLagDetected', value=lag)
            fps = None
        return Sample(ping=ping if ping is not None and ping != PING_NONE else None,
                      lag=bool(lag),
                      replay=playing,
                      replayFps=fps if fps is not None and fps > 0 else None)

    def frameClock(self):
        return time.clock()

    def exactClock(self):
        return BigWorld.timeExact()

    def wallClock(self):
        return time.time()

    def localTime(self, seconds):
        return time.localtime(seconds)

    def timeFormatSettings(self):
        return system.readTimeSettings()

    def gameTime(self):
        # BigWorld.time(): for the trace only.
        return BigWorld.time()


class WotPage(Page):
    # The game's DebugPanel of one battle page. The panel's Flash object is read only when it is used: when the panel
    # is disposed it may not be valid any more.

    def __init__(self, panel):
        self._panel = panel
        self.id = id(panel)

    def __eq__(self, other):
        return isinstance(other, WotPage) and other._panel is self._panel

    def __ne__(self, other):
        return not self == other

    def __hash__(self):
        return self.id

    @property
    def factory(self):
        return self._panel.flashObject.root.utils.classFactory

    def addLayer(self, sprite):
        log.event('out', 'DebugPanel.flashObject.parent.addChild', page=self.id)
        self._panel.flashObject.parent.addChild(sprite)

    def removeLayer(self, sprite):
        parent = sprite.parent
        log.event('out', 'DebugPanel.flashObject.parent.removeChild', page=self.id, onPage=parent is not None)
        if parent is not None:
            parent.removeChild(sprite)

    def setGamePanelVisible(self, visible):
        log.event('out', 'DebugPanel.flashObject.visible', page=self.id, value=visible)
        self._panel.flashObject.visible = visible
