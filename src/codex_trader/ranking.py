from __future__ import annotations

from typing import Any


def rank_backtests(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ranked = []
    for result in results:
        summary = result["summary"]
        trade_count = summary["trade_count"]
        score = (
            (summary["net_return_pct"] * 0.45)
            + (summary["sharpe_like"] * 20.0)
            + (summary["profit_factor"] * 8.0)
            - (summary["max_drawdown_pct"] * 0.50)
        )
        if trade_count < 3:
            score -= (3 - trade_count) * 5.0
        ranked.append(
            {
                **result,
                "ranking": {
                    "score": round(score, 6),
                    "score_components": {
                        "net_return_pct": summary["net_return_pct"],
                        "sharpe_like": summary["sharpe_like"],
                        "profit_factor": summary["profit_factor"],
                        "max_drawdown_pct": summary["max_drawdown_pct"],
                        "trade_count": trade_count,
                    },
                },
            }
        )

    ranked.sort(key=lambda item: item["ranking"]["score"], reverse=True)
    for rank, item in enumerate(ranked, start=1):
        item["ranking"]["rank"] = rank
    return ranked


def rank_split_backtests(
    train_results: list[dict[str, Any]],
    validation_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    validation_by_name = {item["strategy"]["name"]: item for item in validation_results}
    ranked: list[dict[str, Any]] = []
    for train_item in train_results:
        name = train_item["strategy"]["name"]
        validation_item = validation_by_name.get(name)
        if validation_item is None:
            continue

        train_summary = train_item["summary"]
        validation_summary = validation_item["summary"]
        overfit_gap = abs(train_summary["net_return_pct"] - validation_summary["net_return_pct"])
        score = (
            (validation_summary["net_return_pct"] * 0.50)
            + (validation_summary["sharpe_like"] * 18.0)
            + (validation_summary["profit_factor"] * 7.0)
            - (validation_summary["max_drawdown_pct"] * 0.55)
            - (overfit_gap * 0.25)
        )
        if validation_summary["trade_count"] < 3:
            score -= (3 - validation_summary["trade_count"]) * 7.0

        ranked.append(
            {
                "strategy": train_item["strategy"],
                "train": train_item,
                "validation": validation_item,
                "ranking": {
                    "score": round(score, 6),
                    "overfit_gap_pct": round(overfit_gap, 6),
                },
            }
        )

    ranked.sort(key=lambda item: item["ranking"]["score"], reverse=True)
    for rank, item in enumerate(ranked, start=1):
        item["ranking"]["rank"] = rank
    return ranked
