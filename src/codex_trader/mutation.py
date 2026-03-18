from __future__ import annotations

import copy
import random
import re
from typing import Any


FEATURE_WITH_WINDOW = re.compile(r"^(sma|ema|highest_high|highest_close|lowest_low|lowest_close|volume_sma|rsi|atr)_(\d+)$")


def mutate_ranked_results(
    ranked_results: list[dict[str, Any]],
    population_size: int,
    elite_count: int = 2,
    seed: int = 7,
) -> list[dict[str, Any]]:
    if not ranked_results:
        raise ValueError("ranked_results must not be empty")

    rng = random.Random(seed)
    parents = [copy.deepcopy(item["strategy"]) for item in ranked_results[: max(1, elite_count)]]
    next_generation: list[dict[str, Any]] = [copy.deepcopy(parent) for parent in parents]

    child_index = 0
    while len(next_generation) < population_size:
        parent = copy.deepcopy(parents[child_index % len(parents)])
        mutated = _mutate_strategy(parent, rng, child_index)
        next_generation.append(mutated)
        child_index += 1
    return next_generation[:population_size]


def _mutate_strategy(strategy: dict[str, Any], rng: random.Random, child_index: int) -> dict[str, Any]:
    original_name = strategy["name"]
    strategy["name"] = f"{original_name}_m{child_index + 1}"
    strategy["description"] = strategy["description"] + " Mutated from a higher-ranked parent."
    strategy["tags"] = sorted(set(strategy.get("tags", []) + ["mutated"]))

    for block_name in ("entry", "exit"):
        block = strategy.get(block_name, {})
        for list_name in ("all", "any"):
            for condition in block.get(list_name, []):
                condition["lhs"] = _mutate_feature(condition["lhs"], rng)
                rhs = condition["rhs"]
                if isinstance(rhs, str):
                    condition["rhs"] = _mutate_feature(rhs, rng)
                else:
                    condition["rhs"] = round(_mutate_number(float(rhs), rng, floor=0.0), 6)

    risk = strategy["risk"]
    risk["stop_loss_pct"] = round(_mutate_number(risk["stop_loss_pct"], rng, floor=0.001), 6)
    risk["take_profit_pct"] = round(_mutate_number(risk["take_profit_pct"], rng, floor=0.001), 6)
    risk["max_holding_bars"] = max(1, int(round(_mutate_number(risk["max_holding_bars"], rng, floor=1.0))))

    position = strategy["position"]
    position["size_pct"] = round(min(1.0, max(0.1, _mutate_number(position["size_pct"], rng, floor=0.1))), 4)
    return strategy


def _mutate_feature(feature_name: str, rng: random.Random) -> str:
    match = FEATURE_WITH_WINDOW.match(feature_name)
    if not match:
        return feature_name

    prefix, raw_window = match.groups()
    window = int(raw_window)
    delta = rng.choice([-10, -5, -2, 2, 5, 10])
    if prefix == "rsi":
        delta = rng.choice([-4, -2, 2, 4])
    new_window = max(2, window + delta)
    return f"{prefix}_{new_window}"


def _mutate_number(value: float, rng: random.Random, floor: float) -> float:
    multiplier = rng.uniform(0.85, 1.15)
    return max(floor, value * multiplier)

