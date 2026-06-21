"""No-Limit Texas Hold'em game engine.

The engine is UI-agnostic: it talks to a `ui` object implementing a small
protocol (see `ui.py`). This keeps the poker rules separate from rendering and
makes it straightforward to later drive the engine from a fetch.ai uAgent
bridging to real online tables.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List, Optional, Protocol, Sequence, Tuple

from . import ai
from .cards import Card, Deck
from .evaluator import HandRank, evaluate_seven
from .player import Action, Decision, Player


@dataclass
class GameConfig:
    starting_stack: int = 1000
    small_blind: int = 5
    big_blind: int = 10
    num_ai: int = 4
    human_name: str = "You"
    seed: Optional[int] = None


@dataclass
class Pot:
    amount: int
    eligible: List[Player]


class GameUI(Protocol):
    def render(self, game: "Game", reveal_all: bool = False,
               message: str = "") -> None: ...
    def human_decision(self, game: "Game", player: Player, to_call: int,
                        min_raise: int) -> Decision: ...
    def announce(self, message: str, pause: bool = False) -> None: ...
    def show_action(self, player: Player, text: str) -> None: ...
    def show_street(self, name: str, cards: Sequence[Card]) -> None: ...
    def show_showdown(self, results: List[Tuple[Player, HandRank]]) -> None: ...
    def show_winners(self, awards: List[Tuple[Player, int, str]]) -> None: ...
    def hand_over(self, game: "Game") -> None: ...


# Personalities for AI seats, cycled through as needed.
_PERSONAS = [
    ("Maverick", 0.8, 0.3, 0.18),
    ("Rocky", 0.45, 0.6, 0.05),
    ("Ada", 0.6, 0.55, 0.10),
    ("Slim", 0.25, 0.8, 0.02),
    ("Vegas", 0.9, 0.25, 0.22),
    ("Sage", 0.5, 0.65, 0.06),
    ("Bluff", 0.7, 0.4, 0.25),
]


class Game:
    def __init__(self, config: GameConfig, ui: GameUI) -> None:
        self.config = config
        self.ui = ui
        self.rng = random.Random(config.seed)
        self.deck = Deck(self.rng)

        self.players: List[Player] = self._build_players()
        self.button = 0
        self.board: List[Card] = []
        self.pot_total = 0
        self.current_bet = 0
        self.min_raise = config.big_blind
        self.street = "pre-deal"
        self.hand_number = 0

    # --- setup --------------------------------------------------------------

    def _build_players(self) -> List[Player]:
        cfg = self.config
        players = [Player(cfg.human_name, cfg.starting_stack, is_human=True)]
        for i in range(cfg.num_ai):
            name, aggr, tight, bluff = _PERSONAS[i % len(_PERSONAS)]
            players.append(Player(
                name, cfg.starting_stack,
                aggression=aggr, tightness=tight, bluff=bluff,
            ))
        return players

    @property
    def human(self) -> Player:
        return self.players[0]

    def active_players(self) -> List[Player]:
        return [p for p in self.players if not p.folded]

    def players_with_chips(self) -> List[Player]:
        return [p for p in self.players if p.stack > 0]

    # --- helpers ------------------------------------------------------------

    def _next_occupied(self, start: int) -> int:
        """First seat at/after `start` that still has chips."""
        n = len(self.players)
        for off in range(n):
            idx = (start + off) % n
            if self.players[idx].stack > 0 or not self.players[idx].folded:
                return idx
        return start

    def _one_left(self) -> bool:
        return len(self.active_players()) <= 1

    def _order_from(self, start: int) -> List[int]:
        n = len(self.players)
        return [(start + i) % n for i in range(n)]

    # --- a full hand --------------------------------------------------------

    def play_hand(self) -> None:
        self.hand_number += 1
        self.deck.reset()
        self.deck.shuffle()
        self.board = []
        self.pot_total = 0
        self.current_bet = 0
        self.min_raise = self.config.big_blind
        for p in self.players:
            p.reset_for_hand()

        in_play = [p for p in self.players if p.stack > 0]
        # Deal hole cards to everyone with chips.
        for _ in range(2):
            for p in in_play:
                p.hole.extend(self.deck.deal(1))

        self._post_blinds()
        self.ui.render(self, message=f"Hand #{self.hand_number} — blinds posted.")

        # Preflop: action starts left of the big blind.
        first = self._first_to_act_preflop()
        self.street = "preflop"
        self._betting_round(first)

        for street, n in (("flop", 3), ("turn", 1), ("river", 1)):
            if self._one_left():
                break
            self._deal_board(n)
            self.street = street
            self.ui.show_street(street, self.board)
            self.ui.render(self, message=f"The {street}.")
            if self._players_can_still_bet():
                self._betting_round(self._first_to_act_postflop())

        self._resolve()
        self._advance_button()
        self.ui.hand_over(self)

    def _players_can_still_bet(self) -> bool:
        return sum(1 for p in self.players if p.can_act) >= 2

    # --- blinds -------------------------------------------------------------

    def _seat_offsets(self) -> Tuple[int, int]:
        """Return (small blind seat, big blind seat).

        Heads-up: the button is the small blind.
        """
        occupied = [i for i, p in enumerate(self.players) if p.stack > 0]
        if len(occupied) == 2:
            sb = self.button
            bb = self._next_with_chips(self.button + 1)
            return sb, bb
        sb = self._next_with_chips(self.button + 1)
        bb = self._next_with_chips(sb + 1)
        return sb, bb

    def _next_with_chips(self, start: int) -> int:
        n = len(self.players)
        for off in range(n):
            idx = (start + off) % n
            if self.players[idx].stack > 0:
                return idx
        return start % n

    def _post_blinds(self) -> None:
        sb_idx, bb_idx = self._seat_offsets()
        self.sb_idx, self.bb_idx = sb_idx, bb_idx
        self._post(self.players[sb_idx], self.config.small_blind, "posts small blind")
        self._post(self.players[bb_idx], self.config.big_blind, "posts big blind")
        self.current_bet = self.config.big_blind
        self.min_raise = self.config.big_blind

    def _post(self, player: Player, amount: int, label: str) -> None:
        pay = min(amount, player.stack)
        player.stack -= pay
        player.bet += pay
        player.total_committed += pay
        self.pot_total += pay
        if player.stack == 0:
            player.all_in = True
        player.last_action = label

    def _first_to_act_preflop(self) -> int:
        occupied = [i for i, p in enumerate(self.players) if p.stack > 0]
        if len(occupied) == 2:
            # Heads-up: SB (button) acts first preflop.
            return self.sb_idx
        return self._next_with_chips(self.bb_idx + 1)

    def _first_to_act_postflop(self) -> int:
        occupied = [i for i, p in enumerate(self.players) if p.stack > 0]
        if len(occupied) == 2:
            return self._next_with_chips(self.button + 1)
        return self._next_with_chips(self.button + 1)

    # --- dealing ------------------------------------------------------------

    def _deal_board(self, n: int) -> None:
        self.deck.deal(1)  # burn
        self.board.extend(self.deck.deal(n))

    # --- betting ------------------------------------------------------------

    def _betting_round(self, first_idx: int) -> None:
        n = len(self.players)
        for p in self.players:
            p.reset_for_street()
            p.has_acted = False
        # Preflop, blinds carry over their committed bets onto this street.
        if self.street == "preflop":
            self.players[self.sb_idx].bet = min(
                self.config.small_blind, self.players[self.sb_idx].total_committed)
            self.players[self.bb_idx].bet = min(
                self.config.big_blind, self.players[self.bb_idx].total_committed)
            self.current_bet = self.config.big_blind
            self.min_raise = self.config.big_blind
        else:
            self.current_bet = 0
            self.min_raise = self.config.big_blind

        i = first_idx
        guard = 0
        while True:
            guard += 1
            if guard > 10000:
                break
            if self._one_left():
                return
            actors = [p for p in self.players if p.can_act]
            if not actors:
                return
            if all(p.has_acted and p.bet == self.current_bet for p in actors):
                return

            p = self.players[i]
            if not p.can_act:
                i = (i + 1) % n
                continue

            to_call = self.current_bet - p.bet
            decision = self._obtain_decision(p, to_call)
            reopened = self._apply_decision(p, decision)
            p.has_acted = True
            if reopened:
                for other in self.players:
                    if other is not p and other.can_act:
                        other.has_acted = False
            i = (i + 1) % n

    def _obtain_decision(self, player: Player, to_call: int) -> Decision:
        if player.is_human:
            return self.ui.human_decision(self, player, to_call, self.min_raise)
        n_opp = sum(1 for q in self.players if q is not player and not q.folded)
        decision = ai.decide(
            player=player,
            board=self.board,
            to_call=to_call,
            pot=self.pot_total,
            min_raise=self.min_raise,
            big_blind=self.config.big_blind,
            n_active_opponents=n_opp,
            rng=self.rng,
        )
        return decision

    def _apply_decision(self, player: Player, decision: Decision) -> bool:
        """Apply a decision. Returns True if betting was reopened (a raise)."""
        act = decision.action
        reopened = False

        if act == Action.FOLD:
            player.folded = True
            player.last_action = "folds"
            self.ui.show_action(player, "folds")
            return False

        if act == Action.CHECK:
            player.last_action = "checks"
            self.ui.show_action(player, "checks")
            return False

        # For CALL/BET/RAISE/ALL_IN, decision.amount is the desired total bet
        # on this street. Clamp to the stack.
        target = decision.amount
        if act == Action.CALL:
            target = self.current_bet
        max_target = player.bet + player.stack
        target = min(target, max_target)
        added = target - player.bet
        added = max(0, added)

        player.stack -= added
        player.bet += added
        player.total_committed += added
        self.pot_total += added

        going_all_in = player.stack == 0
        if going_all_in:
            player.all_in = True

        prev_bet = self.current_bet
        if player.bet > prev_bet:
            # This is a (re)raise / bet. Update raise size if it's a full raise.
            raise_increment = player.bet - prev_bet
            if raise_increment >= self.min_raise:
                self.min_raise = raise_increment
            self.current_bet = player.bet
            reopened = True
            verb = "bets" if prev_bet == 0 else "raises to"
            if going_all_in:
                label = f"all-in {player.bet}"
            else:
                label = f"{verb} {player.bet}"
        elif player.bet == prev_bet:
            label = "calls" if prev_bet > 0 else "checks"
            if going_all_in:
                label = f"calls all-in {player.bet}"
        else:
            # Couldn't fully call (all-in for less).
            label = f"calls all-in {player.bet}"

        player.last_action = label
        self.ui.show_action(player, label)
        return reopened

    # --- resolution ---------------------------------------------------------

    def _build_pots(self) -> Tuple[List[Pot], dict]:
        """Split committed chips into (main + side) pots.

        Returns the list of contested pots plus a dict of refunds — chips from
        a layer that no eligible (non-folded) player can win, i.e. uncalled
        bets, which are returned to the players who put them in.
        """
        contribs = [(p, p.total_committed) for p in self.players if p.total_committed > 0]
        levels = sorted({c for _, c in contribs if c > 0})
        pots: List[Pot] = []
        refunds: dict = {}
        prev = 0
        for lvl in levels:
            layer = lvl - prev
            contributors = [p for p, c in contribs if c >= lvl]
            eligible = [p for p in contributors if not p.folded]
            if not eligible:
                # Uncalled — give each contributor their own chips back.
                for p in contributors:
                    refunds[p] = refunds.get(p, 0) + layer
            else:
                pots.append(Pot(layer * len(contributors), eligible))
            prev = lvl
        # Merge consecutive pots sharing identical eligibility for cleaner display.
        merged: List[Pot] = []
        for pot in pots:
            if merged and set(merged[-1].eligible) == set(pot.eligible):
                merged[-1].amount += pot.amount
            else:
                merged.append(pot)
        return merged, refunds

    def _resolve(self) -> None:
        active = self.active_players()
        awards: List[Tuple[Player, int, str]] = []

        if len(active) == 1:
            winner = active[0]
            winner.stack += self.pot_total
            awards.append((winner, self.pot_total, "wins (everyone folded)"))
            self.ui.render(self, message="")
            self.ui.show_winners(awards)
            self.pot_total = 0
            return

        # Showdown.
        self.street = "showdown"
        ranks = {p: evaluate_seven(p.hole + self.board) for p in active}
        results = sorted(ranks.items(), key=lambda kv: kv[1].key, reverse=True)
        self.ui.render(self, reveal_all=True, message="Showdown!")
        self.ui.show_showdown(results)

        pots, refunds = self._build_pots()
        for p, amt in refunds.items():
            if amt > 0:
                p.stack += amt
                awards.append((p, amt, "uncalled bet returned"))
        winnings: dict[Player, int] = {p: 0 for p in self.players}
        notes: dict[Player, str] = {}

        for pi, pot in enumerate(pots):
            contenders = [p for p in pot.eligible if p in ranks]
            if not contenders:
                continue
            best_key = max(ranks[p].key for p in contenders)
            winners = [p for p in contenders if ranks[p].key == best_key]
            share = pot.amount // len(winners)
            remainder = pot.amount - share * len(winners)
            # Odd chips go to winners closest to the left of the button.
            order = self._order_from((self.button + 1) % len(self.players))
            winners_sorted = sorted(winners, key=lambda w: order.index(self.players.index(w)))
            for j, w in enumerate(winners_sorted):
                extra = 1 if j < remainder else 0
                winnings[w] += share + extra
                pot_label = "main pot" if pi == 0 else f"side pot {pi}"
                notes[w] = ranks[w].name + (f" — {pot_label}" if len(pots) > 1 else "")

        for p in self.players:
            if winnings[p] > 0:
                p.stack += winnings[p]
                awards.append((p, winnings[p], notes.get(p, ranks[p].name if p in ranks else "")))

        self.ui.show_winners(awards)
        self.pot_total = 0

    def _advance_button(self) -> None:
        n = len(self.players)
        for off in range(1, n + 1):
            idx = (self.button + off) % n
            if self.players[idx].stack > 0:
                self.button = idx
                return
