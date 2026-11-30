# -*- coding: utf-8 -*-
"""FPS, Ping and Lag by Sagtary: battle FPS, ping and lag indicator for World of Tanks.

Entry point loaded by the game; the code is in the gui.mods.sagtary_fps_ping package. The game calls init() and fini()
here; the WoT API layer (wot_api/hooks.py) connects the mod to the game and makes the App (core/app.py).
"""
import logging

__version__ = '1.2.0'

# The mod loads whole or not at all: an error out of the import other than an ImportError would stop the client's mods
# loader (gui.mods passes only that one), and the other mods with it. So a failure is logged and init() and fini() do
# nothing. The import changes nothing in the client: the mod connects to the game only in init().
try:
    from gui.mods.sagtary_fps_ping.core.app import App
    from gui.mods.sagtary_fps_ping.wot_api.hooks import Hooks

    _hooks = Hooks(App, __version__)
except Exception:
    logging.getLogger('sagtary.fps_ping').exception('import failed: the mod is off')
    _hooks = None


def init():
    # Called by gui.mods after all mods are imported.
    if _hooks is not None:
        _hooks.init()


def fini():
    # Called by gui.mods when the client shuts down: everything connected to the game is undone.
    if _hooks is not None:
        _hooks.fini()
