"""Advisor / mirror mode for real online games (e.g. PokerNow).

This drives a *read-only* experience: it reads the live state of a game you are
playing elsewhere, mirrors it in the terminal, and asks the fetch.ai-powered
advisor for the +EV play. **You** still make the actual move in the real
client — terminalpoker never sends actions to a third-party table, so it stays
within fair-play / ToS bounds and never plays against people who haven't
consented.

Connectors are pluggable via the `TableConnector` interface:

  * `ManualRelayConnector` — works today: you type what's happening, it advises.
  * A future `PokerNowConnector` (websocket) can drop in without touching the
    advisor loop. See `_PokerNowConnectorStub` for the contract.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional

from . import render as R
from .cards import Card
from .fetchai_bridge import (
    AdviceRequest, HandAdvice, advise, parse_cards,
)


@dataclass
class TableState:
    """A snapshot of the live game at one decision point."""
    hole: List[str]                 # your two hole cards, e.g. ["As", "Kd"]
    board: List[str] = field(default_factory=list)  # community cards
    pot: int = 0
    to_call: int = 0
    stack: int = 1000
    big_blind: int = 10
    num_opponents: int = 1
    note: str = ""                  # optional free-text (e.g. "river, 3 left")


class TableConnector(ABC):
    """Source of live table states for advisor mode."""

    name: str = "table"

    @abstractmethod
    def next_state(self) -> Optional[TableState]:
        """Return the next decision state, or None when the session is over."""

    def close(self) -> None:  # pragma: no cover - optional hook
        pass


class ManualRelayConnector(TableConnector):
    """You relay the live game by hand. No ToS concerns, works immediately.

    Great for demos and for advising yourself while you play in a browser.
    """

    name = "manual relay"

    def __init__(self) -> None:
        self._big_blind = 10
        self._stack = 1000
        self._last_hole: List[str] = []
        self._configured = False

    def _prompt(self, text: str) -> str:
        try:
            return input(R.color(text, R.FG_GREEN)).strip()
        except (EOFError, KeyboardInterrupt):
            return "q"

    def _configure_once(self) -> bool:
        if self._configured:
            return True
        print(R.color("\n  Quick setup (used as defaults):", R.BOLD, R.FG_CYAN))
        bb = self._prompt("  Big blind in the real game [10]: ")
        if bb.lower() in ("q", "quit"):
            return False
        if bb.isdigit():
            self._big_blind = int(bb)
        st = self._prompt(f"  Your current stack [{self._stack}]: ")
        if st.lower() in ("q", "quit"):
            return False
        if st.isdigit():
            self._stack = int(st)
        self._configured = True
        return True

    def _read_cards(self, text: str, allow_repeat: bool = False) -> Optional[List[str]]:
        while True:
            raw = self._prompt(text)
            if raw.lower() in ("q", "quit", "exit"):
                return None
            if not raw and allow_repeat and self._last_hole:
                return list(self._last_hole)
            if not raw:
                return []
            codes = raw.replace(",", " ").split()
            try:
                parse_cards(codes)  # validate
            except (KeyError, ValueError):
                print(R.color("  Couldn't read those cards. Use codes like "
                              "'As Kd Th' (T=10).", R.FG_RED))
                continue
            return codes

    def _read_int(self, text: str, default: int) -> Optional[int]:
        raw = self._prompt(text)
        if raw.lower() in ("q", "quit", "exit"):
            return None
        if not raw:
            return default
        if raw.lstrip("-").isdigit():
            return int(raw)
        return default

    def next_state(self) -> Optional[TableState]:
        if not self._configure_once():
            return None

        print(R.color("\n  ── New decision (enter 'q' anytime to leave) ──",
                      R.FG_GREY))
        hole = self._read_cards(
            "  Your hole cards (e.g. 'As Kd', blank = reuse last): ",
            allow_repeat=True)
        if hole is None:
            return None
        if len(hole) != 2:
            print(R.color("  (Heads up: you usually have exactly 2 hole cards.)",
                          R.FG_YELLOW))
        self._last_hole = hole

        board = self._read_cards(
            "  Board so far (e.g. 'Ah 7d 2c', blank = preflop): ")
        if board is None:
            return None

        pot = self._read_int("  Current pot [0]: ", 0)
        if pot is None:
            return None
        to_call = self._read_int("  Amount to call [0]: ", 0)
        if to_call is None:
            return None
        opps = self._read_int("  Opponents still in the hand [1]: ", 1)
        if opps is None:
            return None
        stack = self._read_int(f"  Your stack [{self._stack}]: ", self._stack)
        if stack is None:
            return None
        self._stack = stack

        return TableState(
            hole=hole, board=board, pot=pot, to_call=to_call,
            stack=stack, big_blind=self._big_blind,
            num_opponents=max(1, opps),
        )


class _PokerNowConnectorStub(TableConnector):
    """Placeholder for a real PokerNow websocket connector (roadmap).

    A real implementation would connect to the game's websocket, decode the
    hand-state messages, and yield a TableState whenever it's your turn — while
    still leaving the actual action to you in the browser. PokerNow has no
    official API, so this requires reverse-engineering their protocol and is
    intentionally not bundled.
    """

    name = "pokernow (not available)"

    def __init__(self, game_url: str) -> None:
        self.game_url = game_url

    def next_state(self) -> Optional[TableState]:  # pragma: no cover
        raise NotImplementedError(
            "A live PokerNow connector isn't bundled (no official API).\n"
            "Use the manual relay for now, or implement TableConnector against\n"
            "the PokerNow websocket. The advisor loop will work unchanged."
        )


# --- advisor rendering + loop ----------------------------------------------

def _render_state(ui, state: TableState) -> None:
    R.clear_screen()
    width = min(R.term_width(), 100)
    print(R.color("═" * width, R.FG_GREEN))
    print(R.color("  ♠ ♥  JOIN REAL GAME — fetch.ai advisor  ♦ ♣",
                  R.BOLD, R.FG_CYAN))
    print(R.color("  Mirror mode · advice only · you make the moves",
                  R.FG_GREY))
    print(R.color("═" * width, R.FG_GREEN))
    print()

    hole_cards = parse_cards(state.hole)
    board_cards = parse_cards(state.board)

    print(R.color("  Your hand:", R.BOLD, R.FG_WHITE))
    if hole_cards:
        print(ui._indent(R.render_hand(hole_cards)))
    print()
    print(R.color("  Board:", R.BOLD, R.FG_WHITE))
    if board_cards:
        print(ui._indent(R.render_hand(board_cards,
                                       placeholders=max(0, 5 - len(board_cards)))))
    else:
        print(ui._indent(R.render_hand([], placeholders=5)))
    print()
    print(R.color(f"  Pot: ${state.pot}    To call: ${state.to_call}    "
                  f"Stack: ${state.stack}    Opponents: {state.num_opponents}",
                  R.FG_YELLOW))
    print()


def _render_advice(rec, source: str = "fetch.ai agent") -> None:
    action = rec.action.upper()
    col = R.FG_GREEN
    if action == "FOLD":
        col = R.FG_RED
    elif action in ("RAISE", "BET", "ALL-IN"):
        col = R.FG_MAGENTA
    headline = f"  ▶ advisor ({source}):  {action}"
    if rec.amount and action in ("RAISE", "BET", "ALL-IN", "CALL"):
        headline += f"  to ~${rec.amount}" if action in ("RAISE", "BET") else ""
    print(R.color("  ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄", R.FG_GREEN))
    print(R.color(headline, R.BOLD, col))
    print(R.color(f"  {rec.reasoning}", R.FG_CYAN))
    print(R.color("  ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄", R.FG_GREEN))
    print(R.color("  (Make the move yourself in the real client.)", R.FG_GREY))


def _start_fetchai_client():
    """Try to start a real fetch.ai advisor agent. Returns (client, note)."""
    try:
        from .fetchai_bridge import PokerAdvisorClient, HAVE_UAGENTS
    except Exception:  # pragma: no cover
        return None, "fetch.ai SDK unavailable — using the local engine."
    if not HAVE_UAGENTS:
        return None, ('uagents not installed — using the local engine. '
                      'Enable the real agent with: pip install "terminalpoker[fetchai]"')
    try:
        print(R.color("  Starting fetch.ai advisor agent…", R.FG_GREY))
        client = PokerAdvisorClient().start()
        return client, f"live fetch.ai uAgent {client.address[:16]}…"
    except Exception as exc:  # pragma: no cover - network/startup issues
        return None, f"couldn't start the fetch.ai agent ({exc}) — using local engine."


def run_advisor(connector: TableConnector, ui, use_fetchai: bool = False) -> None:
    """Read live states from `connector` and print advice for each.

    When `use_fetchai` is set and `uagents` is installed, advice is fetched from
    a real fetch.ai uAgent over the uAgents message protocol. Otherwise the same
    engine is called locally.
    """
    client = None
    if use_fetchai:
        client, note = _start_fetchai_client()
        via = note
    else:
        via = "local equity engine (run with --fetchai for the live agent)"

    R.clear_screen()
    print(R.color("\n  Connected via: ", R.FG_WHITE) +
          R.color(connector.name, R.BOLD, R.FG_CYAN))
    print(R.color(f"  Advisor: {via}\n", R.FG_GREY))

    while True:
        try:
            state = connector.next_state()
        except NotImplementedError as exc:
            print(R.color(f"\n  {exc}\n", R.FG_RED))
            break
        if state is None:
            break
        _render_state(ui, state)
        try:
            if client is not None:
                rec = client.get_advice(AdviceRequest(
                    hole=state.hole, board=state.board, stack=state.stack,
                    to_call=state.to_call, pot=state.pot,
                    big_blind=state.big_blind, num_opponents=state.num_opponents,
                ))
                source = "fetch.ai agent"
            else:
                rec = advise(
                    hole=state.hole, board=state.board, stack=state.stack,
                    to_call=state.to_call, pot=state.pot,
                    big_blind=state.big_blind, num_opponents=state.num_opponents,
                )
                source = "local engine"
        except (KeyError, ValueError) as exc:
            print(R.color(f"  Couldn't analyze that state: {exc}", R.FG_RED))
            continue
        except Exception as exc:  # pragma: no cover - agent transport issues
            print(R.color(f"  fetch.ai query failed ({exc}); using local engine.",
                          R.FG_RED))
            rec = advise(
                hole=state.hole, board=state.board, stack=state.stack,
                to_call=state.to_call, pot=state.pot,
                big_blind=state.big_blind, num_opponents=state.num_opponents,
            )
            source = "local engine"
        _render_advice(rec, source)
        print()

    connector.close()
    print(R.color("\n  Left the real game. Back to the lobby.\n", R.FG_YELLOW))
