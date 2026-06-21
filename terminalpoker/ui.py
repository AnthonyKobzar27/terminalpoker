"""Interactive terminal UI implementing the GameUI protocol."""

from __future__ import annotations

import sys
import time
from typing import List, Sequence, Tuple, TYPE_CHECKING

from . import render as R
from .cards import Card
from .evaluator import HandRank, evaluate_seven
from .player import Action, Decision, Player

if TYPE_CHECKING:
    from .game import Game


class TerminalUI:
    def __init__(self, speed: float = 1.0) -> None:
        # speed multiplier for AI "thinking" pauses; 0 = instant.
        self.speed = speed

    # --- timing -------------------------------------------------------------

    def _pause(self, seconds: float) -> None:
        if self.speed > 0:
            time.sleep(seconds * self.speed)

    # --- main table render --------------------------------------------------

    def render(self, game: "Game", reveal_all: bool = False, message: str = "") -> None:
        R.clear_screen()
        width = min(R.term_width(), 100)
        line = R.color("═" * width, R.FG_GREEN)
        print(line)
        title = R.color("  ♠ ♥  T E R M I N A L   P O K E R  ♦ ♣", R.BOLD, R.FG_CYAN)
        sub = R.color(f"No-Limit Hold'em  ·  Hand #{game.hand_number}  ·  "
                      f"Blinds {game.config.small_blind}/{game.config.big_blind}",
                      R.FG_GREY)
        print(title)
        print(sub)
        print(line)
        print()

        self._render_opponents(game, reveal_all)
        self._render_board(game)
        self._render_human(game, reveal_all)

        if message:
            print()
            print(R.color("  ▶ " + message, R.FG_YELLOW))
        print()

    def _seat_tag(self, game: "Game", p: Player) -> str:
        idx = game.players.index(p)
        tags = []
        if idx == game.button:
            tags.append(R.color("[D]", R.BOLD, R.FG_WHITE))
        if getattr(game, "sb_idx", None) == idx:
            tags.append(R.color("[SB]", R.FG_CYAN))
        if getattr(game, "bb_idx", None) == idx:
            tags.append(R.color("[BB]", R.FG_CYAN))
        return " ".join(tags)

    def _player_header(self, game: "Game", p: Player) -> str:
        name = p.name.ljust(9)
        if p.folded:
            name = R.color(name, R.DIM, R.FG_GREY)
        elif p.all_in:
            name = R.color(name, R.BOLD, R.FG_MAGENTA)
        else:
            name = R.color(name, R.BOLD, R.FG_WHITE)
        stack = R.color(f"${p.stack}".ljust(7), R.FG_GREEN)
        tag = self._seat_tag(game, p)
        bet = ""
        if p.bet > 0:
            bet = R.color(f"  bet {p.bet}", R.FG_YELLOW)
        act = ""
        if p.last_action:
            col = R.FG_RED if "fold" in p.last_action else R.FG_CYAN
            act = R.color(f"  · {p.last_action}", col)
        return f"  {name} {stack} {tag}{bet}{act}"

    def _render_opponents(self, game: "Game", reveal_all: bool) -> None:
        for p in game.players[1:]:
            print(self._player_header(game, p))
            if p.folded:
                print(R.color("    (folded)", R.DIM, R.FG_GREY))
            else:
                hidden = not reveal_all
                if reveal_all:
                    print(self._indent(R.render_hand(p.hole, hidden=False)))
                else:
                    print(self._indent(R.render_hand(p.hole, hidden=True)))
            print()

    def _render_board(self, game: "Game") -> None:
        width = min(R.term_width(), 100)
        print(R.color("  ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄  TABLE  ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄", R.FG_GREEN))
        pot = R.color(f"  POT: ${game.pot_total}", R.BOLD, R.FG_YELLOW)
        print(pot)
        placeholders = max(0, 5 - len(game.board))
        if game.board or placeholders:
            print(self._indent(R.render_hand(game.board, placeholders=placeholders)))
        print(R.color("  ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄", R.FG_GREEN))
        print()

    def _render_human(self, game: "Game", reveal_all: bool) -> None:
        p = game.human
        print(self._player_header(game, p))
        if p.hole:
            print(self._indent(R.render_hand(p.hole, hidden=False)))
            if not p.folded and game.board:
                hr = evaluate_seven(p.hole + game.board)
                print(R.color(f"    Your best: {hr.name}", R.FG_CYAN))
        print()

    def _indent(self, block: str, spaces: int = 4) -> str:
        pad = " " * spaces
        return "\n".join(pad + line for line in block.split("\n"))

    # --- AI / announcements -------------------------------------------------

    def show_action(self, player: Player, text: str) -> None:
        if not player.is_human:
            self._pause(0.5)
        col = R.FG_RED if "fold" in text else (
            R.FG_MAGENTA if "all-in" in text else R.FG_CYAN)
        print(R.color(f"    → {player.name} {text}", col))
        self._pause(0.35)

    def show_street(self, name: str, cards: Sequence[Card]) -> None:
        self._pause(0.4)

    def announce(self, message: str, pause: bool = False) -> None:
        print(R.color("  " + message, R.FG_YELLOW))
        if pause:
            self._pause(0.8)

    def show_showdown(self, results: List[Tuple[Player, HandRank]]) -> None:
        print()
        print(R.color("  ══════════════ SHOWDOWN ══════════════", R.BOLD, R.FG_YELLOW))
        for p, hr in results:
            cards = " ".join(str(c) for c in p.hole)
            name = R.color(p.name.ljust(9), R.BOLD)
            print(f"    {name} {cards:8}  →  {R.color(hr.name, R.FG_CYAN)}")
        print()
        self._pause(1.0)

    def show_winners(self, awards: List[Tuple[Player, int, str]]) -> None:
        print()
        for p, amount, note in awards:
            msg = f"  🏆 {p.name} wins ${amount}"
            if note:
                msg += f"  ({note})"
            print(R.color(msg, R.BOLD, R.FG_GREEN))
        print()
        self._pause(1.2)

    def hand_over(self, game: "Game") -> None:
        broke = [p.name for p in game.players if p.stack <= 0]
        if broke:
            print(R.color(f"  Out of chips: {', '.join(broke)}", R.FG_RED))

    # --- human input --------------------------------------------------------

    def human_decision(self, game: "Game", player: Player, to_call: int,
                        min_raise: int) -> Decision:
        self.render(game, message="Your move.")
        hr = ""
        if game.board:
            hr = "  |  " + evaluate_seven(player.hole + game.board).name
        cards = " ".join(str(c) for c in player.hole)
        print(R.color(f"  Your hand: {cards}{hr}", R.FG_WHITE))
        print(R.color(f"  Stack: ${player.stack}   Pot: ${game.pot_total}"
                      f"   To call: ${to_call}", R.FG_GREY))

        options = self._build_options(player, to_call, min_raise)
        print()
        print("  " + R.color("Actions:", R.BOLD) + "  " + "   ".join(
            f"{R.color(k, R.BOLD, R.FG_CYAN)}){label}" for k, label, _ in options))

        valid = {k for k, _, _ in options}
        while True:
            try:
                raw = input(R.color("  poker> ", R.BOLD, R.FG_GREEN)).strip().lower()
            except (EOFError, KeyboardInterrupt):
                print()
                return Decision(Action.FOLD)
            if not raw:
                continue
            cmd = raw.split()[0]
            arg = raw.split()[1] if len(raw.split()) > 1 else None

            if cmd in ("q", "quit", "exit"):
                raise KeyboardInterrupt
            if cmd not in valid:
                print(R.color("  Invalid action. Try again.", R.FG_RED))
                continue

            if cmd == "f":
                return Decision(Action.FOLD)
            if cmd == "k":
                return Decision(Action.CHECK)
            if cmd == "c":
                if to_call >= player.stack:
                    return Decision(Action.ALL_IN, player.bet + player.stack)
                return Decision(Action.CALL, game.current_bet)
            if cmd == "a":
                return Decision(Action.ALL_IN, player.bet + player.stack)
            if cmd in ("b", "r"):
                amount = self._read_raise(game, player, to_call, min_raise, arg)
                if amount is None:
                    continue
                action = Action.BET if to_call == 0 else Action.RAISE
                if amount >= player.bet + player.stack:
                    return Decision(Action.ALL_IN, player.bet + player.stack)
                return Decision(action, amount)

    def _build_options(self, player: Player, to_call: int, min_raise: int):
        options = [("f", "old", None)]
        if to_call == 0:
            options.append(("k", "check", None))
            if player.stack > 0:
                options.append(("b", "et <amt>", None))
        else:
            if to_call < player.stack:
                options.append(("c", f"all (${to_call})", None))
            if player.stack > to_call:
                options.append(("r", "aise <amt>", None))
        if player.stack > 0:
            options.append(("a", f"ll-in (${player.bet + player.stack})", None))
        return options

    def _read_raise(self, game: "Game", player: Player, to_call: int,
                    min_raise: int, arg) -> int | None:
        """Return the target total street-bet, or None to re-prompt."""
        min_total = game.current_bet + min_raise
        max_total = player.bet + player.stack
        min_total = min(min_total, max_total)
        if arg is None:
            print(R.color(f"  Enter amount to raise TO "
                          f"(min ${min_total}, max ${max_total}): ", R.FG_GREY), end="")
            try:
                arg = input().strip()
            except (EOFError, KeyboardInterrupt):
                return None
        try:
            amount = int(arg)
        except ValueError:
            print(R.color("  Amount must be a number.", R.FG_RED))
            return None
        if amount < min_total and amount < max_total:
            print(R.color(f"  Minimum raise is to ${min_total}.", R.FG_RED))
            return None
        if amount > max_total:
            amount = max_total
        return amount
