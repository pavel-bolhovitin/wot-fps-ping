# -*- coding: utf-8 -*-
"""Base test cases: the core against its ports (CoreTestCase), the whole mod against the simulated game
(WotTestCase). Both trace everything (level FRAMES), so the logging code runs in every test, and fail a test on any
warning or error the mod logs unless the test expects it (expectMessages)."""
import logging
import shutil
import unittest
from StringIO import StringIO

from tests import support  # noqa: F401  (the mod's package importable)
from gui.mods.sagtary_fps_ping import log
from tests.support import trace as tracing
from tests.support.fake_wot import FakeWot
from tests.support.scenario import Player
from tests.support.sim import FakeGame


class _Capture(logging.Handler):

    def __init__(self):
        logging.Handler.__init__(self, logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


class _Sink(StringIO):
    # A trace sink that keeps its text after close().

    def close(self):
        self.closeCount = getattr(self, 'closeCount', 0) + 1


class _MessagesMixin(object):

    def startCapture(self):
        self._capture = _Capture()
        self._logger = logging.getLogger('sagtary.fps_ping')
        self._logger.addHandler(self._capture)
        self._propagate = self._logger.propagate
        self._logger.propagate = False
        self._expected = False

    def stopCapture(self):
        self._logger.removeHandler(self._capture)
        self._logger.propagate = self._propagate

    def messages(self, levelno=logging.WARNING):
        return [record.getMessage() for record in self._capture.records if record.levelno >= levelno]

    def expectMessages(self):
        # This test makes the mod log warnings or errors on purpose.
        self._expected = True

    def checkNoMessages(self):
        if not self._expected:
            self.assertEqual([], self.messages(), 'the mod logged warnings or errors')


class CoreTestCase(_MessagesMixin, unittest.TestCase):
    # self.game: a FakeGame (self.sim its Sim); the trace in memory: self.traceRecords().

    def setUp(self):
        self.startCapture()
        self.game = FakeGame()
        self.sim = self.game.sim
        self._sink = _Sink()
        log.start(self._sink, self.game.frameClock, lambda: self.sim.gameTime, log.FRAMES, 'test')

    def tearDown(self):
        log.stop()
        self.stopCapture()
        self.assertEqual([], self.sim.errors, 'an error reached the game')
        self.checkNoMessages()

    def traceRecords(self):
        return tracing.parse(self._sink.getvalue().splitlines())


class WotTestCase(_MessagesMixin, unittest.TestCase):
    # self.wot: a FakeWot with the mod loaded (not yet started: self.wot.init()).

    TRACE_LEVEL = log.FRAMES
    MAX_ERRORS = None
    FPS = 60.0

    def setUp(self):
        self.startCapture()
        self.wot = FakeWot(self.FPS)
        self.wot.install()
        self.wot.loadMod(self.TRACE_LEVEL, self.MAX_ERRORS)

    def tearDown(self):
        self.wot.unloadMod()
        self.wot.uninstall()
        self.stopCapture()
        shutil.rmtree(self.wot.traceDir, ignore_errors=True)
        self.checkNoMessages()

    def play(self, scenario, tail=1.0):
        # Plays a scenario; fails on any broken invariant.
        problems = Player(self.wot, scenario).play(tail)
        self.assertEqual([], problems[:5], '%s: %d problems' % (scenario.name, len(problems)))
        return problems

    def records(self):
        return tracing.parse(self.wot.traceLines())

    def startBattle(self, key='p1'):
        # init, the page, the vehicle ready, a second of battle.
        if self.wot.hooks.app is None:
            self.wot.init()
        page = self.wot.openPage(key)
        self.wot.avatarReady()
        self.wot.run(1.0)
        return page

    def lineText(self, page):
        # The line's texts in order, joined: what the player reads.
        layers = page.flash.layers()
        if not layers:
            return None
        texts = []
        for child in layers[0].children():
            texts.extend(_texts(child))
        return u' '.join(texts)


def _texts(obj):
    import re
    found = []
    if obj.prop('htmlText') is not None and obj.prop('visible', True):
        text = re.sub(u'<[^>]+>', u'', obj.prop('htmlText')).strip()
        if text:
            found.append(text)
    for child in obj.children():
        if child.prop('visible', True):
            found.extend(_texts(child))
    return found
