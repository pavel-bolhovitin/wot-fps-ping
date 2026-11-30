# -*- coding: utf-8 -*-
"""Scenarios made by hand: the game as we think it behaves, until real traces show it (tests/traces/)."""
from tests.support.scenario import Scenario, steps


def battle(fps=60.0):
    # A random battle: the page comes, then the vehicle is ready; Alt held a while; lag for a second; the battle ends
    # and the page goes.
    return Scenario('battle', steps(
        (0.0, 'init'),
        (0.5, 'event', 'onAccountShowGUI'),
        (1.0, 'event', 'onAvatarBecomePlayer'),
        (1.2, 'open', 'p1'),
        (1.5, 'ready'),
        (3.0, 'key', True),
        (4.5, 'key', False),
        (5.0, 'set', {'lag': True}),
        (6.0, 'set', {'lag': False, 'ping': 130.0}),
        (7.0, 'key', True),
        (8.0, 'leave'),
        (8.5, 'close', 'p1'),
        (9.0, 'event', 'onAccountShowGUI'),
        (9.5, 'fini'),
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
