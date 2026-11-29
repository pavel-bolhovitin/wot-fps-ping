# -*- coding: utf-8 -*-
"""Ping: the ping to the server as the game's own panel shows it, and the colour of a ping value."""
import BigWorld

from gui.mods.sagtary_fps_ping.config import PING_NONE, PING_ZONES


def readPing(replay):
    # Ping in ms as the game's own panel shows it; None while there is none yet. replay: the replay controller while a
    # replay plays, else None. While a replay plays there is no connection (statPing() stays at PING_NONE), so the
    # ping recorded in the replay is shown, as the panel does.
    ping = replay.ping if replay is not None else BigWorld.statPing()
    return ping if ping is not None and ping != PING_NONE else None


def pingColour(value):
    # The colour of a ping value by PING_ZONES, the game's own scale for the ping of the servers in the hangar.
    colour = PING_ZONES[0][1]
    for start, zoneColour in PING_ZONES:
        if value >= start:
            colour = zoneColour
    return colour
