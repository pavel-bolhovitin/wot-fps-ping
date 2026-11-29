# -*- coding: utf-8 -*-
"""FPS, Ping and Lag by Sagtary: battle FPS, ping and lag indicator for World of Tanks.

Entry point loaded by the game; the code is in the gui.mods.sagtary_fps_ping package. This module only makes the
parts, connects them to the game through the guard and turns the mod off at the end.
"""
import logging

__version__ = '1.1.1'

# The mod logs errors only, and one line when it starts: its version, whatever level the client gives the loggers.
_logger = logging.getLogger('sagtary.fps_ping')
_logger.setLevel(logging.INFO)

# The mod loads whole or not at all: an error out of the import other than an ImportError would stop the client's mods
# loader (gui.mods passes only that one), and the other mods with it. So a failure is logged and init() and fini() do
# nothing. The import changes nothing in the client: the parts made here connect to the game only in init().
try:
    from gui.mods.sagtary_fps_ping.game import debug_panel_hook
    from gui.mods.sagtary_fps_ping.game.guard import Guard
    from gui.mods.sagtary_fps_ping.game.indicator import Indicator
    from gui.mods.sagtary_fps_ping.line_view import LineView

    _guard = Guard()
    _view = LineView()
    _indicator = Indicator(_view, _guard)
except Exception:
    _logger.exception('import failed: the mod is off')
    _guard = None


def init():
    # Called by gui.mods after all mods are imported. Through the guard: an error out of init() would stop the init()
    # of the mods after this one, so a failure only turns this mod off.
    if _guard is not None:
        _guard.call(_install)


def _install():
    _guard.onClose(_view.detach)
    debug_panel_hook.install(_guard, _view)
    _indicator.install()
    _logger.info('init v%s', __version__)


def fini():
    # Called by gui.mods when the client shuts down: everything connected to the game is undone.
    if _guard is not None:
        _guard.turnOff()
