# -*- coding: utf-8 -*-
"""The game's own FPS/ping panel of the battle page: the view is attached to it and takes its place."""
from gui.Scaleform.daapi.view.battle.shared.debug_panel import DebugPanel


def install(guard, view):
    # The view is attached when the game creates its panel with the battle page, and lets go of the page's Flash
    # objects when the game disposes the panel (see LineView.forget). The game's own methods run as without the mod
    # (see Guard.patchAfter).

    def attach(panel):
        view.attach(panel)

    def forget(panel):
        view.forget()

    guard.patchAfter(DebugPanel, '_populate', attach)
    guard.patchBefore(DebugPanel, '_dispose', forget)
