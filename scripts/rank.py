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

from codex_trader.ranking import rank_backtests


def main() -> None:
    parser = argparse.ArgumentParser(description="Rank backtest results.")
    parser.add_argument("--input", required=True, help="Path to backtest JSON")
    parser.add_argument("--output", required=True, help="Output ranked JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    with input_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    ranked = rank_backtests(payload)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(ranked, handle, indent=2)


if __name__ == "__main__":
    main()
