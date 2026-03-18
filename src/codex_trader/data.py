from __future__ import annotations

import csv
from pathlib import Path

from .types import Bar


REQUIRED_COLUMNS = ("timestamp", "open", "high", "low", "close", "volume")


def load_ohlcv_csv(path: str | Path) -> list[Bar]:
    csv_path = Path(path)
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in REQUIRED_COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            joined = ", ".join(missing)
            raise ValueError(f"CSV is missing required columns: {joined}")

        bars: list[Bar] = []
        for row in reader:
            bars.append(
                Bar(
                    timestamp=row["timestamp"],
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row["volume"]),
                )
            )
    if not bars:
        raise ValueError("CSV contains no rows")

    bars.sort(key=lambda bar: bar.timestamp)
    return bars


def slice_bars(
    bars: list[Bar],
    *,
    start: str | None = None,
    end: str | None = None,
) -> list[Bar]:
    selected = [
        bar
        for bar in bars
        if (start is None or bar.timestamp >= start) and (end is None or bar.timestamp <= end)
    ]
    if not selected:
        range_text = f"start={start!r}, end={end!r}"
        raise ValueError(f"No bars matched slice {range_text}")
    return selected
