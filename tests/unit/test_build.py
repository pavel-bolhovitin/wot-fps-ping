# -*- coding: utf-8 -*-
"""build.py's check that only the WoT API layer imports the game."""
import unittest

import build


class TestLayers(unittest.TestCase):

    def test_sources_pass(self):
        build.check_layers()

    def test_core_imports(self):
        core = 'sagtary_fps_ping/core/battle.py'
        self.assertTrue(build.import_allowed(core, 'collections'))
        self.assertTrue(build.import_allowed(core, 'gui.mods.sagtary_fps_ping.config'))
        self.assertFalse(build.import_allowed(core, 'BigWorld'))
        self.assertFalse(build.import_allowed(core, 'gui.shared'))
        self.assertFalse(build.import_allowed(core, 'time'))
        self.assertFalse(build.import_allowed(core, 'gui.mods.sagtary_fps_ping.wot_api.game'))
        self.assertFalse(build.import_allowed(core, '.config'))

    def test_shared_and_entry_imports(self):
        self.assertTrue(build.import_allowed('sagtary_fps_ping/log.py', 'time'))
        self.assertFalse(build.import_allowed('sagtary_fps_ping/log.py', 'BigWorld'))
        self.assertTrue(build.import_allowed('mod_sagtary_fps_ping.py', 'gui.mods.sagtary_fps_ping.wot_api.hooks'))
        self.assertFalse(build.import_allowed('sagtary_fps_ping/config.py', 'gui.mods.sagtary_fps_ping.wot_api'))


if __name__ == '__main__':
    unittest.main()
