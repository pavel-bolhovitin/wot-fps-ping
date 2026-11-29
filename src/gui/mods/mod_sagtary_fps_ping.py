# -*- coding: utf-8 -*-
"""FPS, Ping and Lag by Sagtary: battle FPS, ping and lag indicator for World of Tanks.

Entry point loaded by the game; the code is in the gui.mods.sagtary_fps_ping package. This module only makes the
parts and starts and stops them.
"""
import logging

__version__ = '1.1.1'

# The mod logs failures only, and one line when it starts: its version, whatever level the client gives the loggers.
_logger = logging.getLogger('sagtary.fps_ping')
_logger.setLevel(logging.INFO)

# The mod loads whole or not at all: an error out of the import other than an ImportError would stop the client's mods
# loader (gui.mods passes only that one), and the other mods with it. So a failure is logged and init() and fini() do
# nothing. The import changes nothing in the client: the parts made here only set their own fields and start in init().
try:
    from gui.mods.sagtary_fps_ping.game.debug_panel_hook import DebugPanelHook
    from gui.mods.sagtary_fps_ping.game.indicator import Indicator
    from gui.mods.sagtary_fps_ping.line_view import LineView

    _view = LineView()
    _indicator = Indicator(_view)
    _panelHook = DebugPanelHook(_view)
    _isLoaded = True
except Exception:
    _logger.exception('import failed: the mod is off')
    _isLoaded = False


def init():
    # Called by gui.mods after all mods are imported; nothing when the mod has not loaded. An error out of init()
    # other than an AttributeError would stop the init() of the mods after this one (gui.mods passes only that one),
    # and an AttributeError would end it silently. So the mod starts whole or not at all: a failure is logged and the
    # parts started are stopped again; the client and the other mods go on.
    if not _isLoaded:
        return
    try:
        _panelHook.install()
        _indicator.install()
    except Exception:
        _logger.exception('init failed: the mod is off')
        fini()
        return
    _logger.info('init v%s', __version__)


def fini():
    # Called by gui.mods when the client shuts down, and by init() when the mod cannot start; nothing when the mod has
    # not loaded. Each part stops on its own, also one that has not started: a failure is logged and the others stop
    # still, as an error out of fini() would stop the fini() of the mods after this one.
    if not _isLoaded:
        return
    for part, stop in (('indicator', _indicator.uninstall), ('debug panel hook', _panelHook.uninstall),
                       ('view', _view.detach)):
        try:
            stop()
        except Exception:
            _logger.exception('fini: %s failed', part)
