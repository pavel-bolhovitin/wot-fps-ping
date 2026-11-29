# -*- coding: utf-8 -*-
"""Flash text fields used by the parts of the view."""
import logging

from gui.mods.sagtary_fps_ping.config import TEXT_SHADOW

_logger = logging.getLogger('sagtary.fps_ping')

# The empty space a Flash text field keeps around its text.
GUTTER = 2
# Height of a slot's text field: more than a line of the 15 px numbers with the gutters.
_SLOT_HEIGHT = 30


def createShadow(factory):
    # Our own text shadow, a DropShadowFilter with the TEXT_SHADOW settings; None if it cannot be made.
    try:
        shadow = factory.getObject('flash.filters.DropShadowFilter')
        if shadow is None:
            return None
        (shadow.distance, shadow.angle, shadow.color, shadow.alpha, blur, shadow.strength,
         shadow.quality) = TEXT_SHADOW
        shadow.blurX = shadow.blurY = blur
        return shadow
    except Exception:
        _logger.exception('cannot create the text shadow, using the game panel one')
        return None


def createText(factory, filters, autoSize='left'):
    # autoSize 'left': the field fits its text and grows to the right; 'none': the field keeps the size it is given.
    text = factory.getObject('flash.text.TextField')
    text.selectable = False
    text.autoSize = autoSize
    if filters is not None:
        text.filters = filters
    return text


def escapeHtml(text):
    return text.replace(u'&', u'&amp;').replace(u'<', u'&lt;').replace(u'>', u'&gt;')


class PlacedText(object):
    # A text field placed by the x of its text; the text and x are set only when they change.

    def __init__(self, factory, filters, autoSize='left'):
        self.text = createText(factory, filters, autoSize)
        self._html = None
        self._x = None

    def setHtml(self, html):
        if html != self._html:
            self._html = html
            self.text.htmlText = html

    def place(self, x):
        # x of the text itself; the field starts a gutter before it.
        if x != self._x:
            self.text.x = x - GUTTER
            self._x = x


class SlotText(PlacedText):
    # A text field of a fixed width, a slot, with its text right-aligned in it, like the game's own panel's values:
    # the text's right edge stays at the slot's end whatever its width. place(x) takes the slot's start.

    def __init__(self, factory, filters, width):
        super(SlotText, self).__init__(factory, filters, 'none')
        self._width = None
        self.setWidth(width)
        # Set, not left to Flash's default size: the field does not fit its text, so it must be taller than a line.
        self.text.height = _SLOT_HEIGHT

    def setWidth(self, width):
        # The slot's width; set only when it changes.
        if width != self._width:
            self._width = width
            self.text.width = width + 2 * GUTTER

    def setHtml(self, html):
        super(SlotText, self).setHtml(u'<p align="right">%s</p>' % html)
