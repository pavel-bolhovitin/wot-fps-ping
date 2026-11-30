# -*- coding: utf-8 -*-
"""Ping: the colour of a ping value. The ping itself comes from the Game's Sample."""
from gui.mods.sagtary_fps_ping.config import PING_ZONES


def pingColour(value):
    # The colour of a ping value by PING_ZONES, the game's own scale for the ping of the servers in the hangar.
    colour = PING_ZONES[0][1]
    for start, zoneColour in PING_ZONES:
        if value >= start:
            colour = zoneColour
    return colour
