"""Players: the human and the AI opponents."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from .cards import Card


class Action(Enum):
    FOLD = "fold"
    CHECK = "check"
    CALL = "call"
    BET = "bet"
    RAISE = "raise"
    ALL_IN = "all-in"


@dataclass
class Decision:
    action: Action
    amount: int = 0  # total chips the player wants to have in the pot this street


@dataclass(eq=False)  # identity-based equality/hashing (used as dict keys)
class Player:
    name: str
    stack: int
    is_human: bool = False
    hole: List[Card] = field(default_factory=list)

    # Per-hand / per-street state managed by the engine.
    bet: int = 0          # chips committed on the current street
    total_committed: int = 0  # chips committed across the whole hand
    folded: bool = False
    all_in: bool = False
    has_acted: bool = False  # acted since the last bet/raise on this street
    last_action: str = ""

    # AI personality knobs (ignored for humans).
    aggression: float = 0.5   # 0 = passive, 1 = very aggressive
    tightness: float = 0.5    # 0 = loose (plays junk), 1 = tight (only premiums)
    bluff: float = 0.08       # probability of an out-of-nowhere bluff

    def reset_for_hand(self) -> None:
        self.hole = []
        self.bet = 0
        self.total_committed = 0
        self.folded = False
        self.all_in = False
        self.last_action = ""

    def reset_for_street(self) -> None:
        self.bet = 0

    @property
    def in_hand(self) -> bool:
        return not self.folded and self.stack >= 0

    @property
    def can_act(self) -> bool:
        return not self.folded and not self.all_in
