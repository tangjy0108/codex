from __future__ import annotations

from collections import deque
from typing import Iterable

from .types import Bar


BASE_FEATURES = {"open", "high", "low", "close", "volume"}


def collect_feature_names(strategies: Iterable[dict]) -> set[str]:
    names: set[str] = set(BASE_FEATURES)
    for strategy in strategies:
        for block_name in ("entry", "exit"):
            block = strategy.get(block_name, {})
            for list_name in ("all", "any"):
                for condition in block.get(list_name, []):
                    names.add(condition["lhs"])
                    rhs = condition["rhs"]
                    if isinstance(rhs, str):
                        names.add(rhs)
    return names


def compute_feature_rows(bars: list[Bar], feature_names: set[str]) -> list[dict[str, float | None]]:
    rows: list[dict[str, float | None]] = [{name: None for name in feature_names} for _ in bars]
    for index, bar in enumerate(bars):
        if "open" in feature_names:
            rows[index]["open"] = bar.open
        if "high" in feature_names:
            rows[index]["high"] = bar.high
        if "low" in feature_names:
            rows[index]["low"] = bar.low
        if "close" in feature_names:
            rows[index]["close"] = bar.close
        if "volume" in feature_names:
            rows[index]["volume"] = bar.volume

    for name in sorted(feature_names):
        if name in BASE_FEATURES:
            continue
        values = _compute_feature_series(bars, name)
        for index, value in enumerate(values):
            rows[index][name] = value
    return rows


def _compute_feature_series(bars: list[Bar], feature_name: str) -> list[float | None]:
    if feature_name.startswith("sma_"):
        window = _parse_window(feature_name, "sma_")
        return _rolling_mean([bar.close for bar in bars], window)
    if feature_name.startswith("ema_"):
        window = _parse_window(feature_name, "ema_")
        return _ema([bar.close for bar in bars], window)
    if feature_name.startswith("highest_high_"):
        window = _parse_window(feature_name, "highest_high_")
        return _rolling_extreme([bar.high for bar in bars], window, max)
    if feature_name.startswith("highest_close_"):
        window = _parse_window(feature_name, "highest_close_")
        return _rolling_extreme([bar.close for bar in bars], window, max)
    if feature_name.startswith("lowest_low_"):
        window = _parse_window(feature_name, "lowest_low_")
        return _rolling_extreme([bar.low for bar in bars], window, min)
    if feature_name.startswith("lowest_close_"):
        window = _parse_window(feature_name, "lowest_close_")
        return _rolling_extreme([bar.close for bar in bars], window, min)
    if feature_name.startswith("volume_sma_"):
        window = _parse_window(feature_name, "volume_sma_")
        return _rolling_mean([bar.volume for bar in bars], window)
    if feature_name.startswith("rsi_"):
        window = _parse_window(feature_name, "rsi_")
        return _rsi([bar.close for bar in bars], window)
    if feature_name.startswith("atr_"):
        window = _parse_window(feature_name, "atr_")
        return _atr(bars, window)
    if feature_name == "return_1":
        return _return_1([bar.close for bar in bars])
    raise ValueError(f"Unsupported feature: {feature_name}")


def _parse_window(feature_name: str, prefix: str) -> int:
    try:
        value = int(feature_name.removeprefix(prefix))
    except ValueError as exc:
        raise ValueError(f"Invalid feature window in {feature_name}") from exc
    if value <= 0:
        raise ValueError(f"Feature window must be positive: {feature_name}")
    return value


def _rolling_mean(values: list[float], window: int) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    queue: deque[float] = deque()
    running_total = 0.0
    for index, value in enumerate(values):
        queue.append(value)
        running_total += value
        if len(queue) > window:
            running_total -= queue.popleft()
        if len(queue) == window:
            result[index] = running_total / window
    return result


def _rolling_extreme(values: list[float], window: int, func) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    queue: deque[float] = deque()
    for index, value in enumerate(values):
        queue.append(value)
        if len(queue) > window:
            queue.popleft()
        if len(queue) == window:
            result[index] = func(queue)
    return result


def _ema(values: list[float], window: int) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    multiplier = 2.0 / (window + 1)
    running: float | None = None
    queue: deque[float] = deque()
    for index, value in enumerate(values):
        queue.append(value)
        if running is None:
            if len(queue) < window:
                continue
            if len(queue) > window:
                queue.popleft()
            running = sum(queue) / window
            result[index] = running
            continue
        running = ((value - running) * multiplier) + running
        result[index] = running
    return result


def _return_1(values: list[float]) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    for index in range(1, len(values)):
        previous = values[index - 1]
        result[index] = (values[index] / previous) - 1.0 if previous else None
    return result


def _rsi(values: list[float], window: int) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    if len(values) <= window:
        return result

    gains = [0.0] * len(values)
    losses = [0.0] * len(values)
    for index in range(1, len(values)):
        delta = values[index] - values[index - 1]
        gains[index] = max(delta, 0.0)
        losses[index] = max(-delta, 0.0)

    avg_gain = sum(gains[1 : window + 1]) / window
    avg_loss = sum(losses[1 : window + 1]) / window
    rs = float("inf") if avg_loss == 0 else avg_gain / avg_loss
    result[window] = 100.0 - (100.0 / (1.0 + rs))

    for index in range(window + 1, len(values)):
        avg_gain = ((avg_gain * (window - 1)) + gains[index]) / window
        avg_loss = ((avg_loss * (window - 1)) + losses[index]) / window
        rs = float("inf") if avg_loss == 0 else avg_gain / avg_loss
        result[index] = 100.0 - (100.0 / (1.0 + rs))
    return result


def _atr(bars: list[Bar], window: int) -> list[float | None]:
    true_ranges: list[float] = [0.0] * len(bars)
    for index, bar in enumerate(bars):
        if index == 0:
            true_ranges[index] = bar.high - bar.low
            continue
        prev_close = bars[index - 1].close
        true_ranges[index] = max(
            bar.high - bar.low,
            abs(bar.high - prev_close),
            abs(bar.low - prev_close),
        )
    return _rolling_mean(true_ranges, window)
