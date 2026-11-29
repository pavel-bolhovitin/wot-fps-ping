# -*- coding: utf-8 -*-
"""FPS, Ping and Lag by Sagtary: code of the mod.

The game loads gui/mods/mod_sagtary_fps_ping, which makes the parts of this package and starts and stops them.

- config.py: all settings.
- ui/: Flash building blocks: text fields, value texts, graphs, drawing helpers. Knows nothing of the features and of
  the game.
- features/: one feature a module or package (fps/, ping.py, lag.py, clock.py): how its value is read from the
  client and its own Flash parts.
- line_view.py: lays the features' parts out in one line on the battle page.
- game/: the client's hooks, the replay that plays, the battle loop: when the view is attached and what it shows.

Imports go one way: ui/ imports only config and ui/; a feature imports ui/ and config, never another feature or game/
(the replay controller comes as an argument); line_view imports ui/ and features/; game/ imports features/ and
config, and gets the view from the entry module.
A new feature: a module in features/, its parts laid out in line_view.py, its value read in game/indicator.py.
"""
