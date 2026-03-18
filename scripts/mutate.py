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

from codex_trader.mutation import mutate_ranked_results


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the next candidate generation from ranked results.")
    parser.add_argument("--input", required=True, help="Ranked JSON path")
    parser.add_argument("--output", required=True, help="Next-generation candidate JSON path")
    parser.add_argument("--population-size", type=int, default=12, help="How many strategies to emit")
    parser.add_argument("--elite-count", type=int, default=2, help="How many top strategies to keep unchanged")
    parser.add_argument("--seed", type=int, default=7, help="Random seed for repeatable mutations")
    args = parser.parse_args()

    input_path = Path(args.input)
    ranked = json.loads(input_path.read_text(encoding="utf-8"))
    next_generation = mutate_ranked_results(
        ranked_results=ranked,
        population_size=args.population_size,
        elite_count=args.elite_count,
        seed=args.seed,
    )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(next_generation, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
