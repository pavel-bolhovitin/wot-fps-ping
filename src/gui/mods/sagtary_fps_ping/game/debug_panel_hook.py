# -*- coding: utf-8 -*-
"""The game's own FPS/ping panel of the battle page: the view is attached to it and takes its place."""
import logging

from gui.Scaleform.daapi.view.battle.shared.debug_panel import DebugPanel

_logger = logging.getLogger('sagtary.fps_ping')


class DebugPanelHook(object):
    # Wraps DebugPanel._populate and _dispose: the view is attached when the game creates its panel with the battle
    # page and removed when the game disposes it. The game's own methods always run, and no error of the view gets
    # out into the game's code: the battle page is created and disposed as without the mod.

    def __init__(self, view):
        self._view = view
        # The game's methods while they are wrapped.
        self._originals = None

    def install(self):
        if self._originals is not None:
            return
        originalPopulate, originalDispose = DebugPanel._populate, DebugPanel._dispose
        view = self._view

        def _populate(panel):
            originalPopulate(panel)
            try:
                view.attach(panel)
            except Exception:
                _logger.exception('cannot create the view')
                _detach(view)

        def _dispose(panel):
            _detach(view)
            originalDispose(panel)

        self._originals = (originalPopulate, originalDispose)
        DebugPanel._populate = _populate
        DebugPanel._dispose = _dispose

    def uninstall(self):
        if self._originals is None:
            return
        DebugPanel._populate, DebugPanel._dispose = self._originals
        self._originals = None


def _detach(view):
    try:
        view.detach()
    except Exception:
        _logger.exception('cannot remove the view')
