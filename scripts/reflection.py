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

from codex_trader.reflection import build_reflection_markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a reflection note from ranked backtest results.")
    parser.add_argument("--input", required=True, help="Path to ranked JSON")
    parser.add_argument("--output", required=True, help="Path to markdown output")
    args = parser.parse_args()

    input_path = Path(args.input)
    with input_path.open("r", encoding="utf-8") as handle:
        ranked = json.load(handle)

    markdown = build_reflection_markdown(ranked)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    main()
