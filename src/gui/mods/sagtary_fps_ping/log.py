# -*- coding: utf-8 -*-
"""The mod's logs: the game's python.log, and a trace file of the mod's own.

- python.log (Python logging, logger 'sagtary.fps_ping'): the start line, warnings and errors.
- The trace, in files of the mod's own in config.TRACE_DIR. A line for each thing that happens, in the order it
  happens: what the game calls in the mod, what the mod reads from the game and asks of it, what the mod does. Read by
  people and by the tests (tests/support/trace.py), which play a trace back against a simulated game.

Trace files: trace_<local date>_<time>_<number>_<what>.log, the number counting the files of the game session. The
first file of a session ("start") begins when the mod starts; each battle page (a battle or a replay) begins a new
one ("battle"), which goes on until the next page: the battle, then the hangar after it. The newest config.TRACE_BATTLES
battle files are kept, and the start files from the oldest of them on. The time goes on from file to file of a session,
so the files of a session can be read one after another.

A trace line: "<time> <game time> <kind> <name> key=value ...".
- time: seconds since the trace began, by the frame clock (time.clock()); game time: BigWorld.time(), which runs at a
  replay's playback speed.
- kind: "in" the game calls the mod; "out" the mod calls the game, with what it gave; "mod" the mod's own state
  changes; "log" a python.log message, the message after the name; then the lines of its traceback, each "  | ...".
- values: numbers as they are (floats to 4 decimals), True/False, None; text with spaces or "=" in quotes.
Each file begins with a "# ..." header line.

Levels: what gets into the trace (config.TRACE_LEVEL). A line goes in when its level is at most the trace's level.
- EVENTS: the game's events (battle, page, key), the mod's state changes, warnings and errors: a few lines a battle.
- CALLS: also every value read from the game, every callback but the frame's, a summary of each update: about 25
  lines a second in battle.
- FRAMES: also every frame's callback: 2 lines a frame.

Nothing here imports the game: the clocks and the file come from the WoT API layer (wot_api/hooks.py), or from the
tests. The trace never breaks the mod: if writing fails, the error goes to python.log and the trace stops.
"""
import logging
import os
import time
import traceback

OFF, EVENTS, CALLS, FRAMES = 0, 1, 2, 3

_logger = logging.getLogger('sagtary.fps_ping')
# Only info and up reach python.log, whatever level the client gives the loggers.
_logger.setLevel(logging.INFO)

# The trace's level; OFF while there is no trace. Read by write() on every call: the cheap check first.
level = OFF
# The trace: where lines go (write(), flush(), close()), the frame clock, the game clock, and the frame clock's time
# at the start and at the last flush.
_sink = None
_clock = None
_gameTime = None
_start = 0.0
_lastFlush = 0.0
# Lines of CALLS and FRAMES are written out at least this often (seconds); lines of EVENTS at once.
_FLUSH_INTERVAL = 1.0
# The header of each file.
_header = ''
# Trace files: the folder (None while the trace has no files), how many battle files to keep, the session's file count.
_directory = None
_keepBattles = 0
_fileCount = 0
# The name of the file being written.
_fileName = None
_FILE_PREFIX = 'trace_'
_FILE_SUFFIX = '.log'
START, BATTLE = 'start', 'battle'


def start(sink, clock, gameTime, traceLevel, header):
    # Begins a trace into sink; one already running stops first.
    global level, _sink, _clock, _gameTime, _start, _lastFlush, _header
    stop()
    if traceLevel <= OFF:
        return
    _sink, _clock, _gameTime, _header = sink, clock, gameTime, header
    _start = _lastFlush = clock()
    level = traceLevel
    _writeHeader(START)


def startFiles(directory, keepBattles, clock, gameTime, traceLevel, header):
    # Begins a trace into files in directory (made if missing), with a start file: its path.
    global _directory, _keepBattles
    stop()
    if traceLevel <= OFF:
        return None
    sink, path = _openFile(directory, keepBattles, START)
    start(sink, clock, gameTime, traceLevel, header)
    _directory, _keepBattles = directory, keepBattles
    return path


def newFile(what):
    # The trace goes on in a new file (BATTLE: of a battle page). Nothing when the trace has no files; if the new file
    # cannot be made, the trace goes on in the one it is in.
    global _sink
    if _directory is None or level <= OFF:
        return
    try:
        sink, path = _openFile(_directory, _keepBattles, what)
    except Exception:
        _logger.exception('trace: cannot make a new file, going on in the same one')
        return
    write(EVENTS, 'mod', 'trace.next', file=os.path.basename(path))
    old, _sink = _sink, sink
    try:
        old.close()
        _writeHeader(what)
    except Exception:
        _traceFailed()


def stop():
    # Ends the trace, if any, and closes its sink.
    global level, _sink, _directory
    sink, _sink = _sink, None
    level = OFF
    _directory = None
    if sink is not None:
        try:
            sink.close()
        except Exception:
            _logger.exception('trace: closing failed')


def _openFile(directory, keepBattles, what):
    # A new trace file, the old ones removed: (file, path).
    global _fileCount, _fileName
    if not os.path.isdir(directory):
        os.makedirs(directory)
    _fileCount += 1
    name = '%s%s_%03d_%s%s' % (_FILE_PREFIX, time.strftime('%Y-%m-%d_%H-%M-%S'), _fileCount, what, _FILE_SUFFIX)
    _removeOld(directory, keepBattles, name)
    path = os.path.join(directory, name)
    sink = open(path, 'w')
    _fileName = name
    return sink, path


def _removeOld(directory, keepBattles, newName):
    # Leaves the newest keepBattles battle files, newName (the file about to be made) counted. A start file goes when
    # all battle files of its session went, so a session's start file stays while any of its battles does; and one of
    # a session without battles stays while it is newer than the oldest battle kept.
    names = sorted(set(name for name in os.listdir(directory)
                       if name.startswith(_FILE_PREFIX) and name.endswith(_FILE_SUFFIX)) | set([newName]))
    isBattle = lambda name: name.endswith('_%s%s' % (BATTLE, _FILE_SUFFIX))
    battles = [name for name in names if isBattle(name)]
    old = battles[:max(0, len(battles) - keepBattles)]
    kept = set(battles[len(old):])
    if old:
        for index, name in enumerate(names):
            if isBattle(name):
                continue
            session = []
            for after in names[index + 1:]:
                if not isBattle(after):
                    break
                session.append(after)
            if (session or kept and name < min(kept)) and not kept.intersection(session):
                old.append(name)
    for name in old:
        if name in (newName, _fileName):
            # The new one, and the one being written (with keepBattles 1): it is still open.
            continue
        try:
            os.remove(os.path.join(directory, name))
        except EnvironmentError:
            _logger.exception('trace: cannot remove %s', name)


def _writeHeader(what):
    _writeLine('# %s level=%d file=%s started=%s' % (_header, level, what, time.strftime('%Y-%m-%d %H:%M:%S')), True)


def write(lineLevel, lineKind, lineName, **fields):
    # A trace line, if the trace's level takes lineLevel. The parameters' names are not ones of a field.
    if lineLevel > level:
        return
    try:
        line = '%.4f %.4f %s %s' % (_clock() - _start, _gameTime(), lineKind, lineName)
        if fields:
            line += ' ' + ' '.join('%s=%s' % (key, formatValue(fields[key])) for key in sorted(fields))
        _writeLine(line, lineLevel <= EVENTS)
    except Exception:
        _traceFailed()


def event(lineKind, lineName, **fields):
    write(EVENTS, lineKind, lineName, **fields)


def call(lineKind, lineName, **fields):
    write(CALLS, lineKind, lineName, **fields)


def frame(lineKind, lineName, **fields):
    write(FRAMES, lineKind, lineName, **fields)


def info(message, *args):
    _logger.info(message, *args)
    _message('info', message, args, None)


def warning(message, *args):
    _logger.warning(message, *args)
    _message('warning', message, args, None)


def error(message, *args):
    _logger.error(message, *args)
    _message('error', message, args, None)


def exception(message, *args):
    # An error with the traceback of the exception being handled.
    _logger.exception(message, *args)
    _message('error', message, args, traceback.format_exc())


def formatValue(value):
    if isinstance(value, float):
        text = '%.4f' % value
        return text.rstrip('0').rstrip('.') if '.' in text else text
    if isinstance(value, unicode):
        value = value.encode('utf-8')
    if isinstance(value, str):
        return repr(value) if (not value or ' ' in value or '=' in value or "'" in value) else value
    return str(value)


def _message(severity, message, args, tracebackText):
    if level <= OFF:
        return
    try:
        text = message % args if args else message
        if isinstance(text, unicode):
            text = text.encode('utf-8')
        line = '%.4f %.4f log %s %s' % (_clock() - _start, _gameTime(), severity, text.replace('\n', ' '))
        if tracebackText:
            line += '\n' + '\n'.join('  | ' + row for row in tracebackText.rstrip('\n').split('\n'))
        _writeLine(line, True)
    except Exception:
        _traceFailed()


def _writeLine(line, flush):
    global _lastFlush
    _sink.write(line + '\n')
    now = _clock()
    if flush or now - _lastFlush >= _FLUSH_INTERVAL:
        _sink.flush()
        _lastFlush = now


def _traceFailed():
    _logger.exception('trace: writing failed, the trace is off')
    stop()
