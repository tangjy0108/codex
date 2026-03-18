# Agent Workflow

This repository is intended for iterative strategy research with Codex or another coding agent.

## Objective

Improve strategy quality through repeated cycles of:

1. propose structured candidates
2. run deterministic backtests
3. review ranked outcomes
4. write down failures and stable patterns
5. mutate only from evidence

## Non-negotiables

- Never use future bars to generate a signal for the same bar execution.
- Treat train, validation, and out-of-sample as separate phases.
- Do not optimize on out-of-sample results.
- Prefer small strategy mutations over wholesale rewrites.
- Keep candidate rules machine-readable JSON, not prose.
- Store why a strategy failed, not only why a winner worked.

## Round protocol

### Inputs

- historical OHLCV CSV
- previous round ranked results JSON
- previous reflection markdown

### Outputs

- `strategies/candidates_round_N.json`
- `outputs/round_N_backtest.json`
- `outputs/round_N_ranked.json`
- `memory/round_N_reflection.md`
- `strategies/candidates_round_N_plus_1.json`

## Candidate generation rules

- Generate 10-20 candidates per round
- Use only supported features and operators from the schema
- Keep `position.size_pct` at or below `1.0`
- Limit each strategy to one clear idea
- Tag each strategy with a family such as `breakout`, `mean_reversion`, or `trend_pullback`

## Reflection checklist

When reviewing a round, answer these questions:

1. Which strategy families survived validation, not just training?
2. Which entry conditions appear in repeated losers?
3. Are winners dependent on a narrow parameter range?
4. Are returns coming from a few oversized trades or from many stable ones?
5. Which regime seems to break the current family?

## Good mutation examples

- `sma_20` to `sma_30`
- add a volume confirmation filter
- reduce `max_holding_bars`
- tighten a stop-loss slightly
- swap breakout threshold from `highest_high_20` to `highest_high_50`

## Bad mutation examples

- changing five dimensions at once
- inventing unsupported features
- rewriting a trend strategy into an unrelated mean-reversion idea and calling it a mutation
- using final equity alone as the selection metric
