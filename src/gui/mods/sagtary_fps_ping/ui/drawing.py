# -*- coding: utf-8 -*-
"""Helpers for Graphics.drawPath: all the points of a shape in one Flash call."""
import logging

_logger = logging.getLogger('sagtary.fps_ping')

# Flash class names of Vector.<int> and Vector.<Number> as the game's class factory finds them.
_VECTOR_INT = '__AS3__.vec::Vector$int'
_VECTOR_NUMBER = '__AS3__.vec::Vector$double'


def createVectors(factory):
    # Flash vectors for Graphics.drawPath: the commands and the points; None if unavailable.
    try:
        vectors = (factory.getObject(_VECTOR_INT), factory.getObject(_VECTOR_NUMBER))
    except Exception:
        _logger.exception('cannot create Flash vectors for drawPath')
        return None
    return vectors if all(vector is not None for vector in vectors) else None


def refill(vector, values):
    # Replaces the contents of a Flash vector in two calls.
    vector.length = 0
    vector.push(*values)
