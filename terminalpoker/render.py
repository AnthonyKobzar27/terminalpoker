"""Terminal rendering: ANSI colours and card art."""

from __future__ import annotations

import os
import shutil
from typing import List, Sequence

from .cards import Card, Suit
from .player import Player

# --- ANSI helpers -----------------------------------------------------------

_NO_COLOR = bool(os.environ.get("NO_COLOR")) or os.environ.get("TERM") == "dumb"


def _c(code: str) -> str:
    return "" if _NO_COLOR else code


RESET = _c("\033[0m")
BOLD = _c("\033[1m")
DIM = _c("\033[2m")

FG_RED = _c("\033[31m")
FG_GREEN = _c("\033[32m")
FG_YELLOW = _c("\033[33m")
FG_BLUE = _c("\033[34m")
FG_MAGENTA = _c("\033[35m")
FG_CYAN = _c("\033[36m")
FG_WHITE = _c("\033[97m")
FG_GREY = _c("\033[90m")
FG_BLACK = _c("\033[30m")

BG_GREEN = _c("\033[42m")
BG_WHITE = _c("\033[107m")


def color(text: str, *codes: str) -> str:
    if _NO_COLOR or not codes:
        return text
    return "".join(codes) + text + RESET


def term_width(default: int = 80) -> int:
    try:
        return shutil.get_terminal_size((default, 24)).columns
    except OSError:
        return default


def clear_screen() -> None:
    if _NO_COLOR:
        print("\n" * 2)
    else:
        print("\033[2J\033[H", end="")


# --- Card art ---------------------------------------------------------------

CARD_WIDTH = 7
CARD_HEIGHT = 5


def _suit_color(suit: Suit) -> str:
    return FG_RED if suit.is_red else FG_BLACK


def render_card(card: Card) -> List[str]:
    """Return the 5 lines of a face-up white card (5 columns wide)."""
    r = card.rank.label
    s = card.suit.symbol
    sc = _suit_color(card.suit)
    fill = BG_WHITE
    return [
        color(r.ljust(2) + "   ", fill, sc),
        color(" " + s + "   ", fill, sc),
        color("  " + s + "  ", fill, sc),
        color("   " + s + " ", fill, sc),
        color("   " + r.rjust(2), fill, sc),
    ]


def render_card_back() -> List[str]:
    bg = _c("\033[44m") + FG_WHITE
    return [
        color("░░░░░", bg),
        color("░▓▓▓░", bg),
        color("░▓▓▓░", bg),
        color("░▓▓▓░", bg),
        color("░░░░░", bg),
    ]


def render_empty_slot() -> List[str]:
    g = FG_GREY
    return [
        color("┌───┐", g),
        color("│   │", g),
        color("│ ? │", g),
        color("│   │", g),
        color("└───┘", g),
    ]


def render_hand(cards: Sequence[Card], hidden: bool = False,
                placeholders: int = 0) -> str:
    """Render a row of cards (each 5 columns wide) side by side."""
    rows = []
    for card in cards:
        rows.append(render_card_back() if hidden else render_card(card))
    for _ in range(placeholders):
        rows.append(render_empty_slot())
    if not rows:
        return ""
    lines = []
    for i in range(CARD_HEIGHT):
        lines.append(" ".join(block[i] for block in rows))
    return "\n".join(lines)
