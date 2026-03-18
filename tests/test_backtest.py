from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from codex_trader.backtest import run_backtest
from codex_trader.features import compute_feature_rows
from codex_trader.strategy import parse_strategy
from codex_trader.types import Bar


class BacktestTests(unittest.TestCase):
    def test_signal_executes_on_next_open_not_same_bar(self) -> None:
        bars = [
            Bar("t0", 100, 100, 100, 100, 1000),
            Bar("t1", 100, 120, 100, 120, 1000),
            Bar("t2", 121, 123, 121, 122, 1000),
            Bar("t3", 122, 124, 121, 123, 1000),
        ]
        strategy = parse_strategy(
            {
                "name": "late_breakout",
                "description": "Enter only after the breakout bar is closed.",
                "market": "BTCUSDT",
                "timeframe": "1h",
                "side": "long",
                "entry": {"all": [{"lhs": "close", "op": "gt", "rhs": 110}]},
                "exit": {"any": [{"lhs": "close", "op": "lt", "rhs": 0}]},
                "risk": {
                    "stop_loss_pct": 0.20,
                    "take_profit_pct": 0.20,
                    "max_holding_bars": 10,
                    "fee_bps": 0,
                    "slippage_bps": 0,
                },
                "position": {"size_pct": 1.0},
            }
        )
        feature_rows = compute_feature_rows(bars, {"close"})
        result = run_backtest(strategy, bars, feature_rows)
        self.assertEqual(len(result.trades), 1)
        self.assertEqual(result.trades[0]["entry_timestamp"], "t2")
        self.assertEqual(result.trades[0]["entry_price"], 121.0)

    def test_ambiguous_bar_uses_conservative_stop(self) -> None:
        bars = [
            Bar("t0", 100, 100, 100, 100, 1000),
            Bar("t1", 100, 101, 99, 100, 1000),
            Bar("t2", 100, 106, 94, 101, 1000),
        ]
        strategy = parse_strategy(
            {
                "name": "ambiguous",
                "description": "Enter and let the same bar touch both stop and take profit.",
                "market": "BTCUSDT",
                "timeframe": "1h",
                "side": "long",
                "entry": {"all": [{"lhs": "close", "op": "eq", "rhs": 100}]},
                "exit": {"any": [{"lhs": "close", "op": "lt", "rhs": 0}]},
                "risk": {
                    "stop_loss_pct": 0.05,
                    "take_profit_pct": 0.05,
                    "max_holding_bars": 10,
                    "fee_bps": 0,
                    "slippage_bps": 0,
                },
                "position": {"size_pct": 1.0},
            }
        )
        feature_rows = compute_feature_rows(bars, {"close"})
        result = run_backtest(strategy, bars, feature_rows)
        self.assertEqual(result.trades[0]["exit_reason"], "stop_loss_ambiguous_bar")
        self.assertEqual(result.trades[0]["exit_price"], 95.0)


if __name__ == "__main__":
    unittest.main()
