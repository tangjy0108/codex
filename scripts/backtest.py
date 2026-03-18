#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from codex_trader.backtest import backtest_candidates
from codex_trader.data import load_ohlcv_csv


def main() -> None:
    parser = argparse.ArgumentParser(description="Run deterministic backtests for candidate strategies.")
    parser.add_argument("--data", required=True, help="Path to OHLCV CSV")
    parser.add_argument("--candidates", required=True, help="Path to candidate JSON")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    bars = load_ohlcv_csv(args.data)
    results = backtest_candidates(bars, args.candidates)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump([result.to_dict() for result in results], handle, indent=2)


if __name__ == "__main__":
    main()
