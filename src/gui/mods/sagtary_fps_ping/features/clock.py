# -*- coding: utf-8 -*-
"""Clock: the local time of the computer in the user's Windows time format, the last part of the line.

- SecondTicker: checked on every frame, gives the local time in the first frame of each second.
- TimeFormat, readTimeFormats: the user's Windows time formats, or 24-hour if they cannot be read.
- ClockText: the Flash text field with the time.
"""
import logging
import re
import time

from gui.mods.sagtary_fps_ping.config import CLOCK_FORMATS, CLOCK_MARKER_HTML, CLOCK_MARKERS, NUMBER_HTML
from gui.mods.sagtary_fps_ping.ui.flash_text import PlacedText, escapeHtml

_logger = logging.getLogger('sagtary.fps_ping')

# Parts of a Windows time format picture: text in single quotes, a field of one or two letters, any other character.
_PART = re.compile(u"'[^']*'?|HH?|hh?|mm?|ss?|tt?|.", re.S | re.U)
# The user's regional settings in the registry, under HKEY_CURRENT_USER: the short time format (no seconds), the long
# one (with seconds), the AM and the PM markers.
_REGISTRY_KEY = r'Control Panel\International'
_REGISTRY_NAMES = ('sShortTime', 'sTimeFormat', 's1159', 's2359')


class SecondTicker(object):
    # Gives the local time once a second, by the computer's clock, so it keeps the real time at any replay speed.

    def __init__(self):
        # The second (time.time() rounded down) given last.
        self._second = None

    def reset(self):
        self._second = None

    def check(self):
        # The local time, a time.struct_time, if a new second began since the last call; else None.
        second = int(time.time())
        if second == self._second:
            return None
        self._second = second
        return time.localtime(second)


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


def _readRegistry():
    # {name: value} of the _REGISTRY_NAMES that exist.
    import _winreg
    values = {}
    key = _winreg.OpenKey(_winreg.HKEY_CURRENT_USER, _REGISTRY_KEY)
    try:
        for name in _REGISTRY_NAMES:
            try:
                values[name] = _winreg.QueryValueEx(key, name)[0]
            except EnvironmentError:
                pass
    finally:
        _winreg.CloseKey(key)
    return values


def _marker(value, default):
    # The user's marker if it is plain ASCII text (empty too: no marker), else the default: the game's font may have
    # no letters for others, such as Korean.
    if isinstance(value, basestring) and all(ord(char) < 128 for char in value):
        return value
    return default


def readTimeFormats():
    # (normal, extended) TimeFormat: the user's Windows short and long time formats, or CLOCK_FORMATS if they cannot
    # be read or are not understood.
    try:
        values = _readRegistry()
    except Exception:
        _logger.exception('cannot read the Windows time format, using 24-hour')
        values = {}
    markers = (_marker(values.get('s1159'), CLOCK_MARKERS[0]), _marker(values.get('s2359'), CLOCK_MARKERS[1]))
    formats = (TimeFormat(values.get('sShortTime'), markers), TimeFormat(values.get('sTimeFormat'), markers, True))
    if all(timeFormat.valid for timeFormat in formats):
        return formats
    if values:
        _logger.warning('Windows time formats %r, %r not understood, using 24-hour', values.get('sShortTime'),
                        values.get('sTimeFormat'))
    return TimeFormat(CLOCK_FORMATS[0], markers), TimeFormat(CLOCK_FORMATS[1], markers, True)


class ClockText(PlacedText):
    # The text field with the time, "21:05" or "9:05 PM", with seconds in extended mode. The AM/PM marker is drawn
    # like helper text. It is the last part of the line, so its width is not needed. The formats are read when it is
    # created; the text is set only when it changes.

    def __init__(self, factory, filters):
        super(ClockText, self).__init__(factory, filters)
        # (normal, extended) TimeFormat.
        self._formats = readTimeFormats()

    def set(self, localTime, extended):
        # localTime: a time.struct_time, or None for "-".
        if localTime is None:
            self.setHtml(NUMBER_HTML % u'-')
            return
        pieces = self._formats[1 if extended else 0].format(localTime)
        self.setHtml(u''.join((CLOCK_MARKER_HTML if isMarker else NUMBER_HTML) % escapeHtml(text)
                              for text, isMarker in pieces))
