# -*- coding: utf-8 -*-
"""The replay that plays now: its controller and the FPS recorded in it."""
import BattleReplay


def playingReplay():
    # The replay controller while a replay plays, else None.
    replayCtrl = BattleReplay.g_replayCtrl
    return replayCtrl if replayCtrl is not None and replayCtrl.isPlaying else None


def recordedFps(replay):
    # The FPS of the battle as recorded in the replay: the game panel's counter (BigWorld.getFPS()[1]) in whole numbers
    # every 0.2 s; None without a replay or when the replay has none.
    return replay.fps if replay is not None and replay.fps > 0 else None
