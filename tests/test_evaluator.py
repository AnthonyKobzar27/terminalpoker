"""Tests for the poker hand evaluator."""

import pytest

from terminalpoker.cards import Card, Rank, Suit
from terminalpoker.evaluator import Category, evaluate_seven

_R = {
    "2": Rank.TWO, "3": Rank.THREE, "4": Rank.FOUR, "5": Rank.FIVE,
    "6": Rank.SIX, "7": Rank.SEVEN, "8": Rank.EIGHT, "9": Rank.NINE,
    "T": Rank.TEN, "J": Rank.JACK, "Q": Rank.QUEEN, "K": Rank.KING,
    "A": Rank.ACE,
}
_S = {"c": Suit.CLUBS, "d": Suit.DIAMONDS, "h": Suit.HEARTS, "s": Suit.SPADES}


def h(*codes):
    return [Card(_R[c[0]], _S[c[1]]) for c in codes]


def test_categories():
    assert evaluate_seven(h("As", "Ks", "Qs", "Js", "Ts", "2c", "3d")).category == Category.STRAIGHT_FLUSH
    assert evaluate_seven(h("Ah", "Ad", "As", "Ac", "Kd", "2c", "3s")).category == Category.FOUR_OF_A_KIND
    assert evaluate_seven(h("Ah", "Ad", "As", "Kh", "Kd", "2c", "3s")).category == Category.FULL_HOUSE
    assert evaluate_seven(h("2s", "5s", "9s", "Js", "Ks", "Ah", "3d")).category == Category.FLUSH
    assert evaluate_seven(h("As", "2d", "3c", "4h", "5s", "Kc", "Qd")).category == Category.STRAIGHT
    assert evaluate_seven(h("Ah", "Ad", "As", "Kh", "Qd", "2c", "3s")).category == Category.THREE_OF_A_KIND
    assert evaluate_seven(h("Ah", "Ad", "Kh", "Kd", "2c", "3s", "5h")).category == Category.TWO_PAIR
    assert evaluate_seven(h("Ah", "Ad", "Kh", "Qd", "2c", "3s", "5h")).category == Category.PAIR
    assert evaluate_seven(h("Ah", "Jd", "9h", "7d", "5c", "3s", "2h")).category == Category.HIGH_CARD


def test_wheel_is_five_high_straight():
    hr = evaluate_seven(h("As", "2d", "3c", "4h", "5s", "Kc", "Qd"))
    assert hr.category == Category.STRAIGHT
    assert hr.tiebreak == (5,)


def test_royal_flush_naming():
    hr = evaluate_seven(h("As", "Ks", "Qs", "Js", "Ts", "2c", "3d"))
    assert hr.name == "Royal Flush"


def test_ordering():
    quads = evaluate_seven(h("9h", "9d", "9s", "9c", "Kd", "2c", "3s"))
    boat = evaluate_seven(h("Ah", "Ad", "As", "Kh", "Kd", "2c", "3s"))
    flush = evaluate_seven(h("2s", "5s", "9s", "Js", "Ks", "Ah", "3d"))
    assert quads.key > boat.key > flush.key


def test_kicker_decides():
    a = evaluate_seven(h("Ah", "Ad", "Kh", "Qd", "9c", "3s", "2h"))
    b = evaluate_seven(h("Ah", "Ad", "Kh", "Jd", "9c", "3s", "2h"))
    assert a.key > b.key  # Q kicker beats J kicker


def test_requires_five_cards():
    with pytest.raises(ValueError):
        evaluate_seven(h("Ah", "Ad", "Kh", "Qd"))
