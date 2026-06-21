import CopyCommand from "./CopyCommand";

export default function Home() {
  return (
    <main>
      {/* ───────────────── Hero ───────────────── */}
      <section className="hero">
        <div className="suits" aria-hidden>
          <span className="s-red">♥</span>
          <span>♠</span>
          <span className="s-red">♦</span>
          <span>♣</span>
        </div>
        <h1 className="title">
          Terminal&nbsp;Poker
        </h1>
        <p className="tagline">
          Play No-Limit Texas Hold&apos;em right in your terminal — against AI
          opponents that actually think, with a real{" "}
          <span className="fetch">fetch.ai</span> agent advising your live games.
        </p>

        <div className="install">
          <CopyCommand command="pip install terminalpoker" />
          <div className="run-hint">
            then just run <code>terminalpoker</code>
          </div>
        </div>

        <div className="install-alts">
          <span>Prefer an isolated install?</span>
          <CopyCommand command="pipx install terminalpoker" />
          <span>With the fetch.ai advisor:</span>
          <CopyCommand command={`pip install "terminalpoker[fetchai]"`} />
        </div>

        <div className="badges">
          <span className="badge">Pure-Python engine</span>
          <span className="badge">Zero core deps</span>
          <span className="badge">fetch.ai uAgent</span>
          <span className="badge">10/10 tests passing</span>
        </div>
      </section>

      {/* ───────────────── Terminal demo (real screenshot) ───────────────── */}
      <section className="demo">
        <figure className="shot">
          <img
            src="/gameplay.png"
            alt="Terminal Poker gameplay: rendered hole cards, the dealer button, pot, and action prompt running in a real terminal"
            width={1248}
            height={990}
          />
          <figcaption>
            Real gameplay — your hole cards, the dealer button, the live pot, and
            your move prompt, all in the terminal.
          </figcaption>
        </figure>
      </section>

      {/* ───────────────── How it works ───────────────── */}
      <section className="block">
        <h2>How it works</h2>
        <div className="grid">
          <div className="card">
            <div className="card-ico">🃏</div>
            <h3>A real poker engine</h3>
            <p>
              Full No-Limit Hold&apos;em: blinds, position, every betting round,
              all-ins, side pots and showdowns. A fast direct hand evaluator
              ranks 7-card hands — cross-checked against brute force on 20,000
              hands with zero mismatches.
            </p>
          </div>
          <div className="card">
            <div className="card-ico">🤖</div>
            <h3>AI that thinks</h3>
            <p>
              Each opponent has a personality (aggressive, tight, bluffy) and
              decides by <strong>Monte Carlo equity simulation</strong> —
              dealing out thousands of random run-outs to estimate its real win
              probability, then weighing it against the pot odds.
            </p>
          </div>
          <div className="card">
            <div className="card-ico">🌈</div>
            <h3>Lives in your terminal</h3>
            <p>
              Rendered cards, the dealer button, live pot, and your current best
              hand — all drawn with ANSI color. One <code>pip install</code> puts
              the <code>terminalpoker</code> command on your PATH. No GUI, no
              browser, no account.
            </p>
          </div>
        </div>
      </section>

      {/* ───────────────── fetch.ai integration ───────────────── */}
      <section className="block fetch-block">
        <h2>
          How it integrates <span className="fetch">fetch.ai</span>
        </h2>
        <p className="lead">
          The same equity engine that powers the bots runs as a genuine{" "}
          <a href="https://fetch.ai" target="_blank" rel="noreferrer">
            fetch.ai
          </a>{" "}
          <strong>uAgent</strong>. Start a real online game in advisor mode and
          every recommendation is a real request/response over the uAgents
          message protocol — not a local function call.
        </p>

        <div className="diagram">
          <div className="node app">
            <div className="node-title">terminalpoker</div>
            <div className="node-sub">your live PokerNow hand</div>
          </div>
          <div className="flow">
            <div className="arrow">
              <span className="msg">AdviceRequest</span>
              <span className="line">──────▶</span>
            </div>
            <div className="arrow back">
              <span className="line">◀──────</span>
              <span className="msg">AdviceResponse</span>
            </div>
          </div>
          <div className="node agent">
            <div className="node-title">fetch.ai uAgent</div>
            <div className="node-sub">agent1q… · computes equity</div>
          </div>
        </div>

        <div className="fetch-steps">
          <ol>
            <li>
              <strong>You relay the hand</strong> — your cards, the board, the
              pot, the bet to call. Terminal Poker mirrors it on screen.
            </li>
            <li>
              <strong>It messages the agent.</strong> The hand state is
              serialized into an <code>AdviceRequest</code> and sent to the
              uAgent&apos;s HTTP endpoint — exactly how two fetch.ai agents talk.
            </li>
            <li>
              <strong>The agent answers.</strong> It runs the Monte Carlo equity
              engine and replies with an <code>AdviceResponse</code>: the +EV
              action, bet sizing, win-equity, and a one-line rationale.
            </li>
            <li>
              <strong>You make the move.</strong> It&apos;s advice-only — Terminal
              Poker never acts on a third-party table, so it stays fair and
              within site rules.
            </li>
          </ol>
        </div>

        <div className="advice-demo">
          <div className="window small">
            <div className="bar">
              <span className="dot r" />
              <span className="dot y" />
              <span className="dot g" />
              <span className="bar-title">terminalpoker --mode real --fetchai</span>
            </div>
            <pre className="screen">
{`  Advisor: live fetch.ai uAgent agent1qdgq2ng5tu…

  Your hand:  `}<span className="c-card">A♠</span>{` `}<span className="c-card">K♠</span>{`
  Board:      `}<span className="c-card">A♥</span>{` `}<span className="c-card">7♦</span>{` `}<span className="c-card">2♣</span>{`
  Pot $120   To call $40   Opponents 2

  `}<span className="c-good">▶ advisor (fetch.ai agent):  RAISE to ~$214</span>{`
  Win equity ~81% vs 2 opp; pot odds 25%.
  Equity supports applying pressure.
  (Make the move yourself in the real client.)`}
            </pre>
          </div>
        </div>

        <p className="verify">
          Don&apos;t take our word for it —{" "}
          <code>pytest tests/test_fetchai.py</code> boots the uAgent and
          round-trips advice over the protocol. ✅
        </p>
      </section>

      {/* ───────────────── Quick start ───────────────── */}
      <section className="block">
        <h2>Get playing in 10 seconds</h2>
        <div className="steps-cmds">
          <div>
            <span className="step-n">1</span>
            <span className="step-label">Install</span>
            <CopyCommand command="pip install terminalpoker" />
          </div>
          <div>
            <span className="step-n">2</span>
            <span className="step-label">Play vs AI</span>
            <CopyCommand command="terminalpoker" />
          </div>
          <div>
            <span className="step-n">3</span>
            <span className="step-label">Advise a real game with fetch.ai</span>
            <CopyCommand command="terminalpoker --mode real --fetchai" />
          </div>
        </div>
        <p className="controls">
          In-game controls: <kbd>f</kbd> fold · <kbd>k</kbd> check ·{" "}
          <kbd>c</kbd> call · <kbd>r 60</kbd> raise · <kbd>a</kbd> all-in ·{" "}
          <kbd>q</kbd> quit
        </p>
      </section>

      <footer className="footer">
        <p>
          Terminal Poker · MIT licensed · built for the hackathon with a real
          fetch.ai uAgent
        </p>
        <p className="suits-sm" aria-hidden>
          ♠ <span className="s-red">♥</span> <span className="s-red">♦</span> ♣
        </p>
      </footer>
    </main>
  );
}
