"""terminalpoker - Play Texas Hold'em poker in your terminal.

A self-contained No-Limit Texas Hold'em engine with AI opponents and a
colorful terminal UI. Designed to later plug into fetch.ai uAgents so that
locally-simulated games can be bridged to real online tables.
"""

__version__ = "0.1.0"

from .cards import Card, Deck, Rank, Suit
from .evaluator import HandRank, evaluate_seven
from .game import Game, GameConfig

__all__ = [
    "Card",
    "Deck",
    "Rank",
    "Suit",
    "HandRank",
    "evaluate_seven",
    "Game",
    "GameConfig",
    "__version__",
]
