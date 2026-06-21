"""AI opponent decision-making based on Monte Carlo equity estimation."""

from __future__ import annotations

import os
import random
from typing import List, Optional

from .cards import Card, Rank, Suit
from .evaluator import evaluate_seven
from .player import Action, Decision, Player

_FULL_DECK = [Card(r, s) for s in Suit for r in Rank]

# Optional cap on Monte Carlo iterations (e.g. for fast test runs).
_ITER_CAP = int(os.environ.get("TERMINALPOKER_MC_ITERS", "0")) or None


def estimate_equity(
    hole: List[Card],
    board: List[Card],
    n_opponents: int,
    rng: random.Random,
    iterations: int = 250,
) -> float:
    """Monte Carlo estimate of the probability our hand wins/ties at showdown.

    Deals random opponent hands and the remaining board many times and counts
    how often we end up with the best hand (splitting credit for ties).
    """
    if n_opponents <= 0:
        return 1.0

    if _ITER_CAP is not None:
        iterations = min(iterations, _ITER_CAP)

    known = set(hole) | set(board)
    available = [c for c in _FULL_DECK if c not in known]

    wins = 0.0
    needed_board = 5 - len(board)

    for _ in range(iterations):
        rng.shuffle(available)
        idx = 0
        opp_hands = []
        for _ in range(n_opponents):
            opp_hands.append(available[idx:idx + 2])
            idx += 2
        sim_board = board + available[idx:idx + needed_board]
        idx += needed_board

        my_rank = evaluate_seven(hole + sim_board)
        best_opp = None
        for oh in opp_hands:
            r = evaluate_seven(oh + sim_board)
            if best_opp is None or r.key > best_opp.key:
                best_opp = r

        if best_opp is None or my_rank.key > best_opp.key:
            wins += 1.0
        elif my_rank.key == best_opp.key:
            wins += 0.5

    return wins / iterations


def decide(
    player: Player,
    board: List[Card],
    to_call: int,
    pot: int,
    min_raise: int,
    big_blind: int,
    n_active_opponents: int,
    rng: random.Random,
) -> Decision:
    """Pick an action for an AI player.

    Combines a Monte Carlo equity estimate with pot odds and the bot's
    personality (aggression / tightness / bluff frequency).
    """
    # Fewer iterations preflop (cheap, noisy is fine), more as the board fills.
    iters = 120 if not board else 200
    equity = estimate_equity(player.hole, board, max(1, n_active_opponents), rng, iters)

    # Personality-adjusted "effective" equity.
    adj = equity + (player.aggression - 0.5) * 0.06 - (player.tightness - 0.5) * 0.05
    adj = max(0.0, min(1.0, adj))

    call_cost = min(to_call, player.stack)
    pot_after_call = pot + call_cost
    pot_odds = call_cost / pot_after_call if pot_after_call > 0 else 0.0

    bluffing = rng.random() < player.bluff and to_call <= big_blind * 2

    # --- Decide whether to put more money in (raise) ---
    raise_threshold = 0.62 - player.aggression * 0.12
    wants_to_raise = adj >= raise_threshold or bluffing

    def make_raise() -> Decision:
        # Size the raise relative to the pot, scaled by aggression & strength.
        sizing = 0.5 + player.aggression * 0.6 + (adj - 0.5)
        sizing = max(0.4, min(1.4, sizing))
        target = to_call + max(min_raise, int((pot + to_call) * sizing))
        target = max(target, to_call + min_raise)
        if target >= player.stack:
            return Decision(Action.ALL_IN, player.stack)
        return Decision(Action.RAISE, target)

    # No bet to call: we can check or bet.
    if to_call == 0:
        if wants_to_raise and player.stack > 0:
            d = make_raise()
            # A "raise" with nothing to call is really an opening bet.
            if d.action == Action.RAISE:
                return Decision(Action.BET, d.amount)
            return d
        return Decision(Action.CHECK, 0)

    # There is a bet to call.
    if wants_to_raise and player.stack > call_cost:
        return make_raise()

    # Call if equity justifies the pot odds (with a personality margin).
    call_margin = 0.0 - (player.aggression - 0.5) * 0.05
    if adj >= pot_odds + call_margin:
        if call_cost >= player.stack:
            return Decision(Action.ALL_IN, player.bet + player.stack)
        return Decision(Action.CALL, player.bet + call_cost)

    # Cheap to call relative to the pot — peel sometimes anyway.
    if call_cost <= big_blind and adj > 0.25:
        return Decision(Action.CALL, player.bet + call_cost)

    return Decision(Action.FOLD, 0)
