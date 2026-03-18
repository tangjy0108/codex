# Round Reflection

## Top strategies
- `trend_follow_ema` score=1695.53, net_return=1.72%, drawdown=2.20%, trades=5
- `mean_reversion_rsi` score=-15.00, net_return=0.00%, drawdown=0.00%, trades=0
- `short_trend_ema` score=-39.18, net_return=-2.10%, drawdown=2.23%, trades=4

## Weakest strategies
- `trend_follow_ema` score=1695.53, net_return=1.72%, drawdown=2.20%, trades=5
- `mean_reversion_rsi` score=-15.00, net_return=0.00%, drawdown=0.00%, trades=0
- `short_trend_ema` score=-39.18, net_return=-2.10%, drawdown=2.23%, trades=4

## Pattern notes
- Top tags seen most often: trend (2), ema (1), mean_reversion (1)
- Weak tags seen most often: trend (2), ema (1), mean_reversion (1)
- Most common exit reasons: signal_exit (8), final_bar (1)

## Next-round guidance
- Mutate the strongest family with only one or two parameter changes at a time.
- Remove conditions that repeatedly appear in low-trade-count losers.
- Keep testing on validation before touching out-of-sample.
