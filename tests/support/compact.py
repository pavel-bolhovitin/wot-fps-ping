# -*- coding: utf-8 -*-
"""A trace made short: the same story in fewer lines and seconds, for tests/traces/ (tools/trace_compact.py).

A real trace is long and mostly the same: a frame's callback 180 times a second, an update every 0.2 s with about the
same values, minutes of a battle in which nothing happens to the mod. The short trace keeps:
- every line that is not part of the loop: the game's events, the mod's state changes, its messages;
- the loop (the updates and what goes with them) in windows around what is worth seeing: those lines, the start of a
  battle, a ping out of the ordinary (0, 1, 999, a jump), the frame rate crossing LOW_FPS, a hitch (an update late),
  a change of replay or replay speed, the first lag episodes and the longest one.
It leaves out:
- the frames' callbacks: the update's frames field keeps their count, so the trace is one of level CALLS;
- the updates between the windows. The time after a cut goes on from the last update before it, so each update kept
  keeps its real interval and frame count, and the callback chain goes on: the cut is invisible to a play back
  (scenario.fromTrace);
- the silence (no lines for long: the hangar) shortened to SILENCE seconds.
"""
import math
import re

from tests.support import trace as tracing

# Windows: seconds kept before and after a line worth seeing; after the vehicle is ready (the start of a battle).
BEFORE = 1.0
AFTER = 2.0
START_AFTER = 5.0
# Silence longer than this is shortened to it (seconds).
SILENCE = 5.0
# Worth seeing: a ping change of this much (ms) or one of these values (None: no ping, statPing gave 999); the frame
# rate crossing LOW_FPS; an update more than HITCH seconds after the one before, by both clocks (a long frame: a hitch,
# a replay's seek; not a slow replay); a replay's speed changing to another power of 2, measured over SPEED_SPAN seconds.
PING_JUMP = 30.0
PING_ODD = (None, 0, 1)
LOW_FPS = 60.0
HITCH = 0.3
SPEED_SPAN = 0.5
# Lag episodes kept: the first ones, and the longest.
LAG_EPISODES = 2

# The loop's lines: (kind, name).
LOOP = frozenset([
    ('in', 'BigWorld.callback'), ('out', 'BigWorld.callback'), ('out', 'BigWorld.cancelCallback'),
    ('out', 'BigWorld.statPing'), ('out', 'BigWorld.statLagDetected'), ('out', 'BattleReplay.g_replayCtrl.isPlaying'),
    ('out', 'BattleReplay.g_replayCtrl'), ('mod', 'update'), ('mod', 'graphs'), ('mod', 'lamp'),
])
_FRAME = re.compile(r'(^| )name=frame( |$)')
_LEVEL = re.compile(r' level=\d+ ')


class Line(object):
    # A trace line: its times, kind, name, the text after the times, and the lines of its traceback.

    def __init__(self, text):
        parts = text.split(' ', 4)
        self.time = float(parts[0])
        self.gameTime = float(parts[1])
        self.kind = parts[2]
        self.name = parts[3]
        self.rest = text.split(' ', 2)[2]
        self._fieldsText = parts[4] if len(parts) > 4 else ''
        self.extra = []
        self._fields = None

    @property
    def fields(self):
        if self._fields is None:
            self._fields = {} if self.kind == 'log' else tracing.fields(self._fieldsText)
        return self._fields

    def isLoop(self):
        return (self.kind, self.name) in LOOP

    def isFrame(self):
        return self.name == 'BigWorld.callback' and _FRAME.search(self.rest) is not None

    def text(self, time, gameTime):
        return ['%.4f %.4f %s' % (time, gameTime, self.rest)] + self.extra


def read(lines):
    # (header lines, Lines) of a trace's lines.
    headers, items = [], []
    for text in lines:
        text = text.rstrip('\r\n')
        if text.startswith('  | '):
            if items:
                items[-1].extra.append(text)
        elif text.startswith('#'):
            headers.append(text)
        elif text.strip():
            items.append(Line(text))
    return headers, items


def compact(lines, name='trace'):
    # The short trace of a trace's lines: its lines.
    headers, items = read(lines)
    total = len(items)
    seconds = items[-1].time - items[0].time if items else 0.0
    items = [item for item in items if not item.isFrame()]
    windows = _merge(_wanted(items))
    keep = [not item.isLoop() or _inside(windows, item.time) for item in items]
    shifts = _cuts(items, keep)
    result = []
    wallShift = gameShift = 0.0
    kept = []
    for index, item in enumerate(items):
        if index in shifts:
            wallShift += shifts[index][0]
            gameShift += shifts[index][1]
        if keep[index]:
            kept.append((item, item.time - wallShift, item.gameTime - gameShift))
    kept = _shortenSilence(kept)
    for item, time, gameTime in kept:
        result.extend(item.text(time, gameTime))
    keptSeconds = kept[-1][1] - kept[0][1] if kept else 0.0
    out = [_LEVEL.sub(' level=2 ', header) for header in headers[:1]]
    out.append('# compacted from %s: %d of %d lines (no frames), %.1f of %.1f s' % (
        name, len(kept), total, keptSeconds, seconds))
    return out + result


def _wanted(items):
    # Windows (start, end) around what is worth seeing.
    windows = []

    def around(time, after=AFTER, before=BEFORE):
        windows.append((time - before, time + after))

    for item in items:
        if not item.isLoop():
            around(item.time, START_AFTER if item.name == 'g_playerEvents.onAvatarReady' else AFTER)
    updates = [item for item in items if item.kind == 'mod' and item.name == 'update']
    previous = None
    for update in updates:
        fields = update.fields
        ping, fps = fields.get('ping'), fields.get('fps')
        if ping in PING_ODD:
            around(update.time)
        if previous is not None:
            before = previous.fields
            if isinstance(ping, (int, float)) and isinstance(before.get('ping'), (int, float)) and \
                    abs(ping - before['ping']) >= PING_JUMP:
                around(update.time)
            if fps is not None and before.get('fps') is not None and \
                    (fps < LOW_FPS) != (before['fps'] < LOW_FPS):
                around(update.time)
            if fields.get('n') == before.get('n', -2) + 1 and update.time - previous.time > HITCH and                     update.gameTime - previous.gameTime > HITCH:
                around(update.time)
            if fields.get('replay') != before.get('replay'):
                around(update.time)
        previous = update
    for start, end in _lagEpisodes(updates):
        around(start, 0.0)
        around(end, AFTER, 0.0)
    for time in _speedChanges(updates):
        around(time)
    return windows


def _speedChanges(updates):
    # Times a replay's speed changes, as a power of 2 (0.25x, 0.5x, 1x, 2x ... 16x): the speed from each update over
    # the next SPEED_SPAN seconds of its battle, so that one frame more or less in an update does not count. Out of a
    # replay the game time runs with the wall clock.
    changes = []
    level = None
    for index, update in enumerate(updates):
        if not update.fields.get('replay'):
            level = None
            continue
        end = index
        while end + 1 < len(updates) and updates[end].time - update.time < SPEED_SPAN and                 updates[end + 1].fields.get('n') == updates[end].fields.get('n', -2) + 1:
            end += 1
        wall = updates[end].time - update.time
        game = updates[end].gameTime - update.gameTime
        if wall <= 0 or game <= 0:
            continue
        current = int(round(math.log(game / wall, 2)))
        if level is not None and current != level:
            changes.append(update.time)
        level = current
    return changes


def _lagEpisodes(updates):
    # (start, end) of the lag episodes kept: the first LAG_EPISODES and the longest.
    episodes = []
    start = None
    for update in updates:
        lag = update.fields.get('lag')
        if lag and start is None:
            start = update.time
        elif not lag and start is not None:
            episodes.append((start, update.time))
            start = None
    if start is not None:
        episodes.append((start, updates[-1].time))
    kept = episodes[:LAG_EPISODES]
    if episodes:
        longest = max(episodes, key=lambda episode: episode[1] - episode[0])
        if longest not in kept:
            kept.append(longest)
    return kept


def _merge(windows):
    merged = []
    for start, end in sorted(windows):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _inside(windows, time):
    for start, end in windows:
        if start <= time <= end:
            return True
        if start > time:
            break
    return False


def _cuts(items, keep):
    # The cuts in the loop: {index: (wall seconds, game seconds) taken out before items[index]}. A run of lines left
    # out that holds updates is cut from after the last update kept before it to its own last update, so the next
    # update follows the last one kept after its real interval. keep is changed to match.
    shifts = {}
    index = 0
    lastUpdate = None
    while index < len(items):
        if keep[index]:
            if _isUpdate(items[index]):
                lastUpdate = index
            index += 1
            continue
        end = index
        while end < len(items) and not keep[end]:
            end += 1
        updates = [position for position in range(index, end) if _isUpdate(items[position])]
        if updates and lastUpdate is not None:
            last = updates[-1]
            # Left out: the loop's lines from after the last update kept to the last update in the run; the lines of
            # the loop after it (its callback asked) are kept.
            for position in range(lastUpdate + 1, end):
                keep[position] = position > last or not items[position].isLoop() and keep[position]
            shifts[last + 1] = (items[last].time - items[lastUpdate].time,
                                items[last].gameTime - items[lastUpdate].gameTime)
            # The update left out stands for the one kept before it: a next cut goes on from it.
            lastUpdate = last
        index = end
    return shifts


def _isUpdate(item):
    return item.kind == 'mod' and item.name == 'update'


def _shortenSilence(kept):
    # [(item, time, game time)] with each silence longer than SILENCE shortened to it.
    result = []
    wallShift = gameShift = 0.0
    previous = None
    for item, time, gameTime in kept:
        if previous is not None:
            wall = time - previous[1]
            if wall > SILENCE:
                game = gameTime - previous[2]
                wallShift += wall - SILENCE
                gameShift += game - SILENCE * game / wall
        result.append((item, time - wallShift, gameTime - gameShift))
        previous = (item, time, gameTime)
    return result
