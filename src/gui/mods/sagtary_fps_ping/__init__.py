# -*- coding: utf-8 -*-
"""FPS, Ping and Lag by Sagtary: code of the mod.

The game loads gui/mods/mod_sagtary_fps_ping, which makes the parts of this package, connects them to the game and
turns the mod off at the end.

- config.py: all settings.
- ui/: Flash building blocks: text fields, value texts, graphs, drawing helpers. Knows nothing of the features and of
  the game.
- features/: one feature a module or package (fps/, ping.py, lag.py, clock.py): how its value is read from the
  client and its own Flash parts.
- line_view.py: lays the features' parts out in one line on the battle page.
- game/: what connects the mod to the game: the guard (the only way into the game, and the one error handler), the
  hook on the game's panel, the replay that plays, the battle loop: when the view is attached and what it shows.

Errors: any error turns the whole mod off until the game restarts, and the game shows its own panel (see
game/guard.py). So no code catches errors, except where a fallback is wanted (the clock's time format), and nothing
connects to the game (patches, events, listeners, callbacks) other than through the guard: build.py checks that.

Imports go one way: ui/ imports only config and ui/; a feature imports ui/ and config, never another feature or game/
(the replay controller comes as an argument); line_view imports ui/ and features/; game/ imports features/ and
config, and gets the view and the guard from the entry module.
A new feature: a module in features/, its parts laid out in line_view.py, its value read in game/indicator.py.
"""
