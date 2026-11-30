# -*- coding: utf-8 -*-
"""The simulated game for the tests.

Importing this package makes the mod's package importable as in the game, gui.mods.sagtary_fps_ping, without the
game's gui package: 'gui' and 'gui.mods' are made as empty packages over src/gui and src/gui/mods. The game's other
modules (BigWorld, gui.shared, ...) exist only while a FakeWot is installed (fake_wot.py).
"""
import logging
import os
import sys
import types

# No .pyc files beside the mod's sources.
sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = os.path.join(ROOT, 'src')


def _package(name, path):
    module = sys.modules.get(name)
    if module is None:
        module = types.ModuleType(name)
        module.__path__ = [path]
        sys.modules[name] = module
    return module


_gui = _package('gui', os.path.join(SOURCE, 'gui'))
_gui.mods = _package('gui.mods', os.path.join(SOURCE, 'gui', 'mods'))

# The mod's python.log messages go nowhere unless a test captures them (testcase.py).
logging.getLogger('sagtary.fps_ping').addHandler(logging.NullHandler())
