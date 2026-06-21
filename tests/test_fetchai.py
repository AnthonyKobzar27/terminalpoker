"""fetch.ai integration tests.

These verify the advisor genuinely works as a fetch.ai uAgent: a real
`AdviceRequest` message is serialized, sent to the agent's HTTP endpoint, and
an `AdviceResponse` envelope comes back over the uAgents protocol.

Skipped automatically if the optional `uagents` package isn't installed.
"""

import pytest

from terminalpoker.fetchai_bridge import HAVE_UAGENTS, advise

uagents = pytest.importorskip("uagents") if not HAVE_UAGENTS else None

pytestmark = pytest.mark.skipif(not HAVE_UAGENTS, reason="uagents not installed")


def test_engine_advice_is_sane():
    """The framework-free engine should fold trash and bet the nuts."""
    nuts = advise(hole=["As", "Ks"], board=["Ah", "Kh", "2c"], stack=1000,
                  to_call=20, pot=80, num_opponents=2, seed=1)
    assert nuts.action in ("raise", "bet", "all-in", "call")
    assert nuts.equity > 0.6

    trash = advise(hole=["2d", "7c"], board=[], stack=1000,
                   to_call=200, pot=120, num_opponents=4, seed=1)
    assert trash.action == "fold"


def test_real_uagent_round_trip():
    """Start the advisor uAgent and query it over the real uAgents protocol."""
    from terminalpoker.fetchai_bridge import AdviceRequest, PokerAdvisorClient

    client = PokerAdvisorClient().start(timeout=25)
    try:
        assert client.running
        assert client.address.startswith("agent1")

        rec = client.get_advice(AdviceRequest(
            hole=["As", "Ks"], board=["Ah", "7d", "2c"],
            stack=1500, to_call=40, pot=120, num_opponents=2,
        ))
        # The reply came back over the agent transport as a real HandAdvice.
        assert rec.action in ("fold", "check", "call", "bet", "raise", "all-in")
        assert 0.0 <= rec.equity <= 1.0
        assert rec.equity > 0.5  # top pair top kicker on a dry board
        assert "equity" in rec.reasoning.lower()
    finally:
        # daemon thread; nothing to join explicitly.
        pass
