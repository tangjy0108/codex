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
from codex_trader.data import load_ohlcv_csv, slice_bars
from codex_trader.ranking import rank_backtests, rank_split_backtests
from codex_trader.reflection import build_reflection_markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a full research round.")
    parser.add_argument("--data", required=True, help="Path to OHLCV CSV")
    parser.add_argument("--candidates", required=True, help="Path to candidate JSON")
    parser.add_argument("--round-name", required=True, help="Logical round name, e.g. round_001")
    parser.add_argument("--output-dir", required=True, help="Directory for outputs")
    parser.add_argument("--split-config", help="Optional JSON file with train/validation/out_of_sample ranges")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    memory_dir = output_dir / "memory"
    memory_dir.mkdir(parents=True, exist_ok=True)

    bars = load_ohlcv_csv(args.data)
    if args.split_config:
        split_config = json.loads(Path(args.split_config).read_text(encoding="utf-8"))
        train_bars = slice_bars(bars, end=split_config["train"]["end"])
        validation_bars = slice_bars(bars, end=split_config["validation"]["end"])

        train_results = [
            result.to_dict()
            for result in backtest_candidates(
                train_bars,
                args.candidates,
                trade_start=split_config["train"]["start"],
                trade_end=split_config["train"]["end"],
            )
        ]
        validation_results = [
            result.to_dict()
            for result in backtest_candidates(
                validation_bars,
                args.candidates,
                trade_start=split_config["validation"]["start"],
                trade_end=split_config["validation"]["end"],
            )
        ]

        (output_dir / f"{args.round_name}_train_backtest.json").write_text(
            json.dumps(train_results, indent=2),
            encoding="utf-8",
        )
        (output_dir / f"{args.round_name}_validation_backtest.json").write_text(
            json.dumps(validation_results, indent=2),
            encoding="utf-8",
        )

        ranked = rank_split_backtests(train_results, validation_results)
        ranked_path = output_dir / f"{args.round_name}_ranked.json"
        ranked_path.write_text(json.dumps(ranked, indent=2), encoding="utf-8")

        if split_config.get("out_of_sample") and ranked:
            champion = ranked[0]["strategy"]
            champion_path = output_dir / f"{args.round_name}_champion.json"
            champion_path.write_text(json.dumps([champion], indent=2), encoding="utf-8")
            oos_bars = slice_bars(bars, end=split_config["out_of_sample"]["end"])
            oos_results = [
                result.to_dict()
                for result in backtest_candidates(
                    oos_bars,
                    str(champion_path),
                    trade_start=split_config["out_of_sample"]["start"],
                    trade_end=split_config["out_of_sample"]["end"],
                )
            ]
            (output_dir / f"{args.round_name}_out_of_sample.json").write_text(
                json.dumps(oos_results, indent=2),
                encoding="utf-8",
            )
    else:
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
