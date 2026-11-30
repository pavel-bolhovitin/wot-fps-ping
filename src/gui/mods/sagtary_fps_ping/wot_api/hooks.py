# -*- coding: utf-8 -*-
"""What connects the mod to the game, and the way of every call from the game into the mod.

Hooks makes the App when the game starts the mod (init) and connects it to the game:
- DebugPanel, the game's own FPS/ping panel of the battle page: the line is attached when the game creates the panel
  (after its _populate), and removed when the game disposes it (before its _dispose, while the mod still holds the
  panel and its Flash is there) or when the next panel comes while it is still there. One line on the screen.
- g_playerEvents.onAvatarReady / onAvatarBecomeNonPlayer: a battle or a replay begins / ends.
- GameEvent.SHOW_EXTENDED_INFO on the event bus, in battle only: the extended info key (Alt).
- Other player events, only traced (TRACE_LEVEL events and up): to see in what order the game calls them.
Each call goes into the App through the Boundary, and is traced: "in <the game's call> ...". When the mod goes off,
all of it is undone but the patches (the game's method then runs as without the mod): putting the game's method back
would also drop the patches other mods made on top of this one.
"""
import os
from functools import partial

from gui.Scaleform.daapi.view.battle.shared.debug_panel import DebugPanel
from gui.shared import EVENT_BUS_SCOPE, g_eventBus
from gui.shared.events import GameEvent
from PlayerEvents import g_playerEvents

from gui.mods.sagtary_fps_ping import config, log
from gui.mods.sagtary_fps_ping.wot_api.boundary import Boundary
from gui.mods.sagtary_fps_ping.wot_api.game import WotGame, WotPage

# Player events that are only traced. One the game does not have is left out.
OBSERVED_EVENTS = ('onAccountBecomePlayer', 'onAccountBecomeNonPlayer', 'onAccountShowGUI', 'onAvatarBecomePlayer',
                   'onArenaCreated', 'onDisconnected')


class Hooks(object):

    def __init__(self, makeApp, version):
        # makeApp(game): the App (core/app.py), made in init().
        self._makeApp = makeApp
        self._version = version
        self._boundary = Boundary(config.MAX_ERRORS, self._recover, self._disconnect)
        self._game = WotGame(self._boundary)
        self._app = None
        self._initDone = False
        self._connected = False
        # (name, event, handler) of each player event subscribed to.
        self._subscribed = []
        self._keyListener = partial(self._boundary.call, 'GameEvent.SHOW_EXTENDED_INFO', self._onKey)
        self._keyListening = False

    @property
    def app(self):
        return self._app

    @property
    def boundary(self):
        return self._boundary

    def init(self):
        # gui.mods calls the entry module's init() once all mods are imported. A failure turns the mod off: an error
        # out of init() would stop the init() of the mods after this one. Once only: a second call does nothing.
        if self._initDone:
            log.event('in', 'init', again=True)
            return
        self._initDone = True
        self._boundary.attempt('trace', self._startTrace)
        log.event('in', 'init', version=self._version)
        self._boundary.call('init', self._connect)
        if not self._connected:
            self._boundary.turnOff('init failed')
            return
        log.info('init v%s', self._version)

    def fini(self):
        # gui.mods calls the entry module's fini() when the game shuts down.
        log.event('in', 'fini')
        self._boundary.turnOff('fini')
        log.stop()

    def _startTrace(self):
        if config.TRACE_LEVEL <= log.OFF:
            return
        directory = os.path.abspath(os.path.join(os.getcwd(), config.TRACE_DIR))
        log.startFiles(directory, config.TRACE_BATTLES, self._game.frameClock, self._game.gameTime,
                       config.TRACE_LEVEL, 'sagtary.fps_ping %s' % self._version)
        log.info('trace: %s, a file a battle', directory)

    def _connect(self):
        self._app = self._makeApp(self._game)
        self._patch('_populate', after=self._onPanelPopulate)
        self._patch('_dispose', before=self._onPanelDispose)
        self._subscribe('onAvatarReady', self._onAvatarReady)
        self._subscribe('onAvatarBecomeNonPlayer', self._onAvatarBecomeNonPlayer)
        if log.level >= log.EVENTS:
            for name in OBSERVED_EVENTS:
                self._subscribe(name, partial(self._observe, name), required=False)
        self._connected = True

    def _recover(self):
        # After an error. Removing the line may fail when the page's Flash is gone: the view has let go of it all the
        # same, so that is logged and the mod goes on. Stopping the battle's loop must work, else the mod goes off.
        if self._app is None:
            return
        log.event('mod', 'reset')
        self._boundary.attempt('removing the line', self._app.removeLine)
        self._app.stopBattle()

    def _disconnect(self):
        # Each step on its own: one that fails does not keep the others from running.
        self._boundary.attempt('remove key listener', self._listenKey, False)
        subscribed, self._subscribed = self._subscribed, []
        for name, event, handler in subscribed:
            self._boundary.attempt('unsubscribe ' + name, self._unsubscribe, name, event, handler)
        if self._app is not None:
            self._boundary.attempt('shutdown', self._app.shutdown)

    # Connecting.

    def _patch(self, name, after=None, before=None):
        # after(panel) after the game's own DebugPanel.<name> has run on panel, or before(panel) before it runs. The
        # game's method always runs, once, outside the boundary: its own errors reach the game as without the mod.
        original = getattr(DebugPanel, name)
        call = partial(self._boundary.call, 'DebugPanel.' + name)
        if after is not None:
            def patched(panel, *args, **kwargs):
                result = original(panel, *args, **kwargs)
                call(after, panel)
                return result
        else:
            def patched(panel, *args, **kwargs):
                call(before, panel)
                return original(panel, *args, **kwargs)
        patched.__name__ = name
        setattr(DebugPanel, name, patched)
        log.event('out', 'patch', method='DebugPanel.' + name)

    def _subscribe(self, name, handler, required=True):
        event = getattr(g_playerEvents, name, None)
        if event is None:
            if required:
                raise AttributeError('g_playerEvents has no ' + name)
            log.event('mod', 'observe.missing', event=name)
            return
        guarded = partial(self._boundary.call, 'g_playerEvents.' + name, handler)
        event += guarded
        self._subscribed.append((name, event, guarded))
        log.event('out', 'subscribe', event='g_playerEvents.' + name)

    @staticmethod
    def _unsubscribe(name, event, handler):
        event -= handler
        log.event('out', 'unsubscribe', event='g_playerEvents.' + name)

    def _listenKey(self, listen):
        # The key listener is on the event bus's battle scope, while a battle runs.
        if listen == self._keyListening:
            return
        if listen:
            g_eventBus.addListener(GameEvent.SHOW_EXTENDED_INFO, self._keyListener, scope=EVENT_BUS_SCOPE.BATTLE)
        else:
            g_eventBus.removeListener(GameEvent.SHOW_EXTENDED_INFO, self._keyListener, scope=EVENT_BUS_SCOPE.BATTLE)
        self._keyListening = listen
        log.event('out', 'g_eventBus.addListener' if listen else 'g_eventBus.removeListener',
                  event='GameEvent.SHOW_EXTENDED_INFO')

    # The game's calls.

    def _onPanelPopulate(self, panel):
        # A new battle page: a new trace file, which begins with the mod's state, for a play back of the file alone.
        page = WotPage(panel)
        log.newFile(log.BATTLE)
        app = self._app
        log.event('mod', 'state', battle=app.battle.running, extended=app.view.extended, attached=app.view.attached,
                  errors=self._boundary.errors, keyListener=self._keyListening)
        log.event('in', 'DebugPanel._populate', page=page.id)
        # The line still on a page before this one (its panel not disposed yet) goes first: one line on the screen.
        # Removing it fails only when that page's Flash is gone, and the line with it: logged, not an error of the mod.
        self._boundary.attempt('removing the line of the page before', app.removeLine)
        app.onPanelCreated(page)

    def _onPanelDispose(self, panel):
        # Before the game's _dispose: the line is removed while the panel and its Flash are still there. As above, a
        # failure here means the page's Flash is gone, and the line with it: logged, not an error of the mod.
        page = WotPage(panel)
        log.event('in', 'DebugPanel._dispose', page=page.id)
        self._boundary.attempt('removing the line', self._app.onPanelDisposed, page)

    def _onAvatarReady(self, *args):
        log.event('in', 'g_playerEvents.onAvatarReady', args=len(args))
        self._listenKey(True)
        self._app.onBattleStart()

    def _onAvatarBecomeNonPlayer(self, *args):
        log.event('in', 'g_playerEvents.onAvatarBecomeNonPlayer', args=len(args))
        self._listenKey(False)
        self._app.onBattleEnd()

    def _onKey(self, event):
        isDown = bool(event.ctx.get('isDown'))
        log.event('in', 'GameEvent.SHOW_EXTENDED_INFO', isDown=isDown)
        self._app.onExtendedInfo(isDown)

    @staticmethod
    def _observe(name, *args):
        log.event('in', 'g_playerEvents.' + name, args=len(args))
