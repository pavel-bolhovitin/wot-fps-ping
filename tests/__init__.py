# -*- coding: utf-8 -*-
"""Tests of the mod, run with the game's Python (2.7): C:\\Python27\\python.exe -m unittest discover -s tests -t .

- support/: the simulated game: Flash objects, the clock and callbacks, the game's modules, scenarios and traces.
- unit/: small tests, one class or function, against the core's ports (no game modules).
- scenario/: big tests, the whole mod through its entry module against the simulated game's modules: battles,
  replays, errors, the trace, real traces played back, stress (calls doubled, dropped, reordered, failing).
"""
