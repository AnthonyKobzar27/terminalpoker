"""Cards, ranks, suits and a shuffleable deck."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import IntEnum
from typing import List


class Suit(IntEnum):
    CLUBS = 0
    DIAMONDS = 1
    HEARTS = 2
    SPADES = 3

    @property
    def symbol(self) -> str:
        return {
            Suit.CLUBS: "♣",      # ♣
            Suit.DIAMONDS: "♦",   # ♦
            Suit.HEARTS: "♥",     # ♥
            Suit.SPADES: "♠",     # ♠
        }[self]

    @property
    def is_red(self) -> bool:
        return self in (Suit.DIAMONDS, Suit.HEARTS)


class Rank(IntEnum):
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14

    @property
    def label(self) -> str:
        return {
            Rank.TWO: "2", Rank.THREE: "3", Rank.FOUR: "4", Rank.FIVE: "5",
            Rank.SIX: "6", Rank.SEVEN: "7", Rank.EIGHT: "8", Rank.NINE: "9",
            Rank.TEN: "10", Rank.JACK: "J", Rank.QUEEN: "Q", Rank.KING: "K",
            Rank.ACE: "A",
        }[self]

    @property
    def name_full(self) -> str:
        return {
            Rank.TWO: "Two", Rank.THREE: "Three", Rank.FOUR: "Four",
            Rank.FIVE: "Five", Rank.SIX: "Six", Rank.SEVEN: "Seven",
            Rank.EIGHT: "Eight", Rank.NINE: "Nine", Rank.TEN: "Ten",
            Rank.JACK: "Jack", Rank.QUEEN: "Queen", Rank.KING: "King",
            Rank.ACE: "Ace",
        }[self]


@dataclass(frozen=True)
class Card:
    rank: Rank
    suit: Suit

    def __str__(self) -> str:
        return f"{self.rank.label}{self.suit.symbol}"

    @property
    def code(self) -> str:
        """Compact ascii code, e.g. 'As', 'Td', '2c'."""
        rank_code = {Rank.TEN: "T"}.get(self.rank, self.rank.label)
        suit_code = {
            Suit.CLUBS: "c", Suit.DIAMONDS: "d",
            Suit.HEARTS: "h", Suit.SPADES: "s",
        }[self.suit]
        return f"{rank_code}{suit_code}"


class Deck:
    """A standard 52-card deck."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()
        self.cards: List[Card] = []
        self.reset()

    def reset(self) -> None:
        self.cards = [Card(r, s) for s in Suit for r in Rank]

    def shuffle(self) -> None:
        self._rng.shuffle(self.cards)

    def deal(self, n: int = 1) -> List[Card]:
        if n > len(self.cards):
            raise ValueError("Not enough cards left in the deck.")
        dealt, self.cards = self.cards[:n], self.cards[n:]
        return dealt

    def __len__(self) -> int:
        return len(self.cards)
