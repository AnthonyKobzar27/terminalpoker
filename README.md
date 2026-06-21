# ♠ ♥ Terminal Poker ♦ ♣

**Play No-Limit Texas Hold'em poker right in your terminal — against AI opponents that actually think.**

```
$ terminalpoker
```

Terminal Poker deals you into a full ring game with colorful card art, real
betting rounds (preflop / flop / turn / river), blinds, side pots, and a proper
showdown. The AI opponents each have their own personality and make decisions
using live **Monte Carlo equity estimation** — so they bluff, value-bet, and
fold just like real players.

It's built with a clean, UI-agnostic engine so it can later bridge to the
[fetch.ai](https://fetch.ai) agent ecosystem and mirror real online games.

---

## Features

- 🎴 **Real Texas Hold'em** — blinds, position, betting rounds, all-ins, side pots, showdowns.
- 🤖 **Thinking AI** — opponents estimate their win equity by simulation and play to distinct personalities (aggressive, tight, bluffy…).
- 🌈 **Colorful terminal UI** — rendered cards, the dealer button, pot tracking, and your live best hand.
- 📦 **Zero dependencies** — pure Python standard library. Installs and runs anywhere Python does.
- 🔌 **fetch.ai-ready** — an optional uAgent exposes the equity engine as a poker advisor and lays the groundwork for real-table play.

---

## Install

From PyPI (once published):

```bash
pip install terminalpoker
terminalpoker
```

From source:

```bash
git clone https://github.com/anthonykobzar/terminalpoker.git
cd terminalpoker
pip install -e .
terminalpoker
```

This installs the `terminalpoker` command onto your `PATH`.

---

## How to play

When it's your turn, type one of:

| Key            | Action                                            |
| -------------- | ------------------------------------------------- |
| `f`            | Fold                                              |
| `k`            | Check (when there's nothing to call)              |
| `c`            | Call the current bet                              |
| `r <amount>`   | Raise **to** `<amount>` (e.g. `r 60`)             |
| `b <amount>`   | Bet `<amount>` (when checked to you)              |
| `a`            | All-in                                            |
| `q`            | Quit                                              |

Your two hole cards are shown face-up at the bottom, the community cards in the
middle, and your current best five-card hand is computed for you live.

### Options

```bash
terminalpoker --players 5        # number of AI opponents (1-6)
terminalpoker --stack 2000       # starting chip stack
terminalpoker --small-blind 10 --big-blind 20
terminalpoker --name "Doyle"     # your display name
terminalpoker --speed 0          # instant AI (no thinking pauses)
terminalpoker --seed 42          # reproducible deals
```

Set `NO_COLOR=1` to disable ANSI colors.

---

## 🌐 Join a real game (advisor mode)

Pick **"Join Real Game"** from the start menu (or run `terminalpoker --mode real`)
to get **live fetch.ai-powered advice for a real online game** like
[PokerNow](https://www.pokernow.club):

```
♠ ♥  JOIN REAL GAME — fetch.ai advisor  ♦ ♣

  Your hand:  A♠ K♠      Board:  A♥ 7♦ 2♣
  Pot $120   To call $40   Stack $1500   Opponents 2

  ▶ fetch.ai advisor:  RAISE  to ~$221
  Win equity ~75% vs 2 opp; pot odds 25%. Equity supports applying pressure.
  (Make the move yourself in the real client.)
```

You relay the live state (your cards, the board, the bet) and the advisor
mirrors the hand in your terminal and recommends the +EV play — computing win
equity by Monte Carlo simulation in real time.

**It's advice-only by design.** Terminal Poker never sends actions to a
third-party table, so it stays fair and within site rules — you always make the
actual move yourself. Connectors are pluggable (`TableConnector` in
`realgame.py`); a manual relay ships today, and a live PokerNow websocket
connector can drop in without changing the advisor.

By default the advice is computed locally. Add `--fetchai` to route every
recommendation through a **real fetch.ai uAgent** (see below):

```bash
pip install "terminalpoker[fetchai]"
terminalpoker --mode real --fetchai
```

## fetch.ai integration (real, not a stub)

When the optional `uagents` package is installed, the advisor runs as a genuine
fetch.ai [uAgent](https://fetch.ai/docs). With `--fetchai`, the game starts that
agent locally and every recommendation is a real request/response over the
uAgents message protocol:

```
poker  ──AdviceRequest──▶  fetch.ai uAgent (agent1q…)  ──computes equity──┐
       ◀─AdviceResponse──         (serialized envelope over /submit)  ◀───┘
```

This round-trip is covered by `tests/test_fetchai.py::test_real_uagent_round_trip`,
which boots the agent and queries it over the protocol (the test self-skips if
`uagents` isn't installed).

Run the advisor as a standalone agent (e.g. to register it on Agentverse):

```bash
python -m terminalpoker.fetchai_bridge
```

This starts the **poker advisor agent** that any other fetch.ai agent can
message with a hand state (hole cards, board, pot, amount to call) and get back
a recommended action, bet sizing, win-equity estimate, and a short explanation.

You can also call the engine directly in Python without any agent framework:

```python
from terminalpoker.fetchai_bridge import advise

rec = advise(hole=["As", "Ks"], board=["Ah", "7d", "2c"], stack=1000,
             to_call=40, pot=120, num_opponents=2)
print(rec.action, rec.amount, f"{rec.equity:.0%}", rec.reasoning)
```

**Roadmap:** swap the manual relay for a live PokerNow websocket connector so
hand states flow into the advisor automatically — the agent layer stays the same.

---

## Architecture

```
terminalpoker/
├── cards.py          # Card, Rank, Suit, Deck
├── evaluator.py      # fast direct 5-7 card hand evaluator
├── player.py         # Player state + Action/Decision types
├── ai.py             # Monte Carlo equity + decision policy
├── game.py           # UI-agnostic No-Limit Hold'em engine
├── ui.py             # interactive terminal UI (renders + prompts)
├── render.py         # ANSI colors + card art
├── cli.py            # `terminalpoker` entry point
└── fetchai_bridge.py # optional fetch.ai uAgent + advisor
```

The engine (`game.py`) never imports the UI directly — it talks to a small
`GameUI` protocol. That separation is what makes the fetch.ai bridge and
headless testing possible.

---

## Develop & test

```bash
pip install -e ".[dev]"
pytest
```

---

## License

MIT © Anthony Kobzar
