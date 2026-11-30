# -*- coding: utf-8 -*-
"""A simulated WoT client: the game's modules the mod imports, over a Sim, and the mod loaded as the game loads it.

The modules (made for each FakeWot, put in sys.modules by install()):
- BigWorld: callback, cancelCallback, statPing, statLagDetected, time, timeExact;
- BattleReplay: g_replayCtrl (isPlaying, ping, isLaggingNow, fps);
- PlayerEvents: g_playerEvents, its events like the game's Event (+=, -=; a handler's error is logged by the game,
  here kept in errors, and the other handlers still run);
- gui.shared: g_eventBus (addListener, removeListener, handleEvent by scope), EVENT_BUS_SCOPE; gui.shared.events:
  GameEvent;
- gui.Scaleform.daapi.view.battle.shared.debug_panel: DebugPanel, the game's panel, with _populate and _dispose;
- _winreg: the user's time settings (registry).
The mod's time module (wot_api/game.py) is the Sim's. Every call of a game API is counted: FakeWot.calls[name].

Faults a test can turn on: FakeWot.faults, a set of names (see _fault()).
"""
import os
import sys
import tempfile
import time
import types
from collections import OrderedDict, defaultdict

from tests import support  # noqa: F401  (the mod's package importable)
from tests.support.fake_flash import PageFlash
from tests.support.sim import Sim

ENTRY = 'gui.mods.mod_sagtary_fps_ping'
PACKAGE = 'gui.mods.sagtary_fps_ping'
SHOW_EXTENDED_INFO = 'game/showExtendedInfo'
PLAYER_EVENTS = ('onAccountBecomePlayer', 'onAccountBecomeNonPlayer', 'onAccountShowGUI', 'onAvatarBecomePlayer',
                 'onAvatarReady', 'onAvatarBecomeNonPlayer', 'onArenaCreated', 'onDisconnected')
_GAME_MODULES = ('BigWorld', 'BattleReplay', 'PlayerEvents', 'gui.shared', 'gui.shared.events', 'gui.Scaleform',
                 'gui.Scaleform.daapi', 'gui.Scaleform.daapi.view', 'gui.Scaleform.daapi.view.battle',
                 'gui.Scaleform.daapi.view.battle.shared', 'gui.Scaleform.daapi.view.battle.shared.debug_panel',
                 '_winreg')


class GameError(Exception):
    # An error the simulated game raises on a fault.
    pass


class Event(object):
    # The game's Event.Event.

    def __init__(self, wot, name):
        self._wot = wot
        self.name = name
        self.handlers = []

    def __iadd__(self, handler):
        self._wot.calls['g_playerEvents.%s.+=' % self.name] += 1
        if handler not in self.handlers:
            self.handlers.append(handler)
        return self

    def __isub__(self, handler):
        self._wot.calls['g_playerEvents.%s.-=' % self.name] += 1
        if handler in self.handlers:
            self.handlers.remove(handler)
        return self

    def __call__(self, *args):
        for handler in list(self.handlers):
            self._wot.guardGame('g_playerEvents.' + self.name, handler, *args)


class PlayerEvents(object):

    def __init__(self, wot):
        for name in PLAYER_EVENTS:
            setattr(self, name, Event(wot, name))


class EventBus(object):
    # gui.shared.g_eventBus.

    def __init__(self, wot):
        self._wot = wot
        # [(event type, handler, scope)]
        self.listeners = []

    def addListener(self, eventType, handler, scope='default'):
        self._wot.calls['g_eventBus.addListener'] += 1
        self.listeners.append((eventType, handler, scope))

    def removeListener(self, eventType, handler, scope='default'):
        self._wot.calls['g_eventBus.removeListener'] += 1
        if (eventType, handler, scope) in self.listeners:
            self.listeners.remove((eventType, handler, scope))

    def handleEvent(self, event, scope='default'):
        for eventType, handler, listenerScope in list(self.listeners):
            if eventType == event.eventType and listenerScope == scope:
                self._wot.guardGame('g_eventBus.' + eventType, handler, event)


class GameEvent(object):
    SHOW_EXTENDED_INFO = SHOW_EXTENDED_INFO

    def __init__(self, eventType, ctx=None):
        self.eventType = eventType
        self.ctx = ctx if ctx is not None else {}


class EventBusScope(object):
    DEFAULT = 'default'
    BATTLE = 'battle'


class ReplayCtrl(object):
    # BattleReplay.g_replayCtrl: always there; isPlaying while a replay plays.

    def __init__(self, wot):
        self._wot = wot
        self.playing = False
        self.recordedPing = 60.0
        self.recordedLag = False
        self.recordedFps = 144

    @property
    def isPlaying(self):
        self._wot.count('g_replayCtrl.isPlaying')
        return self.playing

    @property
    def ping(self):
        self._wot.count('g_replayCtrl.ping')
        return self.recordedPing

    @property
    def isLaggingNow(self):
        self._wot.count('g_replayCtrl.isLaggingNow')
        return self.recordedLag

    @property
    def fps(self):
        self._wot.count('g_replayCtrl.fps')
        return self.recordedFps


def _makeDebugPanel(wot):
    # The game's DebugPanel class, made for each FakeWot (the mod patches it).

    class DebugPanel(object):

        def __init__(self, flash):
            self.flashObject = flash.panel
            self.populated = 0
            self.disposed = 0

        def _populate(self):
            self.populated += 1

        def _dispose(self):
            self.disposed += 1

    return DebugPanel


class WotPage(object):
    # A battle page of the simulated game: its Flash and its DebugPanel.

    def __init__(self, wot, key):
        self.key = key
        self.flash = PageFlash('page %s' % key)
        self.panel = wot.DebugPanel(self.flash)
        self.open = False


class FakeWot(object):

    def __init__(self, fps=120.0):
        self.sim = Sim()
        self.fps = fps
        # Values of BigWorld.statPing() and statLagDetected().
        self.ping = 45.0
        self.lag = False
        self.replay = ReplayCtrl(self)
        # The user's registry time settings; None: the registry cannot be read.
        self.registry = {'sShortTime': u'HH:mm', 'sTimeFormat': u'HH:mm:ss', 's1159': u'AM', 's2359': u'PM'}
        self.playerEvents = PlayerEvents(self)
        self.eventBus = EventBus(self)
        self.DebugPanel = _makeDebugPanel(self)
        # {key: WotPage}, in the order made; every page made, also one made again under its key.
        self.pages = OrderedDict()
        self.allPages = []
        self.calls = self.sim.calls
        # Errors that reached the game: out of callbacks (BigWorld logs them), event handlers (Event logs them).
        self.errors = self.sim.errors
        self.faults = set()
        self.mod = None
        self.traceDir = None
        self._saved = {}
        self._savedConfig = None

    # The game's modules.

    def install(self):
        modules = self._makeModules()
        for name, module in modules.items():
            self._saved[name] = sys.modules.get(name)
            sys.modules[name] = module
        sys.modules['gui'].shared = modules['gui.shared']
        sys.modules['gui'].Scaleform = modules['gui.Scaleform']

    def uninstall(self):
        for name, module in self._saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
        self._saved = {}
        _purgeMod()

    def _makeModules(self):
        modules = {}

        def module(name, **attributes):
            made = types.ModuleType(name)
            made.__dict__.update(attributes)
            made.__path__ = []
            modules[name] = made
            return made

        sim = self.sim
        module('BigWorld', callback=self._callback, cancelCallback=self._cancelCallback, statPing=self._statPing,
               statLagDetected=self._statLagDetected, time=lambda: sim.gameTime, timeExact=self._timeExact)
        module('BattleReplay', g_replayCtrl=self.replay)
        module('PlayerEvents', g_playerEvents=self.playerEvents)
        events = module('gui.shared.events', GameEvent=GameEvent)
        module('gui.shared', g_eventBus=self.eventBus, EVENT_BUS_SCOPE=EventBusScope, events=events)
        module('gui.Scaleform')
        module('gui.Scaleform.daapi')
        module('gui.Scaleform.daapi.view')
        module('gui.Scaleform.daapi.view.battle')
        module('gui.Scaleform.daapi.view.battle.shared')
        module('gui.Scaleform.daapi.view.battle.shared.debug_panel', DebugPanel=self.DebugPanel)
        module('_winreg', HKEY_CURRENT_USER='HKCU', OpenKey=self._openKey, QueryValueEx=self._queryValue,
               CloseKey=lambda key: None)
        return modules

    def _fault(self, name):
        # Faults: 'statPing', 'statLagDetected', 'replay', 'callback', 'timeExact', 'registry': the API raises.
        if name in self.faults:
            raise GameError('simulated failure of ' + name)

    def count(self, name):
        self.calls[name] += 1

    def _callback(self, delay, func):
        self.count('BigWorld.callback')
        self._fault('callback')
        return self.sim.callback(delay, func)

    def _cancelCallback(self, callbackID):
        self.count('BigWorld.cancelCallback')
        self.sim.cancelCallback(callbackID)

    def _statPing(self):
        self.count('BigWorld.statPing')
        self._fault('statPing')
        return self.ping

    def _statLagDetected(self):
        self.count('BigWorld.statLagDetected')
        self._fault('statLagDetected')
        return self.lag

    def _timeExact(self):
        self.count('BigWorld.timeExact')
        self._fault('timeExact')
        return self.sim.exactClock()

    def _openKey(self, root, path):
        self.count('_winreg.OpenKey')
        if self.registry is None or 'registry' in self.faults:
            raise EnvironmentError('simulated: no registry')
        return path

    def _queryValue(self, key, name):
        if name not in self.registry:
            raise EnvironmentError('simulated: no value ' + name)
        return self.registry[name], 1

    def guardGame(self, what, func, *args):
        # The game's own catching of a handler's error: logged, not raised.
        try:
            func(*args)
        except Exception:
            import traceback
            self.errors.append('%s: %s' % (what, traceback.format_exc()))

    # The mod, loaded as the game does.

    def loadMod(self, traceLevel=3, maxErrors=None, traceDir=None):
        # Imports the entry module afresh (and the API layer with it, over this FakeWot's modules). The trace goes to
        # traceDir, a new temporary folder if None.
        _purgeMod()
        from gui.mods.sagtary_fps_ping import config
        self.traceDir = traceDir or self.traceDir or tempfile.mkdtemp(prefix='fps_ping_trace_')
        if self._savedConfig is None:
            self._savedConfig = dict((name, getattr(config, name))
                                     for name in ('TRACE_LEVEL', 'TRACE_DIR', 'MAX_ERRORS'))
        config.TRACE_LEVEL = traceLevel
        config.TRACE_DIR = self.traceDir
        if maxErrors is not None:
            config.MAX_ERRORS = maxErrors
        __import__(ENTRY)
        self.mod = sys.modules[ENTRY]
        gameModule = sys.modules[PACKAGE + '.wot_api.game']
        gameModule.time = _SimTime(self.sim)
        return self.mod

    def unloadMod(self):
        from gui.mods.sagtary_fps_ping import config, log
        log.stop()
        for name, value in (self._savedConfig or {}).items():
            setattr(config, name, value)
        self._savedConfig = None
        _purgeMod()

    @property
    def hooks(self):
        return self.mod._hooks

    @property
    def app(self):
        return self.mod._hooks.app

    def traceFiles(self):
        return sorted(os.path.join(self.traceDir, name) for name in os.listdir(self.traceDir))

    def traceLines(self, newest=False):
        # The lines of the trace files one after another, all written so far; newest: of the newest file only.
        from gui.mods.sagtary_fps_ping import log
        if log._sink is not None:
            log._sink.flush()
        files = self.traceFiles()
        lines = []
        for path in files[-1:] if newest else files:
            with open(path) as f:
                lines.extend(f.read().splitlines())
        return lines

    # What happens in the game.

    def init(self):
        self.mod.init()

    def fini(self):
        self.mod.fini()

    def openPage(self, key):
        # The game makes a battle page and its panel.
        page = WotPage(self, key)
        self.pages[key] = page
        self.allPages.append(page)
        page.open = True
        page.flash.stage.populating = True
        try:
            page.panel._populate()
        finally:
            page.flash.stage.populating = False
        return page

    def closePage(self, key, flashFirst=False, flashStays=False):
        # The game disposes the page's panel; then the page's Flash is gone. flashFirst: the Flash goes first.
        # flashStays: the Flash stays, and what is on it stays on the screen (the battle interface is reloaded).
        page = self.pages[key]
        if flashFirst:
            page.flash.stage.invalidate()
        page.panel._dispose()
        if not flashStays:
            page.flash.stage.invalidate()
        page.open = False

    def avatarReady(self):
        self.playerEvents.onAvatarReady()

    def avatarLeave(self):
        self.playerEvents.onAvatarBecomeNonPlayer()

    def fire(self, name, *args):
        getattr(self.playerEvents, name)(*args)

    def extendedKey(self, isDown):
        self.eventBus.handleEvent(GameEvent(SHOW_EXTENDED_INFO, {'isDown': isDown}), scope=EventBusScope.BATTLE)

    def run(self, seconds, fps=None):
        self.sim.run(seconds, fps or self.fps)

    def openPages(self):
        return [page for page in self.pages.values() if page.open]

    def keyListeners(self):
        return [entry for entry in self.eventBus.listeners if entry[0] == SHOW_EXTENDED_INFO]

    def subscribers(self):
        events = [getattr(self.playerEvents, name, None) for name in PLAYER_EVENTS]
        return dict((event.name, len(event.handlers)) for event in events if event is not None and event.handlers)


class _SimTime(object):
    # The time module, as wot_api/game.py uses it, over the Sim; local time is UTC.

    def __init__(self, sim):
        self._sim = sim

    def clock(self):
        return self._sim.frameClock

    def time(self):
        return self._sim.wall

    @staticmethod
    def localtime(seconds=None):
        return time.gmtime(seconds)


# Modules taken out of sys.modules are kept: Python 2 sets the globals of a module that is freed to None, which would
# break the classes a test imported from it.
_unloaded = []


def _purgeMod():
    # The entry module and the API layer are imported afresh for each FakeWot; the core stays (it holds no game).
    for name in list(sys.modules):
        if name == ENTRY or name == PACKAGE + '.wot_api' or name.startswith(PACKAGE + '.wot_api.'):
            _unloaded.append(sys.modules.pop(name))
