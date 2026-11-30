# -*- coding: utf-8 -*-
"""The WoT API layer: the only code of the mod that imports and calls the game (BigWorld, gui.*, PlayerEvents,
BattleReplay) and the computer (time, the registry).

- hooks.py: Hooks, what connects the mod to the game: the DebugPanel patches, the player events, the extended info
  key listener. Each call of the game goes into core.app.App through the boundary.
- game.py: WotGame and WotPage, the core's ports (core/ports.py) over the game: values, callbacks, clocks, the page.
- boundary.py: Boundary, the error handler of every call from the game into the mod.
- system.py: the computer's Windows time settings.
"""
