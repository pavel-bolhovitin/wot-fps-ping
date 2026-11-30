# -*- coding: utf-8 -*-
"""The mod itself, apart from the game: it imports no module of the game (build.py checks that).

- ports.py: what the core needs from the game (Game, Page, Sample); the WoT API layer and the tests' simulated game
  give it.
- app.py: App, what the API layer calls when something happens in the game.
- battle.py: the battle loop; timers.py: its callbacks.
- line_view.py: the features' Flash parts laid out in one line.
- features/: one feature a module or package (fps/, ping.py, lag.py, clock.py): its logic and its Flash parts.
- ui/: Flash building blocks: text fields, value texts, graphs, drawing helpers.

Imports go one way: ui/ imports only config, log and ui/; a feature imports ui/, config and log, never another
feature; line_view imports ui/ and features/; battle and app import the rest.
"""
