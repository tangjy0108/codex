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
from codex_trader.ranking import rank_backtests
from codex_trader.reflection import build_reflection_markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a full research round.")
    parser.add_argument("--data", required=True, help="Path to OHLCV CSV")
    parser.add_argument("--candidates", required=True, help="Path to candidate JSON")
    parser.add_argument("--round-name", required=True, help="Logical round name, e.g. round_001")
    parser.add_argument("--output-dir", required=True, help="Directory for outputs")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    memory_dir = output_dir / "memory"
    memory_dir.mkdir(parents=True, exist_ok=True)

    bars = load_ohlcv_csv(args.data)
    backtests = backtest_candidates(bars, args.candidates)
    backtest_path = output_dir / f"{args.round_name}_backtest.json"
    with backtest_path.open("w", encoding="utf-8") as handle:
        json.dump([result.to_dict() for result in backtests], handle, indent=2)

    ranked = rank_backtests(json.loads(backtest_path.read_text(encoding="utf-8")))
    ranked_path = output_dir / f"{args.round_name}_ranked.json"
    ranked_path.write_text(json.dumps(ranked, indent=2), encoding="utf-8")

    reflection_path = memory_dir / f"{args.round_name}_reflection.md"
    reflection_path.write_text(build_reflection_markdown(ranked), encoding="utf-8")


if __name__ == "__main__":
    main()
