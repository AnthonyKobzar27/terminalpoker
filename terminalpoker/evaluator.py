"""Poker hand evaluation for 5-7 card hands.

The evaluator returns a `HandRank` whose `key` is a tuple that sorts so that a
stronger hand compares greater than a weaker one. This makes comparing hands as
easy as `a.key > b.key`.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from enum import IntEnum
from typing import Sequence, Tuple

from .cards import Card, Rank


class Category(IntEnum):
    HIGH_CARD = 0
    PAIR = 1
    TWO_PAIR = 2
    THREE_OF_A_KIND = 3
    STRAIGHT = 4
    FLUSH = 5
    FULL_HOUSE = 6
    FOUR_OF_A_KIND = 7
    STRAIGHT_FLUSH = 8

    @property
    def label(self) -> str:
        return {
            Category.HIGH_CARD: "High Card",
            Category.PAIR: "Pair",
            Category.TWO_PAIR: "Two Pair",
            Category.THREE_OF_A_KIND: "Three of a Kind",
            Category.STRAIGHT: "Straight",
            Category.FLUSH: "Flush",
            Category.FULL_HOUSE: "Full House",
            Category.FOUR_OF_A_KIND: "Four of a Kind",
            Category.STRAIGHT_FLUSH: "Straight Flush",
        }[self]


@dataclass(frozen=True)
class HandRank:
    category: Category
    tiebreak: Tuple[int, ...]
    cards: Tuple[Card, ...]  # the best 5 cards making the hand

    @property
    def key(self) -> Tuple[int, ...]:
        return (int(self.category), *self.tiebreak)

    @property
    def name(self) -> str:
        return _describe(self)

    def __gt__(self, other: "HandRank") -> bool:
        return self.key > other.key

    def __lt__(self, other: "HandRank") -> bool:
        return self.key < other.key

    def __eq__(self, other: object) -> bool:
        return isinstance(other, HandRank) and self.key == other.key


def _best_straight_high(rank_set: set[int]) -> int | None:
    """High card of the best straight drawable from a set of ranks."""
    s = set(rank_set)
    if Rank.ACE in s:
        s.add(1)
    for high in range(14, 4, -1):
        if all((high - k) in s for k in range(5)):
            return high
    return None


def evaluate_seven(cards: Sequence[Card]) -> HandRank:
    """Return the best 5-card HandRank from 5, 6 or 7 cards.

    Direct (non-combinatorial) evaluation so this stays fast enough to run
    inside the AI's Monte Carlo equity loop.
    """
    if len(cards) < 5:
        raise ValueError("Need at least 5 cards to evaluate.")

    cards_t = tuple(cards)
    ranks = sorted((int(c.rank) for c in cards), reverse=True)
    rank_counts = Counter(ranks)

    # Group ranks by suit to detect flushes / straight flushes.
    by_suit: dict = {}
    for c in cards:
        by_suit.setdefault(c.suit, []).append(int(c.rank))

    flush_suit = next((s for s, rs in by_suit.items() if len(rs) >= 5), None)

    if flush_suit is not None:
        flush_ranks = sorted(by_suit[flush_suit], reverse=True)
        sf_high = _best_straight_high(set(flush_ranks))
        if sf_high is not None:
            return HandRank(Category.STRAIGHT_FLUSH, (sf_high,), cards_t)

    # Ranks grouped by how many times they appear, strongest first.
    by_count = sorted(rank_counts.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    quads = [r for r, c in by_count if c == 4]
    trips = [r for r, c in by_count if c == 3]
    pairs = [r for r, c in by_count if c == 2]
    singles = [r for r, c in by_count if c == 1]

    if quads:
        quad = quads[0]
        kicker = max(r for r in ranks if r != quad)
        return HandRank(Category.FOUR_OF_A_KIND, (quad, kicker), cards_t)

    if trips and (len(trips) >= 2 or pairs):
        trip = trips[0]
        pair = trips[1] if len(trips) >= 2 else pairs[0]
        return HandRank(Category.FULL_HOUSE, (trip, pair), cards_t)

    if flush_suit is not None:
        top5 = sorted(by_suit[flush_suit], reverse=True)[:5]
        return HandRank(Category.FLUSH, tuple(top5), cards_t)

    straight_high = _best_straight_high(set(ranks))
    if straight_high is not None:
        return HandRank(Category.STRAIGHT, (straight_high,), cards_t)

    if trips:
        trip = trips[0]
        kickers = [r for r in ranks if r != trip][:2]
        return HandRank(Category.THREE_OF_A_KIND, (trip, *kickers), cards_t)

    if len(pairs) >= 2:
        hi, lo = pairs[0], pairs[1]
        kicker = max(r for r in ranks if r != hi and r != lo)
        return HandRank(Category.TWO_PAIR, (hi, lo, kicker), cards_t)

    if pairs:
        pair = pairs[0]
        kickers = [r for r in ranks if r != pair][:3]
        return HandRank(Category.PAIR, (pair, *kickers), cards_t)

    return HandRank(Category.HIGH_CARD, tuple(ranks[:5]), cards_t)


def _describe(hr: HandRank) -> str:
    tb = hr.tiebreak
    R = Rank
    if hr.category == Category.STRAIGHT_FLUSH:
        if tb[0] == 14:
            return "Royal Flush"
        return f"Straight Flush, {R(tb[0]).name_full} high"
    if hr.category == Category.FOUR_OF_A_KIND:
        return f"Four of a Kind, {R(tb[0]).name_full}s"
    if hr.category == Category.FULL_HOUSE:
        return f"Full House, {R(tb[0]).name_full}s full of {R(tb[1]).name_full}s"
    if hr.category == Category.FLUSH:
        return f"Flush, {R(tb[0]).name_full} high"
    if hr.category == Category.STRAIGHT:
        return f"Straight, {R(tb[0]).name_full} high"
    if hr.category == Category.THREE_OF_A_KIND:
        return f"Three of a Kind, {R(tb[0]).name_full}s"
    if hr.category == Category.TWO_PAIR:
        return f"Two Pair, {R(tb[0]).name_full}s and {R(tb[1]).name_full}s"
    if hr.category == Category.PAIR:
        return f"Pair of {R(tb[0]).name_full}s"
    return f"High Card, {R(tb[0]).name_full}"
