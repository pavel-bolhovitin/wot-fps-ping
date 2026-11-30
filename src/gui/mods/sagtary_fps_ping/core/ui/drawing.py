# -*- coding: utf-8 -*-
"""Helpers for Graphics.drawPath: all the points of a shape in one Flash call."""
# Flash class names of Vector.<int> and Vector.<Number> as the game's class factory finds them.
_VECTOR_INT = '__AS3__.vec::Vector$int'
_VECTOR_NUMBER = '__AS3__.vec::Vector$double'


def createVectors(factory):
    # Flash vectors for Graphics.drawPath: the commands and the points. The factory gives None for a class it does
    # not find: an error now, not at the first drawing.
    vectors = (factory.getObject(_VECTOR_INT), factory.getObject(_VECTOR_NUMBER))
    if None in vectors:
        raise RuntimeError('no Flash vectors for drawPath')
    return vectors


def refill(vector, values):
    # Replaces the contents of a Flash vector in two calls.
    vector.length = 0
    vector.push(*values)
