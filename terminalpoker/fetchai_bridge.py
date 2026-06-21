"""fetch.ai integration for terminalpoker.

Two layers live here:

  1. **The engine** — `advise()` turns a hand state into a recommended action
     using Monte Carlo equity estimation. It has no fetch.ai dependency, so it
     always works.

  2. **The fetch.ai uAgent** — when the optional `uagents` package is installed,
     `build_advisor_agent()` wraps `advise()` in a real
     [fetch.ai](https://fetch.ai) uAgent that answers `AdviceRequest` messages
     with `AdviceResponse` messages. `PokerAdvisorClient` starts that agent and
     talks to it over the genuine uAgents protocol (serialized envelopes over
     the agent's HTTP endpoint) — this is what the in-game "fetch.ai advisor"
     actually calls when fetch.ai mode is enabled.

Install the optional dependency:

    pip install "terminalpoker[fetchai]"

Run the advisor as a standalone agent (e.g. to register it on Agentverse):

    python -m terminalpoker.fetchai_bridge
"""

from __future__ import annotations

import asyncio
import random
import socket
import threading
import time
from dataclasses import dataclass
from typing import List, Optional

from .ai import decide, estimate_equity
from .cards import Card, Rank, Suit
from .player import Action, Player

# ---------------------------------------------------------------------------
# Optional fetch.ai dependency.
# ---------------------------------------------------------------------------

try:
    from uagents import Agent, Context, Model  # type: ignore
    from uagents.communication import send_sync_message  # type: ignore
    from uagents.resolver import RulesBasedResolver  # type: ignore
    HAVE_UAGENTS = True
except ImportError:  # pragma: no cover - exercised when dep is absent
    HAVE_UAGENTS = False

    class Model:  # minimal stand-in so the message classes still import
        pass


# ---------------------------------------------------------------------------
# Wire format: the messages exchanged with the fetch.ai agent.
# ---------------------------------------------------------------------------

class AdviceRequest(Model):
    hole: List[str]
    board: List[str] = []
    stack: int = 1000
    to_call: int = 0
    pot: int = 0
    big_blind: int = 10
    num_opponents: int = 1


class AdviceResponse(Model):
    action: str
    amount: int
    equity: float
    reasoning: str


# ---------------------------------------------------------------------------
# Card (de)serialization so hand states can travel over the wire as strings.
# ---------------------------------------------------------------------------

_RANK_FROM_CODE = {
    "2": Rank.TWO, "3": Rank.THREE, "4": Rank.FOUR, "5": Rank.FIVE,
    "6": Rank.SIX, "7": Rank.SEVEN, "8": Rank.EIGHT, "9": Rank.NINE,
    "T": Rank.TEN, "J": Rank.JACK, "Q": Rank.QUEEN, "K": Rank.KING,
    "A": Rank.ACE,
}
_SUIT_FROM_CODE = {
    "c": Suit.CLUBS, "d": Suit.DIAMONDS, "h": Suit.HEARTS, "s": Suit.SPADES,
}


def parse_card(code: str) -> Card:
    """Parse a compact card code like 'As', 'Td', '2c' into a Card."""
    code = code.strip()
    if len(code) < 2:
        raise ValueError(f"Bad card code: {code!r}")
    rank = _RANK_FROM_CODE[code[:-1].upper()]
    suit = _SUIT_FROM_CODE[code[-1].lower()]
    return Card(rank, suit)


def parse_cards(codes: List[str]) -> List[Card]:
    return [parse_card(c) for c in codes]


# ---------------------------------------------------------------------------
# Framework-free advisor (the brains; no fetch.ai needed).
# ---------------------------------------------------------------------------

@dataclass
class HandAdvice:
    action: str
    amount: int
    equity: float
    reasoning: str


def advise(
    hole: List[str],
    board: List[str],
    stack: int,
    to_call: int,
    pot: int,
    big_blind: int = 10,
    min_raise: Optional[int] = None,
    num_opponents: int = 1,
    aggression: float = 0.5,
    seed: Optional[int] = None,
) -> HandAdvice:
    """Recommend an action for a given hand state.

    `hole` and `board` are lists of compact card codes (e.g. ['As', 'Kd']).
    """
    rng = random.Random(seed)
    hole_cards = parse_cards(hole)
    board_cards = parse_cards(board)
    equity = estimate_equity(hole_cards, board_cards, max(1, num_opponents), rng, 400)

    proxy = Player(name="advisor", stack=stack, aggression=aggression)
    proxy.hole = hole_cards
    proxy.bet = 0
    decision = decide(
        player=proxy,
        board=board_cards,
        to_call=to_call,
        pot=pot,
        min_raise=min_raise if min_raise is not None else big_blind,
        big_blind=big_blind,
        n_active_opponents=num_opponents,
        rng=rng,
    )

    pot_odds = (to_call / (pot + to_call)) if (pot + to_call) > 0 else 0.0
    reasoning = (
        f"Win equity ~{equity:.0%} vs {num_opponents} opp; "
        f"pot odds {pot_odds:.0%}. "
    )
    if decision.action in (Action.BET, Action.RAISE, Action.ALL_IN):
        reasoning += "Equity supports applying pressure."
    elif decision.action == Action.CALL:
        reasoning += "Equity beats the price to continue."
    elif decision.action == Action.CHECK:
        reasoning += "No need to invest; take a free card."
    else:
        reasoning += "Price is too high for the equity; fold."

    return HandAdvice(
        action=decision.action.value,
        amount=decision.amount,
        equity=round(equity, 4),
        reasoning=reasoning,
    )


# ---------------------------------------------------------------------------
# The real fetch.ai uAgent.
# ---------------------------------------------------------------------------

def build_advisor_agent(port: int = 8123, seed: str = "terminalpoker advisor"):
    """Build the poker advisor uAgent. Requires the `uagents` package."""
    if not HAVE_UAGENTS:  # pragma: no cover
        raise SystemExit(
            "fetch.ai support needs the 'uagents' package.\n"
            "Install it with:  pip install \"terminalpoker[fetchai]\""
        )

    endpoint = f"http://127.0.0.1:{port}/submit"
    agent = Agent(name="terminalpoker_advisor", seed=seed,
                  port=port, endpoint=[endpoint])

    @agent.on_message(model=AdviceRequest, replies=AdviceResponse)
    async def _handle(ctx: "Context", sender: str, msg: AdviceRequest) -> None:
        ctx.logger.info(f"advice request from {sender}: {msg.hole} | {msg.board}")
        rec = advise(
            hole=msg.hole, board=msg.board, stack=msg.stack,
            to_call=msg.to_call, pot=msg.pot, big_blind=msg.big_blind,
            num_opponents=msg.num_opponents,
        )
        await ctx.send(sender, AdviceResponse(
            action=rec.action, amount=rec.amount,
            equity=rec.equity, reasoning=rec.reasoning,
        ))

    return agent, endpoint


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class PokerAdvisorClient:
    """Runs the advisor uAgent locally and queries it over the uAgents protocol.

    This is the genuine fetch.ai path: every `get_advice()` call serializes an
    `AdviceRequest`, sends it to the agent's HTTP endpoint, and the agent replies
    with an `AdviceResponse` envelope — exactly how two fetch.ai agents talk.
    """

    def __init__(self, port: Optional[int] = None,
                 seed: str = "terminalpoker advisor") -> None:
        if not HAVE_UAGENTS:
            raise RuntimeError(
                "fetch.ai mode needs 'uagents'. Install: "
                'pip install "terminalpoker[fetchai]"')
        self.port = port or _free_port()
        self.agent, self.endpoint = build_advisor_agent(self.port, seed)
        self.address = self.agent.address
        self._resolver = RulesBasedResolver({self.address: self.endpoint})
        self._thread: Optional[threading.Thread] = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, timeout: float = 20.0) -> "PokerAdvisorClient":
        self._thread = threading.Thread(target=self.agent.run, daemon=True)
        self._thread.start()
        if not self._wait_for_port(timeout):
            raise RuntimeError("fetch.ai advisor agent failed to start in time.")
        # Give the message handler a beat to register.
        time.sleep(0.5)
        return self

    def _wait_for_port(self, timeout: float) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            with socket.socket() as s:
                s.settimeout(0.5)
                if s.connect_ex(("127.0.0.1", self.port)) == 0:
                    return True
            time.sleep(0.3)
        return False

    def get_advice(self, req: AdviceRequest, timeout: int = 25) -> HandAdvice:
        async def _ask():
            return await send_sync_message(
                destination=self.address,
                message=req,
                response_type=AdviceResponse,
                resolver=self._resolver,
                timeout=timeout,
            )

        resp = asyncio.run(_ask())
        if not isinstance(resp, AdviceResponse):
            raise RuntimeError(f"Unexpected reply from advisor agent: {resp!r}")
        return HandAdvice(resp.action, resp.amount, resp.equity, resp.reasoning)


def main() -> None:  # pragma: no cover - long-running, needs uagents
    agent, endpoint = build_advisor_agent()
    print(f"terminalpoker advisor agent running at: {agent.address}")
    print(f"local endpoint: {endpoint}")
    agent.run()


if __name__ == "__main__":  # pragma: no cover
    main()
