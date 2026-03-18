# Codex Trading Research Loop

This repository is a bias-aware trading research scaffold for Codex-style workflows.
It is built around one simple idea: the model should propose structured strategies, while code handles the parts that must stay deterministic:

- data loading
- feature generation
- execution timing
- backtesting
- ranking
- reflection artifacts

The first version is intentionally narrow:

- single market CSV input
- one strategy at a time
- long or short, but only one open position
- execution on the next bar open
- conservative stop/take handling
- standard-library-only Python

## Why this repo exists

Asking a model "what do you see in BTC data?" usually produces narratives, not durable strategies.
This repo turns the loop into:

1. generate candidate strategies as JSON
2. backtest them with strict timing rules
3. rank them on validation metrics
4. write a reflection artifact
5. mutate the next generation

That is the part people often call "self-learning". The model is not updating its weights. The workflow is learning by retaining winning hypotheses and discarding weak ones.

## Bias controls

The backtester is opinionated on purpose.

- Signals are evaluated on bar `t-1`
- Orders are executed on bar `t` open
- Rolling features only use historical bars up to the evaluated bar
- If both stop-loss and take-profit are touched in the same bar, the engine picks the conservative outcome
- Fees and slippage are applied on entry and exit
- Rankings reward robustness, not just raw return

That does not remove every possible backtest mistake, but it blocks the most common accidental look-ahead path.

## Repository layout

- `src/codex_trader/`: reusable Python modules
- `scripts/`: CLI entry points
- `configs/strategy_schema.json`: candidate strategy format
- `examples/`: sample CSV and sample candidate strategies
- `docs/BACKTESTING.md`: assumptions and anti-bias notes
- `AGENTS.md`: how Codex should operate inside this repo

## Data format

Input CSV must contain these columns:

- `timestamp`
- `open`
- `high`
- `low`
- `close`
- `volume`

Timestamps are treated as ordered strings. ISO 8601 works best.

## Strategy format

Strategies are stored as JSON arrays. Each strategy has:

- metadata: `name`, `description`, `market`, `timeframe`, `side`
- `entry.all`: every condition must pass
- `exit.any`: any condition may trigger an exit
- `risk`: stop, take profit, max holding bars, fee/slippage
- `position`: percent of current equity to allocate

See [configs/strategy_schema.json](/tmp/codex/configs/strategy_schema.json) and [examples/sample_candidates.json](/tmp/codex/examples/sample_candidates.json).

## Quick start

Create a virtual environment if you want one, then run:

```bash
python3 scripts/backtest.py \
  --data examples/sample_btc_1h.csv \
  --candidates examples/sample_candidates.json \
  --output outputs/sample_backtest.json
```

Then rank the results:

```bash
python3 scripts/rank.py \
  --input outputs/sample_backtest.json \
  --output outputs/sample_ranked.json
```

And generate a reflection note for the next round:

```bash
python3 scripts/reflection.py \
  --input outputs/sample_ranked.json \
  --output memory/sample_round_reflection.md
```

Optionally generate the next candidate batch automatically:

```bash
python3 scripts/mutate.py \
  --input outputs/sample_ranked.json \
  --output outputs/sample_round_02_candidates.json \
  --population-size 12 \
  --elite-count 2
```

There is also a one-shot wrapper:

```bash
python3 scripts/run_research_round.py \
  --data examples/sample_btc_1h.csv \
  --candidates examples/sample_candidates.json \
  --round-name sample_round \
  --output-dir outputs
```

If you want train / validation / out-of-sample separation from the start:

```bash
python3 scripts/run_research_round.py \
  --data examples/sample_btc_1h.csv \
  --candidates examples/sample_candidates.json \
  --split-config configs/sample_split.json \
  --round-name sample_round \
  --output-dir outputs
```

## How to use this with Codex

This repo is designed so Codex can act as the research coordinator rather than the simulator itself.

Typical loop:

1. Codex reads the previous ranked results and reflection note
2. Codex writes the next `candidates_round_N.json`
3. The scripts run deterministic backtests
4. Codex reads the failures and keeps mutating the best families

The included mutation script gives you a deterministic baseline. Codex can replace or refine those candidates after reading the reflection note.

The detailed operating contract is in [AGENTS.md](/tmp/codex/AGENTS.md).

## Next recommended step

Before you point a model at real BTC data, create three time splits:

- train
- validation
- out-of-sample

Do not let the model revise a strategy after it has already seen out-of-sample performance.
