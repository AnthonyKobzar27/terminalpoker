"""Command-line entry point for `terminalpoker`."""

from __future__ import annotations

import argparse
import sys

from . import __version__, render as R
from .game import Game, GameConfig
from .ui import TerminalUI


BANNER = r"""
  _                      _             _    ___      _
 | |_ ___ _ _ _ __ ___ (_)_ _  __ _ | |  | _ \___| |_____ _ _
 |  _/ -_) '_| '  \/ -_)| | ' \/ _` || |  |  _/ _ \ / / -_) '_|
  \__\___|_| |_|_|_\___||_|_||_\__,_||_|  |_| \___/_\_\___|_|
"""


def _menu() -> str:
    """Show the start menu. Returns 'ai', 'real', or 'quit'."""
    R.clear_screen()
    print(R.color(BANNER, R.FG_CYAN, R.BOLD))
    print(R.color("        Play No-Limit Texas Hold'em in your terminal", R.FG_GREEN))
    print(R.color(f"        v{__version__}  ·  powered by a fetch.ai advisor\n",
                  R.FG_GREY))
    print(R.color("  Choose a mode:\n", R.BOLD, R.FG_WHITE))
    print(R.color("    1)", R.BOLD, R.FG_CYAN) +
          R.color("  Play vs AI", R.FG_WHITE) +
          R.color("        — full game against AI opponents", R.FG_GREY))
    print(R.color("    2)", R.BOLD, R.FG_CYAN) +
          R.color("  Join Real Game", R.FG_WHITE) +
          R.color("   — mirror a real PokerNow hand; fetch.ai advises", R.FG_GREY))
    print(R.color("    q)", R.BOLD, R.FG_CYAN) +
          R.color("  Quit", R.FG_WHITE))
    print()
    while True:
        try:
            choice = input(R.color("  poker> ", R.BOLD, R.FG_GREEN)).strip().lower()
        except (EOFError, KeyboardInterrupt):
            return "quit"
        if choice in ("1", "ai", "play"):
            return "ai"
        if choice in ("2", "real", "join"):
            return "real"
        if choice in ("q", "quit", "exit"):
            return "quit"
        print(R.color("  Pick 1, 2, or q.", R.FG_RED))


def _ai_table_intro(config: GameConfig) -> bool:
    print(R.color(f"\n  You're sitting down with ${config.starting_stack} against "
                  f"{config.num_ai} AI opponents.", R.FG_WHITE))
    print(R.color(f"  Blinds are {config.small_blind}/{config.big_blind}. "
                  f"Last player with chips wins.\n", R.FG_GREY))
    print(R.color("  Controls:  (f)old  (k) check  (c)all  (r)aise <amt>  "
                  "(a)ll-in  ·  q to quit", R.FG_YELLOW))
    try:
        input(R.color("\n  Press Enter to take your seat...", R.FG_GREEN, R.BOLD))
        return True
    except (EOFError, KeyboardInterrupt):
        return False


def run_real_game(speed: float, use_fetchai: bool = False) -> None:
    """Advisor / mirror mode for a real online game (e.g. PokerNow)."""
    from .realgame import ManualRelayConnector, run_advisor
    ui = TerminalUI(speed=speed)
    R.clear_screen()
    print(R.color("\n  ♠ ♥  JOIN REAL GAME  ♦ ♣\n", R.BOLD, R.FG_CYAN))
    print(R.color("  Mirror a hand from your real game (PokerNow, a home game,\n"
                  "  wherever). You relay what's happening; a fetch.ai advisor\n"
                  "  computes your win equity and the +EV play in real time.\n",
                  R.FG_WHITE))
    print(R.color("  This is advice-only — you make the actual moves in the\n"
                  "  real client, so it stays fair and within site rules.\n",
                  R.FG_GREY))
    print(R.color("  Card codes: rank + suit, e.g. As Kh Td 2c  (T = ten).\n",
                  R.FG_YELLOW))
    try:
        input(R.color("  Press Enter to connect...", R.FG_GREEN, R.BOLD))
    except (EOFError, KeyboardInterrupt):
        return
    try:
        run_advisor(ManualRelayConnector(), ui, use_fetchai=use_fetchai)
    except KeyboardInterrupt:
        print(R.color("\n  Left the real game.\n", R.FG_YELLOW))


def run(config: GameConfig, speed: float) -> None:
    ui = TerminalUI(speed=speed)
    game = Game(config, ui)
    if not _ai_table_intro(config):
        return

    try:
        while len(game.players_with_chips()) > 1:
            if game.human.stack <= 0:
                ui.render(game, message="You're out of chips. Game over.")
                print(R.color("\n  💀 You busted out. Better luck next time!\n", R.FG_RED))
                return
            game.play_hand()
            try:
                ans = input(R.color("  Press Enter for the next hand "
                                    "(q to quit)... ", R.FG_GREEN)).strip().lower()
            except (EOFError, KeyboardInterrupt):
                ans = "q"
            if ans in ("q", "quit", "exit"):
                break
    except KeyboardInterrupt:
        print(R.color("\n  Folding and cashing out. Thanks for playing!\n", R.FG_YELLOW))
        return

    survivors = game.players_with_chips()
    if len(survivors) == 1:
        winner = survivors[0]
        R.clear_screen()
        if winner.is_human:
            print(R.color("\n  🏆🏆🏆  YOU WIN THE TABLE!  🏆🏆🏆\n",
                          R.BOLD, R.FG_GREEN))
        else:
            print(R.color(f"\n  {winner.name} cleaned out the table. "
                          f"You'll get 'em next time.\n", R.FG_YELLOW))
        print(R.color(f"  Final stack: ${winner.name} ${winner.stack}\n", R.FG_WHITE))
    print(R.color("  Thanks for playing Terminal Poker! ♠ ♥ ♦ ♣\n", R.FG_CYAN))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="terminalpoker",
        description="Play No-Limit Texas Hold'em poker in your terminal.",
    )
    parser.add_argument("--players", type=int, default=4,
                        help="number of AI opponents (1-6, default 4)")
    parser.add_argument("--stack", type=int, default=1000,
                        help="starting chip stack (default 1000)")
    parser.add_argument("--small-blind", type=int, default=5,
                        help="small blind (default 5)")
    parser.add_argument("--big-blind", type=int, default=10,
                        help="big blind (default 10)")
    parser.add_argument("--name", default="You", help="your display name")
    parser.add_argument("--seed", type=int, default=None,
                        help="random seed for reproducible deals")
    parser.add_argument("--speed", type=float, default=1.0,
                        help="AI pacing multiplier (0 = instant, default 1.0)")
    parser.add_argument("--mode", choices=["menu", "ai", "real"], default="menu",
                        help="start directly in a mode, or show the menu (default)")
    parser.add_argument("--fetchai", action="store_true",
                        help="in real-game mode, route advice through a live "
                             "fetch.ai uAgent (needs the [fetchai] extra)")
    parser.add_argument("--version", action="version",
                        version=f"terminalpoker {__version__}")
    args = parser.parse_args(argv)

    num_ai = max(1, min(6, args.players))
    config = GameConfig(
        starting_stack=args.stack,
        small_blind=args.small_blind,
        big_blind=args.big_blind,
        num_ai=num_ai,
        human_name=args.name,
        seed=args.seed,
    )
    speed = max(0.0, args.speed)
    try:
        choice = args.mode if args.mode != "menu" else _menu()
        if choice == "ai":
            run(config, speed=speed)
        elif choice == "real":
            run_real_game(speed=speed, use_fetchai=args.fetchai)
    except KeyboardInterrupt:
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
