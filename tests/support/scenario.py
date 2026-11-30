# -*- coding: utf-8 -*-
"""Scenarios: what the game does and when, played against the mod in a FakeWot; made by hand or from a real trace;
changed by mutations for the stress tests; checked by the invariants on every frame.

A scenario is a list of Steps (time in seconds from its start, action, args), played in order of time. Actions:
- 'init', 'fini': the game starts and stops the mod;
- 'open' key / 'close' key [flashFirst [flashStays]]: the game makes / disposes a battle page's panel (key: any name;
  see FakeWot.closePage);
- 'ready' / 'leave': g_playerEvents.onAvatarReady / onAvatarBecomeNonPlayer;
- 'event' name: another player event;
- 'key' isDown: the extended info key;
- 'set' {name: value}: FakeWot values: 'ping', 'lag', 'replay' (playing), 'replayPing', 'replayLag', 'replayFps',
  'fps' (frame rate), 'speed' (replay speed), 'frameClockRate';
- 'fault' name, on: a FakeWot fault ('statPing', 'cancelIgnored', ...) on or off;
- 'freeze' seconds: one frame that long.
"""
from collections import namedtuple

from tests.support import trace as tracing

Step = namedtuple('Step', 'time action args')

# Steps that are things the game does (the rest set the simulated world).
GAME_ACTIONS = ('init', 'fini', 'open', 'close', 'ready', 'leave', 'event', 'key')


class Scenario(object):

    def __init__(self, name, steps, fps=120.0):
        self.name = name
        self.fps = fps
        # Stable sort: steps at one time keep their order.
        self.steps = sorted(steps, key=lambda step: step.time)

    def __repr__(self):
        return '<Scenario %s, %d steps>' % (self.name, len(self.steps))

    def derive(self, name, steps):
        return Scenario('%s/%s' % (self.name, name), steps, self.fps)

    def duration(self):
        return self.steps[-1].time if self.steps else 0.0

    def gameSteps(self, action=None):
        return [index for index, step in enumerate(self.steps)
                if step.action in GAME_ACTIONS and (action is None or step.action == action)]


def steps(*rows):
    # Steps from (time, action, args...) rows.
    return [Step(row[0], row[1], tuple(row[2:])) for row in rows]


# Playing.

class Player(object):
    # Plays a scenario against a FakeWot with the mod loaded, checking the invariants after every step and frame.

    def __init__(self, wot, scenario, check=True):
        self.wot = wot
        self.scenario = scenario
        self.fps = scenario.fps
        self.problems = []
        self.elapsed = 0.0
        self._check = check
        if check:
            wot.sim.afterFrame.append(self.checkNow)

    def play(self, tail=1.0):
        for step in self.scenario.steps:
            self.runUntil(step.time)
            self.apply(step)
            if self._check:
                self.checkNow('after %s %s at %.2f' % (step.action, step.args, step.time))
        self.runUntil(self.scenario.duration() + tail)
        return self.problems

    def runUntil(self, time):
        frameTime = 1.0 / self.fps
        while self.elapsed + frameTime <= time + 1e-9:
            self.wot.sim.frame(frameTime)
            self.elapsed += frameTime

    def apply(self, step):
        wot, args = self.wot, step.args
        action = step.action
        if action == 'init':
            wot.init()
        elif action == 'fini':
            wot.fini()
        elif action == 'open':
            wot.openPage(args[0])
        elif action == 'close':
            if args[0] in wot.pages and wot.pages[args[0]].open:
                wot.closePage(args[0], *args[1:])
        elif action == 'ready':
            wot.avatarReady()
        elif action == 'leave':
            wot.avatarLeave()
        elif action == 'event':
            wot.fire(args[0])
        elif action == 'key':
            wot.extendedKey(args[0])
        elif action == 'set':
            self._set(args[0])
        elif action == 'fault':
            name, on = args
            if name == 'cancelIgnored':
                wot.sim.cancelIgnored = on
            elif on:
                wot.faults.add(name)
            else:
                wot.faults.discard(name)
        elif action == 'freeze':
            wot.sim.frame(args[0])
            self.elapsed += args[0]
        else:
            raise ValueError('unknown action %r' % action)

    def _set(self, values):
        wot = self.wot
        for name, value in values.items():
            if name == 'ping':
                wot.ping = value
            elif name == 'lag':
                wot.lag = value
            elif name == 'replay':
                wot.replay.playing = value
            elif name == 'replayPing':
                wot.replay.recordedPing = value
            elif name == 'replayLag':
                wot.replay.recordedLag = value
            elif name == 'replayFps':
                wot.replay.recordedFps = value
            elif name == 'fps':
                self.fps = value
            elif name == 'speed':
                wot.sim.speed = value
            elif name == 'frameClockRate':
                wot.sim.frameClockRate = value
            else:
                raise ValueError('unknown value %r' % name)

    def checkNow(self, where=None):
        for problem in invariants(self.wot):
            text = '%s (%s, frame %d)' % (problem, where or 'frame', self.wot.sim.frameNo)
            if not self.problems or self.problems[-1] != text:
                self.problems.append(text)


def invariants(wot):
    # What must hold in any state, whatever the game does: problems found.
    from gui.mods.sagtary_fps_ping import config
    problems = []
    if wot.errors:
        problems.append('an error reached the game: %s' % wot.errors[-1].strip().splitlines()[-1])
    hooks = wot.mod._hooks if wot.mod is not None else None
    on = hooks is not None and hooks.boundary.isOn
    newest = list(wot.pages.values())[-1] if wot.pages else None
    for page in wot.openPages():
        layers = page.flash.layers()
        visible = page.flash.panelVisible()
        if len(layers) > 1:
            problems.append('page %s: %d lines' % (page.key, len(layers)))
        if layers and visible and config.HIDE_GAME_PANEL:
            problems.append('page %s: the line and the game panel both shown' % page.key)
        if not layers and not visible:
            problems.append('page %s: no panel at all (game panel hidden, no line)' % page.key)
        # A page older than the newest one is one the game was to dispose: the mod let go of it, its line goes with
        # it. Only the newest page must be left clean when the mod is off.
        if not on and page is newest and (layers or not visible):
            problems.append('page %s: the mod is off but its line is there' % page.key)
        # On the newest page the line is there exactly while the view is on it.
        if page is newest and hooks is not None and hooks.app is not None:
            viewPage = hooks.app.view._page
            viewOnIt = viewPage is not None and viewPage.id == id(page.panel)
            if layers and not viewOnIt:
                problems.append('page %s: a line the view has let go of' % page.key)
            if viewOnIt and not layers:
                problems.append('page %s: the view is on it but there is no line' % page.key)
    # The screen: every page whose Flash is still there, also one disposed (the battle interface reloaded) or made
    # again under its key. One line at most on it, none on a page disposed.
    alive = [page for page in wot.allPages if page.flash.stage.valid]
    lines = sum(len(page.flash.layers()) for page in alive)
    if lines > 1:
        problems.append('%d lines on the screen' % lines)
    for page in alive:
        if not page.open and page.flash.layers():
            problems.append('page %s: disposed, but its line is still there' % page.key)
    if not wot.sim.cancelIgnored:
        if wot.sim.pending() > 3:
            problems.append('%d callbacks wait (at most frame, update, graphs)' % wot.sim.pending())
        if not on and wot.sim.pending():
            problems.append('the mod is off but %d callbacks wait' % wot.sim.pending())
    if len(wot.keyListeners()) > 1:
        problems.append('%d key listeners' % len(wot.keyListeners()))
    if hooks is not None and hooks.app is not None and not hooks.app.battle.running and wot.sim.pending() and \
            not wot.sim.cancelIgnored:
        problems.append('no battle but %d callbacks wait' % wot.sim.pending())
    return problems


# Scenarios from traces.

# An update interval of one frame longer than this (seconds) is played as that frame.
FREEZE = 0.25


def fromTrace(records, name='trace', fps=None, maxFps=None):
    # The scenario of a trace: what the game did and when, the values it gave and the frame rate (at most maxFps: fewer
    # frames to play where the frame rate does not matter). Times from the first record. A trace file of a battle alone
    # (it begins with the mod's state, not with init) begins with init, and with the battle started if it was.
    highest = maxFps or 1000.0
    found = []
    pages = {}
    lastUpdate = None
    rates = []
    first = records[0].time if records else 0.0
    if records and not any(record.kind == 'in' and record.name == 'init' for record in records):
        found.append(Step(0.0, 'init', ()))
        # Pages of the files before: disposed here, made before.
        made = set()
        for record in records:
            page = record.fields.get('page')
            if record.kind == 'in' and record.name == 'DebugPanel._populate':
                made.add(page)
            elif record.kind == 'in' and record.name == 'DebugPanel._dispose' and page not in made:
                made.add(page)
                found.append(Step(0.0, 'open', (pages.setdefault(page, 'p%d' % (len(pages) + 1)),)))
        state = [record for record in records[:3] if record.kind == 'mod' and record.name == 'state']
        if state and state[0].fields.get('battle'):
            found.append(Step(0.0, 'ready', ()))
    for record in records:
        t = record.time - first
        if record.kind == 'in':
            if record.name == 'init':
                found.append(Step(t, 'init', ()))
            elif record.name == 'fini':
                found.append(Step(t, 'fini', ()))
            elif record.name == 'DebugPanel._populate':
                key = pages.setdefault(record.fields.get('page'), 'p%d' % (len(pages) + 1))
                found.append(Step(t, 'open', (key,)))
            elif record.name == 'DebugPanel._dispose':
                key = pages.setdefault(record.fields.get('page'), 'p%d' % (len(pages) + 1))
                found.append(Step(t, 'close', (key,)))
            elif record.name == 'g_playerEvents.onAvatarReady':
                found.append(Step(t, 'ready', ()))
            elif record.name == 'g_playerEvents.onAvatarBecomeNonPlayer':
                found.append(Step(t, 'leave', ()))
            elif record.name.startswith('g_playerEvents.'):
                found.append(Step(t, 'event', (record.name.split('.', 1)[1],)))
            elif record.name == 'GameEvent.SHOW_EXTENDED_INFO':
                found.append(Step(t, 'key', (record.fields.get('isDown'),)))
        elif record.kind == 'out':
            # A value read is set just before its read.
            values = _readValues(record)
            if values:
                found.append(Step(max(0.0, t - 0.01), 'set', (values,)))
        elif record.kind == 'mod' and record.name == 'update':
            # The time since the update before, in the same battle (a rewound replay starts the update numbers and
            # the game time again): the game speed in it and the frame rate, or one frame that long (a freeze: the
            # battle loading, a replay's seek).
            if lastUpdate is not None and record.time > lastUpdate.time and \
                    record.fields.get('n', 0) > lastUpdate.fields.get('n', 0) and \
                    record.gameTime >= lastUpdate.gameTime:
                frames = record.fields.get('frames') or 0
                wall = record.time - lastUpdate.time
                values = {'speed': round((record.gameTime - lastUpdate.gameTime) / wall, 2)}
                at = lastUpdate.time - first
                if frames == 1 and wall > FREEZE:
                    found.append(Step(at, 'set', (values,)))
                    found.append(Step(at, 'freeze', (wall,)))
                else:
                    if frames:
                        values['fps'] = max(min(10.0, highest), min(highest, round(frames / wall)))
                        rates.append(values['fps'])
                    found.append(Step(at, 'set', (values,)))
            lastUpdate = record
    scenario = Scenario(name, found, min(highest, fps or (sorted(rates)[len(rates) // 2] if rates else 120.0)))
    return scenario


def _readValues(record):
    fields = record.fields
    if record.name == 'BigWorld.statPing':
        return {'ping': fields.get('value')}
    if record.name == 'BigWorld.statLagDetected':
        return {'lag': fields.get('value')}
    if record.name == 'BattleReplay.g_replayCtrl.isPlaying':
        return {'replay': fields.get('value')}
    if record.name == 'BattleReplay.g_replayCtrl':
        return {'replayPing': fields.get('ping'), 'replayLag': fields.get('isLaggingNow'),
                'replayFps': fields.get('fps')}
    return None


def stateEvents(wot):
    return tracing.stateEvents(tracing.parse(wot.traceLines()))


# Mutations: a scenario changed the way the game might also behave, or misbehave.

def duplicated(scenario, action):
    # Each step of action twice in a row.
    result = []
    for step in scenario.steps:
        result.append(step)
        if step.action == action:
            result.append(step)
    return scenario.derive('twice-' + action, result)


def dropped(scenario, index):
    # Without the game step at index (of gameSteps()).
    step = scenario.steps[index]
    return scenario.derive('without-%s-%s@%.2f' % (step.action, '-'.join(map(str, step.args)), step.time),
                           scenario.steps[:index] + scenario.steps[index + 1:])


def swapped(scenario, first, second):
    # Two game steps' places swapped: each happens at the other's time.
    a, b = scenario.steps[first], scenario.steps[second]
    result = list(scenario.steps)
    result[first] = Step(b.time, a.action, a.args)
    result[second] = Step(a.time, b.action, b.args)
    return scenario.derive('swap-%s-%s@%.2f' % (a.action, b.action, a.time), result)


def shifted(scenario, index, delta):
    step = scenario.steps[index]
    result = list(scenario.steps)
    result[index] = Step(max(0.0, step.time + delta), step.action, step.args)
    return scenario.derive('shift-%s@%.2f%+.2f' % (step.action, step.time, delta), result)


def withSteps(scenario, name, extra):
    return scenario.derive(name, list(scenario.steps) + list(extra))


def allMutations(scenario):
    # Every single mutation: each game action twice, each game step dropped, each pair of neighbour game steps swapped.
    game = scenario.gameSteps()
    actions = sorted(set(scenario.steps[index].action for index in game))
    mutations = [duplicated(scenario, action) for action in actions]
    mutations += [dropped(scenario, index) for index in game]
    mutations += [swapped(scenario, first, second) for first, second in zip(game, game[1:])]
    return mutations
