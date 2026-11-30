# -*- coding: utf-8 -*-
"""Reading the mod's trace (see log.py for the format): records, and what they tell."""
import ast
import re
from collections import namedtuple

# time and gameTime: seconds; kind: 'in', 'out', 'mod', 'log'; fields: {key: value}; text: a log record's message;
# traceback: its traceback lines.
Record = namedtuple('Record', 'time gameTime kind name fields text traceback')

_FIELD = re.compile(r"""(\w+)=('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|\S+)""")


def value(text):
    if text[:1] in ('"', "'"):
        return ast.literal_eval(text)
    if text in ('True', 'False', 'None'):
        return {'True': True, 'False': False, 'None': None}[text]
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text


def fields(text):
    return dict((key, value(raw)) for key, raw in _FIELD.findall(text))


def parse(lines):
    # Records of trace lines; the header and empty lines are skipped.
    records = []
    for line in lines:
        line = line.rstrip('\r\n')
        if line.startswith('  | '):
            if records:
                records[-1].traceback.append(line[4:])
            continue
        if not line.strip() or line.startswith('#'):
            continue
        parts = line.split(' ', 4)
        if len(parts) < 4:
            raise ValueError('not a trace line: %r' % line)
        rest = parts[4] if len(parts) > 4 else ''
        kind = parts[2]
        records.append(Record(float(parts[0]), float(parts[1]), kind, parts[3],
                              {} if kind == 'log' else fields(rest), rest if kind == 'log' else '', []))
    return records


def read(path):
    with open(path) as f:
        return parse(f)


def header(lines):
    for line in lines:
        if line.startswith('#'):
            return line
    return None


def count(records, kind, name):
    return sum(1 for record in records if record.kind == kind and record.name == name)


def select(records, recordKind=None, recordName=None, **wanted):
    # The records of a kind and name, and with these fields (the parameters' names are not ones of a field).
    return [record for record in records if (recordKind is None or record.kind == recordKind) and
            (recordName is None or record.name == recordName) and
            all(record.fields.get(key) == want for key, want in wanted.items())]


def errors(records):
    return [record for record in records if record.kind == 'log' and record.name in ('error', 'warning')]


# The mod's state changes, compared between a trace and its play back.
STATE_EVENTS = ('battle.start', 'battle.stop', 'view.attach', 'view.forget', 'view.forget.other', 'view.detach',
                'mode', 'reset', 'off', 'shutdown')


def stateEvents(records):
    # (name, fields) of the mod's state changes, in order; without the page ids and counts, which differ in a play back.
    return [(record.name, tuple(sorted((key, val) for key, val in record.fields.items()
                                       if key not in ('page', 'attached', 'updates'))))
            for record in records if record.kind == 'mod' and record.name in STATE_EVENTS]
