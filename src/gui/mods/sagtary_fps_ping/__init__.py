# -*- coding: utf-8 -*-
"""FPS, Ping and Lag by Sagtary: code of the mod.

The game loads gui/mods/mod_sagtary_fps_ping, which hands init() and fini() to the WoT API layer.

Two layers:
- wot_api/: the WoT API layer, the only code that imports and calls the game and the computer: it connects the mod to
  the game, gives the core what it reads from the game (core/ports.py), and handles every error (wot_api/boundary.py).
- core/: the mod itself: the battle loop, the features, the line on the battle page. It imports no module of the game,
  only the standard library, config, log and itself: build.py checks that. In the tests the core runs against a
  simulated game (tests/support/).
And for both: config.py, all settings; log.py, python.log and the trace file.

Errors: the core catches none (except where a fallback is wanted: the clock's time format). An error comes up to the
call the game made, in the boundary: logged, the line removed, the game's panel shown, the battle loop stopped; the mod
starts afresh with the next battle; after config.MAX_ERRORS errors it is off until the game restarts.

A new feature: a module in core/features/, its parts laid out in core/line_view.py, its value read in core/battle.py;
anything new it needs from the game goes into core/ports.py, wot_api/game.py and the tests' simulated game.
"""
