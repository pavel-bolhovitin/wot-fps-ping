# -*- coding: utf-8 -*-
"""Simulated Flash objects of a battle page, as the game's Python sees them (PyGFxValue).

- Every object belongs to a Stage, the Flash of one battle page. When the page goes, the stage is invalidated and any
  use of its objects raises FlashError, as the game's "PyGFxValue is no longer valid".
- The class factory makes objects only while the stage is "populating" (the game creates the panel): later it raises.
  A class it does not know gives None, as the game's.
- Properties are kept as set; reading one never set raises AttributeError (a typo in the mod fails the test).
- A TextField's textWidth comes from a simple font model of its first htmlText (the game's text field keeps the width
  of its first text), or 0 when the stage measures nothing (Stage.measure = False).
- Graphics calls are recorded since the last clear(): Graphics.calls.
"""
import re

KNOWN_CLASSES = ('flash.display.Sprite', 'flash.display.Shape', 'flash.display.MovieClip', 'flash.text.TextField',
                 'flash.filters.DropShadowFilter', '__AS3__.vec::Vector$int', '__AS3__.vec::Vector$double')
_DEFAULTS = {
    'flash.display.Sprite': {'x': 0.0, 'y': 0.0, 'visible': True, 'mouseEnabled': True, 'mouseChildren': True},
    'flash.display.MovieClip': {'x': 0.0, 'y': 0.0, 'visible': True},
    'flash.display.Shape': {'x': 0.0, 'y': 0.0, 'visible': True},
    'flash.text.TextField': {'x': 0.0, 'y': 0.0, 'visible': True, 'width': 100.0, 'height': 100.0,
                             'htmlText': u'', 'selectable': True, 'autoSize': 'none', 'filters': []},
    'flash.filters.DropShadowFilter': {},
}
_VECTORS = ('__AS3__.vec::Vector$int', '__AS3__.vec::Vector$double')
_FONT = re.compile(r'<font[^>]*?size="(\d+)"[^>]*>(.*?)</font>', re.S)
_TAG = re.compile(r'<[^>]+>')
_ENTITY = re.compile(r'&\w+;')


class FlashError(RuntimeError):
    pass


def textWidth(html):
    # Width of an htmlText by the font model: each character size * 0.55 px, a space size * 0.25; text outside a
    # <font size> is size 12.
    width = 0.0
    position = 0
    pieces = []
    for match in _FONT.finditer(html):
        pieces.append((12, html[position:match.start()]))
        pieces.append((int(match.group(1)), match.group(2)))
        position = match.end()
    pieces.append((12, html[position:]))
    for size, text in pieces:
        text = _ENTITY.sub(u'x', _TAG.sub(u'', text))
        width += sum(size * (0.25 if char == u' ' else 0.55) for char in text)
    return width


class Stage(object):
    # The Flash of one battle page.

    def __init__(self, name='page'):
        self.name = name
        self.valid = True
        self.populating = False
        self.measure = True
        # Every object made on it, by the factory or by the page itself.
        self.objects = []
        self.accessCount = 0

    def invalidate(self):
        self.valid = False

    def check(self):
        self.accessCount += 1
        if not self.valid:
            raise FlashError('PyGFxValue is no longer valid (%s)' % self.name)

    def make(self, className):
        obj = FlashObject(self, className)
        self.objects.append(obj)
        return obj


class Graphics(object):
    # flash.display.Graphics: every call is recorded, as (method, args...), since the last clear().

    def __init__(self, owner):
        self._owner = owner
        self.calls = []

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)

        def method(*args):
            self._owner._stage.check()
            if name == 'clear':
                self.calls = []
            self.calls.append((name,) + tuple(list(arg._items) if isinstance(arg, FlashObject) and
                                              arg._items is not None else arg for arg in args))
        return method


class FlashObject(object):

    def __init__(self, stage, className):
        object.__setattr__(self, '_stage', stage)
        object.__setattr__(self, '_className', className)
        object.__setattr__(self, '_props', dict(_DEFAULTS.get(className, {})))
        object.__setattr__(self, '_children', [])
        object.__setattr__(self, '_parent', None)
        object.__setattr__(self, '_graphics', None)
        object.__setattr__(self, '_firstHtml', None)
        object.__setattr__(self, '_items', [] if className in _VECTORS else None)

    def __repr__(self):
        return '<Flash %s>' % self._className

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        self._stage.check()
        if name == 'parent':
            return self._parent
        if name == 'numChildren':
            return len(self._children)
        if name == 'graphics' and self._className in ('flash.display.Shape', 'flash.display.Sprite'):
            if self._graphics is None:
                object.__setattr__(self, '_graphics', Graphics(self))
            return self._graphics
        if name == 'textWidth' and self._className == 'flash.text.TextField':
            if not self._stage.measure or self._firstHtml is None:
                return 0.0
            return textWidth(self._firstHtml)
        if name == 'length' and self._items is not None:
            return len(self._items)
        try:
            return self._props[name]
        except KeyError:
            raise AttributeError('%s has no %s' % (self._className, name))

    def __setattr__(self, name, value):
        self._stage.check()
        if name == 'length' and self._items is not None:
            del self._items[int(value):]
            return
        if name == 'htmlText' and self._firstHtml is None:
            object.__setattr__(self, '_firstHtml', value)
        self._props[name] = value

    def prop(self, name, default=None):
        # A property as set, without the stage check: for the tests' own looking.
        return self._props.get(name, default)

    def children(self):
        return list(self._children)

    def addChild(self, child):
        self._stage.check()
        child._stage.check()
        if child._parent is not None:
            child._parent._children.remove(child)
        object.__setattr__(child, '_parent', self)
        self._children.append(child)
        return child

    def removeChild(self, child):
        self._stage.check()
        if child not in self._children:
            raise FlashError('ArgumentError: the child is not a child of the caller')
        self._children.remove(child)
        object.__setattr__(child, '_parent', None)
        return child

    def push(self, *values):
        self._stage.check()
        self._items.extend(values)
        return len(self._items)


class ClassFactory(object):
    # App.utils.classFactory of the battle page.

    def __init__(self, stage):
        self._stage = stage
        self.made = []

    def getObject(self, className):
        self._stage.check()
        if not self._stage.populating:
            raise FlashError('PyGFxValue is no longer valid (class factory used outside populate)')
        if className not in KNOWN_CLASSES:
            return None
        obj = self._stage.make(className)
        self.made.append(className)
        return obj


class PageFlash(object):
    # The Flash of a battle page: its root with utils.classFactory, and the game's own FPS/ping panel on it.

    def __init__(self, name='page'):
        self.stage = Stage(name)
        self.root = self.stage.make('flash.display.MovieClip')
        utils = self.stage.make('flash.display.MovieClip')
        self.factory = ClassFactory(self.stage)
        utils._props['classFactory'] = self.factory
        self.root._props['utils'] = utils
        self.panel = self.stage.make('flash.display.MovieClip')
        self.panel._props['root'] = self.root
        self.root.addChild(self.panel)

    def layers(self):
        # What others (the mod) put on the page beside the game's panel.
        return [child for child in self.root.children() if child is not self.panel]

    def panelVisible(self):
        return self.panel.prop('visible')
