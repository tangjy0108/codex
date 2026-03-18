from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .types import Condition, PositionConfig, RiskConfig, RuleBlock, Strategy


SUPPORTED_OPS = {"gt", "gte", "lt", "lte", "eq"}


def load_candidate_dicts(path: str | Path) -> list[dict[str, Any]]:
    candidate_path = Path(path)
    with candidate_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        raise ValueError("Candidate file must contain a JSON array")
    return payload


def load_strategies(path: str | Path) -> list[Strategy]:
    return [parse_strategy(item) for item in load_candidate_dicts(path)]


def parse_strategy(item: dict[str, Any]) -> Strategy:
    side = item["side"]
    if side not in {"long", "short"}:
        raise ValueError(f"Unsupported side: {side}")

    entry = _parse_rule_block(item["entry"])
    exit_block = _parse_rule_block(item["exit"])
    risk = RiskConfig(**item["risk"])
    position = PositionConfig(**item["position"])
    if not (0.0 < position.size_pct <= 1.0):
        raise ValueError(f"position.size_pct must be within (0, 1], got {position.size_pct}")

    return Strategy(
        name=item["name"],
        description=item["description"],
        market=item["market"],
        timeframe=item["timeframe"],
        side=side,
        entry=entry,
        exit=exit_block,
        risk=risk,
        position=position,
        tags=item.get("tags", []),
    )


def _parse_rule_block(raw_block: dict[str, Any]) -> RuleBlock:
    all_conditions = [_parse_condition(item) for item in raw_block.get("all", [])]
    any_conditions = [_parse_condition(item) for item in raw_block.get("any", [])]
    return RuleBlock(all=all_conditions, any=any_conditions)


def _parse_condition(item: dict[str, Any]) -> Condition:
    op = item["op"]
    if op not in SUPPORTED_OPS:
        raise ValueError(f"Unsupported operator: {op}")
    return Condition(lhs=item["lhs"], op=op, rhs=item["rhs"])


def evaluate_rule_block(block: RuleBlock, row: dict[str, float | None]) -> bool:
    if block.all and not all(_evaluate_condition(condition, row) for condition in block.all):
        return False
    if block.any:
        return any(_evaluate_condition(condition, row) for condition in block.any)
    return True


def _evaluate_condition(condition: Condition, row: dict[str, float | None]) -> bool:
    lhs = row.get(condition.lhs)
    rhs = row.get(condition.rhs) if isinstance(condition.rhs, str) else condition.rhs
    if lhs is None or rhs is None:
        return False

    if condition.op == "gt":
        return lhs > rhs
    if condition.op == "gte":
        return lhs >= rhs
    if condition.op == "lt":
        return lhs < rhs
    if condition.op == "lte":
        return lhs <= rhs
    if condition.op == "eq":
        return lhs == rhs
    raise ValueError(f"Unsupported operator: {condition.op}")

