# -*- coding: utf-8 -*-
"""Stress: the scenarios with the game's calls doubled, dropped, swapped; failures at any time; random sequences of
the game's calls. Whatever the game does, the invariants hold (scenario.invariants): no error reaches the game, one
line at most, the game's panel or the line always shown, no callbacks left behind."""
import random
import unittest

from tests import support  # noqa: F401
from tests.support import library
from tests.support import trace as tracing
from tests.support.fake_wot import FakeWot
from tests.support.scenario import Player, Scenario, Step, allMutations, withSteps
from tests.support.testcase import WotTestCase


def runScenario(scenario, maxErrors=None):
    # (problems, the mod's warnings and errors) of a scenario played in a FakeWot of its own.
    wot = FakeWot(scenario.fps)
    wot.install()
    try:
        wot.loadMod(traceLevel=3, maxErrors=maxErrors)
        problems = Player(wot, scenario).play()
        messages = tracing.errors(tracing.parse(wot.traceLines()))
        return problems, messages
    finally:
        wot.unloadMod()
        wot.uninstall()
        import shutil
        shutil.rmtree(wot.traceDir, ignore_errors=True)


class StressCase(unittest.TestCase):

    def check(self, scenarios, messagesAllowed=False, maxErrors=None, allowed=()):
        # allowed: messages (their first line) a scenario may log.
        failed = []
        for scenario in scenarios:
            problems, messages = runScenario(scenario, maxErrors)
            messages = [message for message in messages if message.text not in allowed]
            if problems:
                failed.append('%s: %s' % (scenario.name, problems[0]))
            elif messages and not messagesAllowed:
                failed.append('%s: logged %s %s' % (scenario.name, messages[0].name, messages[0].text))
        self.assertEqual([], failed, '%d of %d scenarios failed' % (len(failed), len(scenarios)))


class TestMutations(StressCase):
    # Each game call doubled, each dropped, each pair of neighbours swapped: the mod logs no error.

    def test_battle(self):
        self.check(allMutations(library.battle()))

    def test_two_battles(self):
        self.check(allMutations(library.twoBattles()))

    def test_replay(self):
        self.check(allMutations(library.replay()))

    def test_everything_twice(self):
        for base in library.all():
            scenario = base
            for action in ('init', 'open', 'close', 'ready', 'leave', 'key', 'event', 'fini'):
                scenario = Scenario(scenario.name, [step for original in scenario.steps for step in
                                                    ([original, original] if original.action == action
                                                     else [original])], scenario.fps)
            self.check([scenario.derive('everything-twice', scenario.steps)])


class TestFaults(StressCase):
    # The game fails for a while at some time of a scenario: the mod may log errors, the invariants hold.

    FAULTS = ('statPing', 'statLagDetected', 'callback', 'timeExact', 'registry')

    def faulted(self, base):
        scenarios = []
        for fault in self.FAULTS:
            for start in (0.5, 1.3, 2.0, 4.0, 7.5):
                scenarios.append(withSteps(base, '%s@%.1f' % (fault, start),
                                           [Step(start, 'fault', (fault, True)), Step(start + 1.0, 'fault',
                                                                                     (fault, False))]))
        return scenarios

    def test_api_failures(self):
        for base in library.all():
            self.check(self.faulted(base), messagesAllowed=True)

    def test_api_failures_off_on_first_error(self):
        self.check(self.faulted(library.battle()), messagesAllowed=True, maxErrors=1)

    def test_cancel_does_nothing(self):
        for base in library.all():
            self.check([withSteps(base, 'cancel-ignored', [Step(0.0, 'fault', ('cancelIgnored', True))])])

    def test_freezes_and_slow_clock(self):
        scenarios = []
        for base in library.all():
            scenarios.append(withSteps(base, 'freeze', [Step(2.0, 'freeze', (3.0,)), Step(6.0, 'freeze', (40.0,))]))
            scenarios.append(withSteps(base, 'slow-clock', [Step(0.0, 'set', ({'frameClockRate': 0.25},))]))
            scenarios.append(withSteps(base, 'fps-swings', [Step(2.0, 'set', ({'fps': 15.0},)),
                                                            Step(3.0, 'set', ({'fps': 400.0},)),
                                                            Step(4.0, 'set', ({'fps': 60.0},))]))
            scenarios.append(withSteps(base, 'big-values', [Step(2.0, 'set', ({'ping': 12345.0},)),
                                                            Step(2.0, 'set', ({'fps': 2000.0},)),
                                                            Step(3.0, 'set', ({'fps': 60.0, 'ping': 5.0},))]))
        self.check(scenarios, messagesAllowed=True)

    def test_key_spam(self):
        spam = [Step(2.0 + index / 60.0, 'key', (index % 2 == 0,)) for index in range(120)]
        self.check([withSteps(base, 'key-spam', spam) for base in library.all()])


class TestRandom(StressCase):
    # Random sequences of the game's calls (seeded, so a failure repeats).

    ACTIONS = ('open', 'close', 'ready', 'leave', 'key', 'event', 'set')

    def randomScenario(self, seed):
        rng = random.Random(seed)
        steps = [Step(0.0, 'init', ())]
        time = 0.0
        pages = []
        for _ in range(rng.randint(5, 40)):
            time += rng.choice((0.0, 0.0, 0.01, 0.1, 0.3, 1.0, 2.5))
            action = rng.choice(self.ACTIONS)
            if action == 'open':
                pages.append('p%d' % (len(pages) + 1))
                steps.append(Step(time, 'open', (pages[-1],)))
            elif action == 'close':
                if pages:
                    steps.append(Step(time, 'close', (rng.choice(pages), rng.random() < 0.2)))
            elif action == 'key':
                steps.append(Step(time, 'key', (rng.random() < 0.5,)))
            elif action == 'event':
                steps.append(Step(time, 'event', (rng.choice(('onAccountShowGUI', 'onAvatarBecomePlayer',
                                                              'onArenaCreated', 'onDisconnected')),)))
            elif action == 'set':
                steps.append(Step(time, 'set', (rng.choice(({'ping': rng.choice((5.0, 80.0, 999.0, 250.0))},
                                                            {'lag': rng.random() < 0.5},
                                                            {'replay': rng.random() < 0.5},
                                                            {'speed': rng.choice((0.0, 0.5, 1.0, 4.0))},
                                                            {'fps': rng.choice((20.0, 60.0, 144.0))})),)))
            else:
                steps.append(Step(time, action, ()))
        if rng.random() < 0.7:
            steps.append(Step(time + 0.5, 'fini', ()))
        return Scenario('random-%d' % seed, steps, 60.0)

    def test_random_sequences(self):
        # A page's Flash may go before its panel is disposed (close with flashFirst): the line went with it, removing
        # it fails, which is logged.
        self.check([self.randomScenario(seed) for seed in range(60)], allowed=('removing the line failed',))


class TestRealOrderUnknown(WotTestCase):
    # Orders the game may use and we have not seen yet: each must give the line in battle.

    def test_ready_before_page(self):
        self.wot.init()
        self.wot.avatarReady()
        self.wot.run(0.5)
        page = self.wot.openPage('p1')
        self.wot.run(1.0)
        self.assertEqual(u'60 fps 45 ms 00:00', self.lineText(page))

    def test_new_page_before_old_goes(self):
        self.startBattle('p1')
        self.wot.avatarLeave()
        second = self.wot.openPage('p2')
        self.wot.closePage('p1')
        self.wot.avatarReady()
        self.wot.run(1.0)
        self.assertEqual(1, len(second.flash.layers()))
        self.assertEqual(u'60 fps 45 ms 00:00', self.lineText(second))


if __name__ == '__main__':
    unittest.main()
