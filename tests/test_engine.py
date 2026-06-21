"""Engine smoke tests: chip conservation and betting termination."""

import random

from terminalpoker.game import Game, GameConfig
from terminalpoker.player import Action, Decision


class HeadlessUI:
    """A non-interactive UI that auto-plays the human with a simple policy."""

    def __init__(self, rng):
        self.rng = rng

    def render(self, game, reveal_all=False, message=""):
        pass

    def human_decision(self, game, player, to_call, min_raise):
        # Cheap, varied policy: check/call small, occasionally fold/raise.
        roll = self.rng.random()
        if to_call == 0:
            if roll < 0.2 and player.stack > min_raise:
                return Decision(Action.BET, game.current_bet + min_raise)
            return Decision(Action.CHECK)
        if to_call >= player.stack:
            return Decision(Action.CALL, game.current_bet) if roll < 0.5 else Decision(Action.FOLD)
        if roll < 0.15:
            return Decision(Action.FOLD)
        if roll < 0.25 and player.stack > to_call + min_raise:
            return Decision(Action.RAISE, game.current_bet + min_raise)
        return Decision(Action.CALL, game.current_bet)

    def announce(self, *a, **k): pass
    def show_action(self, *a, **k): pass
    def show_street(self, *a, **k): pass
    def show_showdown(self, *a, **k): pass
    def show_winners(self, *a, **k): pass
    def hand_over(self, *a, **k): pass


def test_chip_conservation_many_hands():
    for seed in range(15):
        rng = random.Random(seed)
        ui = HeadlessUI(rng)
        config = GameConfig(starting_stack=1000, num_ai=4, seed=seed)
        game = Game(config, ui)
        total = sum(p.stack for p in game.players)

        hands = 0
        while len(game.players_with_chips()) > 1 and hands < 150:
            game.play_hand()
            hands += 1
            # No chips created or destroyed.
            assert sum(p.stack for p in game.players) == total, (
                f"seed={seed} hand={hands} chips changed")
            # No negative stacks.
            assert all(p.stack >= 0 for p in game.players)
            # Pot fully distributed.
            assert game.pot_total == 0


def test_two_player_endgame():
    rng = random.Random(7)
    ui = HeadlessUI(rng)
    config = GameConfig(starting_stack=200, num_ai=1, seed=7)
    game = Game(config, ui)
    total = sum(p.stack for p in game.players)
    hands = 0
    while len(game.players_with_chips()) > 1 and hands < 500:
        game.play_hand()
        hands += 1
        assert sum(p.stack for p in game.players) == total
    # Someone should eventually win all the chips.
    assert len(game.players_with_chips()) == 1
