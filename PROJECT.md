# Terminal Poker

**Play No-Limit Texas Hold'em right in your terminal — against AI opponents that actually think, with a real fetch.ai agent advising your live online games.**

```bash
pip install terminalpoker
terminalpoker
```

---

## Inspiration

Poker tools live in two extremes: bloated desktop clients, or browser apps that want an account, a download, and your attention. Meanwhile every developer already lives in a terminal. We wanted the fastest possible path from "I want to play a hand" to actually playing one — `pip install`, type a command, you're at the table. And once we had a real poker brain running locally, the obvious next step was to let that brain help you in the *real* games you already play online. That's where **fetch.ai** comes in.

## What it does

Terminal Poker is an installable Python package that drops a full poker game into your terminal:

- **Real No-Limit Hold'em** — blinds, position, every betting round (preflop → flop → turn → river), all-ins, **side pots**, and showdowns.
- **AI that thinks** — each opponent has a personality (aggressive, tight, bluffy) and makes decisions using **Monte Carlo equity simulation**: it deals out hundreds of random run-outs to estimate its true win probability, then weighs it against the pot odds.
- **A real terminal UI** — rendered cards, the dealer button, the live pot, and your current best hand, all drawn with ANSI color.
- **"Join Real Game" advisor mode** — mirror a hand from a real online game (e.g. PokerNow) in your terminal and get a live +EV recommendation from a **fetch.ai uAgent**. You make the actual move, so it stays fair and within site rules.

## How fetch.ai is integrated

The same equity engine that powers the bots runs as a genuine **fetch.ai uAgent**. This is not a stub or a label — it's a real agent with its own address (`agent1q…`) and HTTP endpoint:

```
terminalpoker  ──AdviceRequest──▶   fetch.ai uAgent (agent1q…)
               ◀─AdviceResponse──        computes equity → action
```

1. You relay the live hand state (your cards, the board, the pot, the bet to call).
2. Terminal Poker serializes it into an `AdviceRequest` and sends it to the uAgent's endpoint — exactly how two fetch.ai agents communicate.
3. The agent runs the Monte Carlo engine and replies with an `AdviceResponse`: the recommended action, bet sizing, win-equity, and a one-line rationale.
4. You make the move in your real client.

This round-trip is covered by an automated test (`tests/test_fetchai.py::test_real_uagent_round_trip`) that boots the agent and queries it over the uAgents protocol. The advisor can also be run standalone (`python -m terminalpoker.fetchai_bridge`) to register on Agentverse and answer any other agent's poker questions.

## How we built it

- **Language:** Python 3.10+ (zero core dependencies — pure standard library).
- **Hand evaluator:** a fast direct 7-card ranker, cross-checked against a brute-force evaluator on 20,000 random hands with zero mismatches.
- **Engine:** UI-agnostic — the rules layer talks to a small `GameUI` protocol, which is what makes both the terminal UI and the headless tests possible.
- **AI / advisor:** Monte Carlo equity estimation + pot-odds + per-bot personality.
- **fetch.ai:** `uagents` — the advisor agent, `send_sync_message` for the request/response, and a `RulesBasedResolver` so it runs locally.
- **Landing page:** Next.js 14 (App Router, TypeScript), statically rendered.

## Challenges we ran into

- **Side pots are subtle.** A fuzz test across 60 simulated games surfaced a real bug: chips vanishing when a player over-bet and folded (an uncalled bet with no eligible winner). We fixed the pot-builder to refund uncalled chips — now chip conservation holds across thousands of hands.
- **Making fetch.ai *actually* run, not just look like it.** The first version called a local function and merely labeled it "fetch.ai." We rebuilt it into a true uAgent message round-trip and wrote a test that proves it.
- **Speed.** The naive evaluator iterated all 21 five-card combos; rewriting it as a direct evaluator keeps the AI's Monte Carlo loop fast enough to feel instant.

## Accomplishments we're proud of

- A correct, fuzz-tested poker engine (10/10 tests passing).
- A genuinely working fetch.ai integration with a verifiable round-trip.
- One-command install and play — and a clean, honest design that advises rather than secretly botting real tables.

## What's next

- A live **PokerNow websocket connector** so hand states flow into the advisor automatically (the `TableConnector` interface is already in place — the agent layer won't change).
- Publishing to PyPI and a Homebrew tap.
- Tournament mode, hand-history export, and an Agentverse-hosted advisor others can query.

## Try it

```bash
pip install terminalpoker            # play vs AI
pip install "terminalpoker[fetchai]" # + the fetch.ai advisor
terminalpoker                        # menu: 1) vs AI  2) Join Real Game
terminalpoker --mode real --fetchai  # live fetch.ai advice for a real game
```

In-game: `f` fold · `k` check · `c` call · `r 60` raise · `a` all-in · `q` quit.

**Repo:** https://github.com/AnthonyKobzar27/terminalpoker
