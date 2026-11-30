# -*- coding: utf-8 -*-
"""Scenarios made by hand, short: battle() as the real traces show the game (tests/traces/, 7 random battles of
2026-11-30); the others as we think it behaves (no real trace of them yet)."""
from tests.support.scenario import Scenario, steps


def battle(fps=60.0):
    # A random battle, in the order and with the values of the real ones, the times shortened: the hangar, the arena,
    # the page 1 s after the avatar, the vehicle ready 3.4 s after the page. statPing reads 1 while the battle loads
    # and 0 once as the countdown ends; a few frames a second at first; Alt; lag episodes of one update; the game
    # minimized (10 fps); Alt held as the battle ends; the page goes 0.08 s after the vehicle; the game closed from
    # the hangar.
    return Scenario('battle', steps(
        (0.0, 'init'),
        (0.3, 'event', 'onAccountBecomePlayer'),
        (0.4, 'event', 'onAccountShowGUI'),
        (1.0, 'event', 'onArenaCreated'),
        (1.5, 'event', 'onAccountBecomeNonPlayer'),
        (2.0, 'event', 'onAvatarBecomePlayer'),
        (2.5, 'set', {'ping': 1.0}),
        (3.0, 'open', 'p1'),
        (6.4, 'ready'),
        (6.4, 'set', {'fps': 4.0}),
        (7.4, 'set', {'fps': 60.0, 'ping': 45.0}),
        (8.0, 'key', True),
        (9.0, 'key', False),
        (9.5, 'set', {'ping': 0.0}),
        (9.7, 'set', {'ping': 47.0, 'lag': True}),
        (9.9, 'set', {'lag': False}),
        (10.5, 'set', {'ping': 130.0}),
        (11.0, 'key', True),
        (12.0, 'set', {'fps': 10.0}),
        (13.0, 'set', {'fps': 60.0}),
        (13.8, 'set', {'ping': 1.0}),
        (14.0, 'leave'),
        (14.08, 'close', 'p1'),
        (15.5, 'event', 'onAccountBecomePlayer'),
        (15.6, 'event', 'onAccountShowGUI'),
        (16.0, 'event', 'onAccountBecomeNonPlayer'),
        (16.2, 'event', 'onDisconnected'),
        (16.2, 'fini'),
    ), fps)


def twoBattles(fps=60.0):
    # Two battles; in the second the vehicle is ready before the page comes, and the next page comes before the last
    # one goes.
    return Scenario('two-battles', steps(
        (0.0, 'init'),
        (1.0, 'open', 'p1'),
        (1.2, 'ready'),
        (3.0, 'leave'),
        (3.5, 'ready'),
        (3.8, 'open', 'p2'),
        (4.0, 'close', 'p1'),
        (6.0, 'key', True),
        (7.0, 'leave'),
        (7.2, 'close', 'p2'),
        (8.0, 'fini'),
    ), fps)


def replay(fps=60.0):
    # A replay: played at 1x, then 4x, rewound (the vehicle leaves and is ready again), paused, played at 0.5x.
    return Scenario('replay', steps(
        (0.0, 'init'),
        (0.5, 'set', {'replay': True, 'replayPing': 72.0, 'replayFps': 133, 'ping': 999.0}),
        (1.0, 'open', 'p1'),
        (1.3, 'ready'),
        (3.0, 'set', {'speed': 4.0}),
        (4.0, 'key', True),
        (5.0, 'leave'),
        (5.1, 'ready'),
        (6.0, 'set', {'speed': 0.0}),
        (7.0, 'set', {'speed': 0.5}),
        (8.0, 'leave'),
        (8.2, 'close', 'p1'),
        (8.5, 'set', {'replay': False}),
        (9.0, 'fini'),
    ), fps)


def all():
    return [battle(), twoBattles(), replay()]
