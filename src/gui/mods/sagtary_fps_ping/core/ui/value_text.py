# -*- coding: utf-8 -*-
"""Value texts, "367fps / 290low / 255replay", and the widths of their pieces."""
from gui.mods.sagtary_fps_ping import log
from gui.mods.sagtary_fps_ping.config import (NUMBER_HTML, SEPARATOR_HTML, TEXT_WIDTH_RATIO, TEXT_WIDTHS, UNIT_HTML,
                                              VALUE_MIN_DIGITS)
from gui.mods.sagtary_fps_ping.core.ui.flash_text import PlacedText, SlotText

_DIGITS = u'0123456789'
# Helper texts by their names in the trace.
_UNIT_NAMES = {u'fps': 'fps', u'low': 'low', u'replay': 'replay', u'ms': 'ms', u'/': 'separator'}


def _fmtNumber(value):
    # Whole number, all its digits; "-" for none.
    return u'%.0f' % value if value is not None else u'-'


class TextWidths(object):
    # Widths of the pieces of a value text: each digit of NUMBER_HTML, each helper text of UNIT_HTML with its gap,
    # and SEPARATOR_HTML. Measured once, when the view is created, each on a new text field that is not shown: a
    # text field keeps the textWidth of its first text when the text changes. If any width (of the digits: the
    # widest) is off its TEXT_WIDTHS default by more than TEXT_WIDTH_RATIO, the measuring did not work, and the
    # defaults are used.

    def __init__(self, factory):
        digit, units = TEXT_WIDTHS
        self._digits = dict.fromkeys(_DIGITS, digit)
        self._units = dict(units)
        digits = dict((char, self._measure(factory, NUMBER_HTML % (char * 10)) / 10.0) for char in _DIGITS)
        units = dict((unit, self._measure(factory, SEPARATOR_HTML if unit == u'/' else UNIT_HTML % unit))
                     for unit in self._units)
        # (measured, default) of each width; of the digits only the widest, the one the slots are made of (a font
        # may have a narrower "1").
        pairs = [(max(digits.values()), digit)] + [(units[unit], default) for unit, default in self._units.items()]
        if all(default / TEXT_WIDTH_RATIO <= width <= default * TEXT_WIDTH_RATIO for width, default in pairs):
            self._digits, self._units = digits, units
            log.event('mod', 'textWidths', digit=max(digits.values()),
                      **dict((_UNIT_NAMES[unit], width) for unit, width in units.items()))
        else:
            log.warning('text widths look wrong (digits %s, %s), using the defaults', digits, units)

    @staticmethod
    def _measure(factory, html):
        text = factory.getObject('flash.text.TextField')
        text.autoSize = 'left'
        text.htmlText = html
        return float(text.textWidth)

    def slot(self, digits):
        # Width of a number's slot for this many digits: the widest digit times their count.
        return max(self._digits.values()) * digits

    def unit(self, unit):
        return self._units[unit]


class ValueText(object):
    # One or more values in a Sprite, "367fps / 290low / 255replay": each value a number with small helper text after
    # it, values split by a "/". Each number is right-aligned in a slot for the most digits its value has had
    # (slotDigits, by helper text, kept by the view for the whole game session; at least VALUE_MIN_DIGITS); its helper
    # text and the "/" after it are text fields of their own after the slot, so they stay in place while the numbers
    # change. Its width changes with the helper texts and when a value gets more digits than before, which widens its
    # slot for the rest of the session. The text fields of count values are all made at once, when the view is
    # created: the game's class factory is valid only then (later it is "PyGFxValue is no longer valid"). Fields are
    # set and moved only when they change.

    def __init__(self, factory, filters, widths, count, slotDigits):
        self.sprite = factory.getObject('flash.display.Sprite')
        self._widths = widths
        self._slotDigits = slotDigits
        # (number SlotText, helper PlacedText, "/" PlacedText or None after the last) of each value, shown or not.
        self._fields = []
        for index in range(count):
            fields = [SlotText(factory, filters, widths.slot(VALUE_MIN_DIGITS)), PlacedText(factory, filters)]
            if index < count - 1:
                separator = PlacedText(factory, filters)
                separator.setHtml(SEPARATOR_HTML)
                fields.append(separator)
            for field in fields:
                field.text.visible = False
                self.sprite.addChild(field.text)
            self._fields.append(tuple(fields) if len(fields) == 3 else tuple(fields) + (None,))
        self._shown = 0
        self._values = None
        self._x = None
        self.width = 0.0

    def set(self, values):
        # values: (number or None, helper text) pairs, at most count of them.
        values = tuple((_fmtNumber(number), unit) for number, unit in values)
        if values == self._values:
            return
        self._values = values
        widths = self._widths
        x = 0.0
        for index, (number, unit) in enumerate(values):
            numberField, helperField, separatorField = self._fields[index]
            digits = max(self._slotDigits.get(unit, VALUE_MIN_DIGITS), len(number))
            if digits != self._slotDigits.get(unit, VALUE_MIN_DIGITS):
                log.event('mod', 'slot.widen', unit=_UNIT_NAMES[unit], digits=digits)
            self._slotDigits[unit] = digits
            slot = widths.slot(digits)
            numberField.setWidth(slot)
            numberField.setHtml(NUMBER_HTML % number)
            numberField.place(x)
            x += slot
            helperField.setHtml(UNIT_HTML % unit)
            helperField.place(x)
            x += widths.unit(unit)
            if index < len(values) - 1:
                separatorField.place(x)
                x += widths.unit(u'/')
        self.width = x
        if len(values) != self._shown:
            for index, (numberField, helperField, separatorField) in enumerate(self._fields):
                numberField.text.visible = helperField.text.visible = index < len(values)
                if separatorField is not None:
                    separatorField.text.visible = index < len(values) - 1
            self._shown = len(values)

    def place(self, x):
        # x of the first slot's start.
        if x != self._x:
            self.sprite.x = x
            self._x = x
