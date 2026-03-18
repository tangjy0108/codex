# Backtesting Notes

This engine is intentionally conservative in a few places because false confidence is worse than slower iteration.

## Signal timing

- A strategy evaluates conditions on bar `t-1`
- Orders are sent for bar `t` open
- This prevents using bar `t` close to decide an entry at bar `t` open

## Feature timing

All rolling indicators are computed with historical values only.
For example, `sma_20` on row `t-1` uses bars up to `t-1`, never bar `t`.

## Intrabar exits

After entering on the open, the strategy may still hit stop-loss or take-profit during the same bar.

If both are touched in the same bar:

- long positions assume the stop is hit first
- short positions assume the stop is hit first

That is a conservative tie-breaker.

## Gaps

If the market gaps beyond the stop or take-profit level at the next open, the exit is filled at the open, not at the stale stop/take price.

## Validation discipline

Recommended data split:

1. train: idea generation and first-pass fitting
2. validation: choose families and reject fragile strategies
3. out-of-sample: final untouched check

Do not mutate a strategy after seeing its out-of-sample result.

## Important missing realism

This first scaffold still simplifies reality:

- no partial fills
- no funding or borrow costs
- no latency model
- no multi-position portfolio logic
- no walk-forward optimizer yet

That is acceptable for a first research harness, but not for production deployment.

