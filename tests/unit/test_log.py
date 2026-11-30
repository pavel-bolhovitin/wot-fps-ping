# -*- coding: utf-8 -*-
import os
import shutil
import tempfile
import unittest
from StringIO import StringIO

from tests import support  # noqa: F401
from gui.mods.sagtary_fps_ping import log
from tests.support import trace
from tests.support.testcase import CoreTestCase


class _Clock(object):

    def __init__(self):
        self.now = 10.0

    def __call__(self):
        return self.now


class TestFormat(unittest.TestCase):

    def test_values(self):
        self.assertEqual('45', log.formatValue(45.0))
        self.assertEqual('305.2341', log.formatValue(305.23414))
        self.assertEqual('0', log.formatValue(0.0))
        self.assertEqual('-0.5', log.formatValue(-0.5))
        self.assertEqual('7', log.formatValue(7))
        self.assertEqual('True', log.formatValue(True))
        self.assertEqual('None', log.formatValue(None))
        self.assertEqual('HH:mm', log.formatValue(u'HH:mm'))
        self.assertEqual("'h:mm tt'", log.formatValue(u'h:mm tt'))
        self.assertEqual("''", log.formatValue(''))
        self.assertEqual("'a=b'", log.formatValue('a=b'))

    def test_values_read_back(self):
        for value in (45, 305.2341, True, False, None, 'HH:mm', 'h:mm tt', 'a=b', "it's", ''):
            self.assertEqual(value, trace.value(log.formatValue(value)))


class TestTrace(unittest.TestCase):

    def setUp(self):
        self.clock = _Clock()
        self.game = _Clock()
        self.game.now = 100.0
        self.sink = StringIO()
        self.sink.close = lambda: None

    def tearDown(self):
        log.stop()

    def lines(self):
        return self.sink.getvalue().splitlines()

    def test_off_writes_nothing(self):
        log.write(log.EVENTS, 'mod', 'x')
        log.start(self.sink, self.clock, self.game, log.OFF, 'h')
        log.event('mod', 'x')
        self.assertEqual('', self.sink.getvalue())
        self.assertEqual(log.OFF, log.level)

    def test_levels(self):
        log.start(self.sink, self.clock, self.game, log.CALLS, 'header')
        self.clock.now = 11.5
        log.event('in', 'a', page=3)
        log.call('out', 'b', value=45.0)
        log.frame('in', 'c')
        lines = self.lines()
        self.assertTrue(lines[0].startswith('# header level=2 file=start started='))
        self.assertEqual(['1.5000 100.0000 in a page=3', '1.5000 100.0000 out b value=45'], lines[1:])

    def test_fields_sorted_and_parsed(self):
        log.start(self.sink, self.clock, self.game, log.EVENTS, 'h')
        log.event('mod', 'update', z=1, a=u'h:mm tt', m=None, name='x', kind='y')
        records = trace.parse(self.lines())
        self.assertEqual(1, len(records))
        self.assertEqual(('mod', 'update'), (records[0].kind, records[0].name))
        self.assertEqual({'z': 1, 'a': 'h:mm tt', 'm': None, 'name': 'x', 'kind': 'y'}, records[0].fields)

    def test_messages_and_traceback(self):
        log.start(self.sink, self.clock, self.game, log.EVENTS, 'h')
        logger = log._logger
        propagate, logger.propagate = logger.propagate, False
        try:
            log.warning('width %d wrong', 3)
            try:
                raise ValueError('boom')
            except ValueError:
                log.exception('update failed')
        finally:
            logger.propagate = propagate
        records = trace.parse(self.lines())
        self.assertEqual(['warning', 'error'], [record.name for record in records])
        self.assertEqual('width 3 wrong', records[0].text)
        self.assertEqual('update failed', records[1].text)
        self.assertEqual('ValueError: boom', records[1].traceback[-1])

    def test_failing_sink_turns_the_trace_off(self):
        class Broken(object):
            def write(self, text):
                raise IOError('disk full')

            def flush(self):
                pass

            def close(self):
                pass
        log.start(self.sink, self.clock, self.game, log.EVENTS, 'h')
        log._sink = Broken()
        logger = log._logger
        propagate, logger.propagate = logger.propagate, False
        try:
            log.event('mod', 'x')
        finally:
            logger.propagate = propagate
        self.assertEqual(log.OFF, log.level)
        log.event('mod', 'y')

    def test_flush(self):
        flushed = []
        self.sink.flush = lambda: flushed.append(self.clock.now)
        log.start(self.sink, self.clock, self.game, log.FRAMES, 'h')
        del flushed[:]
        log.frame('in', 'a')
        self.assertEqual([], flushed)
        self.clock.now += 1.5
        log.frame('in', 'b')
        self.assertEqual(1, len(flushed))
        log.event('in', 'c')
        self.assertEqual(2, len(flushed))


class TestFiles(unittest.TestCase):

    def setUp(self):
        self.directory = os.path.join(tempfile.mkdtemp(), 'logs', 'mod')
        self.clock = _Clock()

    def tearDown(self):
        log.stop()
        shutil.rmtree(os.path.dirname(os.path.dirname(self.directory)), ignore_errors=True)

    def names(self):
        return sorted(os.listdir(self.directory))

    def old(self, name):
        open(os.path.join(self.directory, name), 'w').close()

    def start(self, keep=3):
        return log.startFiles(self.directory, keep, self.clock, self.clock, log.EVENTS, 'test')

    def test_makes_the_folder(self):
        path = self.start()
        self.assertTrue(os.path.isfile(path))
        self.assertTrue(os.path.basename(path).endswith('_start.log'))

    def test_a_file_a_battle_time_goes_on(self):
        self.start()
        log.event('in', 'init')
        self.clock.now += 5.0
        log.newFile(log.BATTLE)
        log.event('in', 'DebugPanel._populate')
        log.stop()
        first, second = [os.path.join(self.directory, name) for name in self.names()]
        records = trace.read(first)
        self.assertEqual(['init', 'trace.next'], [record.name for record in records])
        self.assertEqual(os.path.basename(second), records[-1].fields['file'])
        lines = open(second).read().splitlines()
        self.assertTrue(lines[0].startswith('# test level=1 file=battle started='))
        self.assertEqual(5.0, trace.parse(lines)[0].time)

    def test_old_battles_removed(self):
        os.makedirs(self.directory)
        for name in ('trace_2026-01-01_10-00-00_001_start.log', 'trace_2026-01-01_10-05-00_002_battle.log',
                     'trace_2026-01-01_10-15-00_003_battle.log', 'trace_2026-01-02_09-00-00_001_start.log',
                     'trace_2026-01-02_09-05-00_002_battle.log', 'other.txt'):
            self.old(name)
        # The oldest battle goes; its session's start file stays with the session's other battle.
        self.start(keep=2)
        self.assertEqual(['other.txt', 'trace_2026-01-01_10-00-00_001_start.log',
                          'trace_2026-01-01_10-15-00_003_battle.log', 'trace_2026-01-02_09-00-00_001_start.log',
                          'trace_2026-01-02_09-05-00_002_battle.log'], self.names()[:5])
        # A new battle: the first session's last battle goes, and its start file with it.
        log.newFile(log.BATTLE)
        names = self.names()
        self.assertEqual(['other.txt', 'trace_2026-01-02_09-00-00_001_start.log',
                          'trace_2026-01-02_09-05-00_002_battle.log'], names[:3])
        self.assertEqual(2, len([name for name in names if name.endswith('_battle.log')]))
        self.assertEqual(5, len(names))

    def test_session_start_file_stays(self):
        self.start(keep=2)
        for _ in range(4):
            log.newFile(log.BATTLE)
        names = self.names()
        self.assertEqual(3, len(names))
        self.assertTrue(names[0].endswith('_start.log'))

    def test_without_files_new_file_does_nothing(self):
        sink = StringIO()
        sink.close = lambda: None
        log.start(sink, self.clock, self.clock, log.EVENTS, 'h')
        log.newFile(log.BATTLE)
        log.event('mod', 'x')
        self.assertEqual(2, len(sink.getvalue().splitlines()))


class TestCoreTrace(CoreTestCase):

    def test_core_case_traces_in_memory(self):
        log.event('mod', 'hello', n=1)
        self.assertEqual([('mod', 'hello')], [(r.kind, r.name) for r in self.traceRecords()])


if __name__ == '__main__':
    unittest.main()
