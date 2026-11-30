# -*- coding: utf-8 -*-
"""Clock: the local time of the computer in the user's Windows time format, the last part of the line.

- SecondTicker: checked on every frame, gives the local time in the first frame of each second.
- TimeFormat, readTimeFormats: the user's Windows time formats, or 24-hour if they are not understood.
- ClockText: the Flash text field with the time.
"""
import re

from gui.mods.sagtary_fps_ping import log
from gui.mods.sagtary_fps_ping.config import CLOCK_FORMATS, CLOCK_MARKER_HTML, CLOCK_MARKERS, NUMBER_HTML
from gui.mods.sagtary_fps_ping.core.ui.flash_text import PlacedText, escapeHtml

# Parts of a Windows time format picture: text in single quotes, a field of one or two letters, any other character.
_PART = re.compile(u"'[^']*'?|HH?|hh?|mm?|ss?|tt?|.", re.S | re.U)


class SecondTicker(object):
    # Gives the local time once a second, by the computer's clock (the Game's wall clock), so it keeps the real time at
    # any replay speed.

    def __init__(self, game):
        self._game = game
        # The second (wall clock rounded down) given last.
        self._second = None

    def reset(self):
        self._second = None

    def check(self):
        # The local time, a time.struct_time, if a new second began since the last call; else None.
        second = int(self._game.wallClock())
        if second == self._second:
            return None
        self._second = second
        return self._game.localTime(second)


class TimeFormat(object):
    # A Windows time format picture, parsed once: H/HH hours 0-23, h/hh hours 1-12, m/mm minutes, s/ss seconds (two
    # letters: with a leading zero), t/tt the first letter of the AM/PM marker or all of it, text in single quotes as
    # is, any other character as is.

    def __init__(self, picture, markers, seconds=False):
        self._parts = _PART.findall(picture) if isinstance(picture, basestring) else []
        self._markers = markers
        fields = set(part[0] for part in self._parts)
        # Used only with hours and minutes, and seconds where they are wanted.
        self.valid = bool(fields & set('Hh')) and 'm' in fields and (not seconds or 's' in fields)

    def format(self, localTime):
        # (text, isMarker) pieces of localTime, a time.struct_time; pieces of one kind in a row are joined.
        values = {'H': localTime.tm_hour, 'h': localTime.tm_hour % 12 or 12, 'm': localTime.tm_min,
                  's': localTime.tm_sec}
        marker = self._markers[1 if localTime.tm_hour >= 12 else 0]
        pieces = []
        for part in self._parts:
            first = part[0]
            if first in values:
                text, isMarker = (u'%02d' if len(part) == 2 else u'%d') % values[first], False
            elif first == 't':
                text, isMarker = marker[:len(part)] if len(part) == 1 else marker, True
            elif first == u"'":
                text, isMarker = part[1:-1] if len(part) > 1 and part.endswith(u"'") else part[1:], False
            else:
                text, isMarker = part, False
            if not text:
                continue
            if pieces and pieces[-1][1] == isMarker:
                pieces[-1] = (pieces[-1][0] + text, isMarker)
            else:
                pieces.append((text, isMarker))
        return pieces


def _marker(value, default):
    # The user's marker if it is plain ASCII text (empty too: no marker), else the default: the game's font may have
    # no letters for others, such as Korean.
    if isinstance(value, basestring) and all(ord(char) < 128 for char in value):
        return value
    return default


def readTimeFormats(values):
    # (normal, extended) TimeFormat: the user's Windows short and long time formats, or CLOCK_FORMATS if they are
    # missing or not understood. values: Game.timeFormatSettings().
    markers = (_marker(values.get('s1159'), CLOCK_MARKERS[0]), _marker(values.get('s2359'), CLOCK_MARKERS[1]))
    formats = (TimeFormat(values.get('sShortTime'), markers), TimeFormat(values.get('sTimeFormat'), markers, True))
    if all(timeFormat.valid for timeFormat in formats):
        log.event('mod', 'clock.formats', short=values.get('sShortTime'), long=values.get('sTimeFormat'),
                  am=markers[0], pm=markers[1])
        return formats
    if values:
        log.warning('Windows time formats %r, %r not understood, using 24-hour', values.get('sShortTime'),
                    values.get('sTimeFormat'))
    log.event('mod', 'clock.formats', short=CLOCK_FORMATS[0], long=CLOCK_FORMATS[1], am=markers[0], pm=markers[1])
    return TimeFormat(CLOCK_FORMATS[0], markers), TimeFormat(CLOCK_FORMATS[1], markers, True)


class ClockText(PlacedText):
    # The text field with the time, "21:05" or "9:05 PM", with seconds in extended mode. The AM/PM marker is drawn
    # like helper text. It is the last part of the line, so its width is not needed. The text is set only when it
    # changes.

    def __init__(self, factory, filters, formats):
        super(ClockText, self).__init__(factory, filters)
        # (normal, extended) TimeFormat, of readTimeFormats().
        self._formats = formats

    def set(self, localTime, extended):
        # localTime: a time.struct_time, or None for "-".
        if localTime is None:
            self.setHtml(NUMBER_HTML % u'-')
            return
        pieces = self._formats[1 if extended else 0].format(localTime)
        self.setHtml(u''.join((CLOCK_MARKER_HTML if isMarker else NUMBER_HTML) % escapeHtml(text)
                              for text, isMarker in pieces))
