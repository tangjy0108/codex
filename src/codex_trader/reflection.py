from __future__ import annotations

from collections import Counter
from typing import Any


def build_reflection_markdown(ranked_results: list[dict[str, Any]], top_n: int = 3, bottom_n: int = 3) -> str:
    if not ranked_results:
        return "# Reflection\n\nNo results were available for this round.\n"

    top = ranked_results[:top_n]
    bottom = ranked_results[-bottom_n:] if len(ranked_results) >= bottom_n else ranked_results

    top_tags = Counter(tag for result in top for tag in result["strategy"].get("tags", []))
    bottom_tags = Counter(tag for result in bottom for tag in result["strategy"].get("tags", []))
    exit_reasons = Counter(
        trade["exit_reason"]
        for result in ranked_results
        for trade in result.get("trades", [])
    )

    lines = [
        "# Round Reflection",
        "",
        "## Top strategies",
    ]
    for result in top:
        summary = _summary_for_display(result)
        lines.append(
            (
                f"- `{result['strategy']['name']}` score={result['ranking']['score']:.2f}, "
                f"net_return={summary['net_return_pct']:.2f}%, "
                f"drawdown={summary['max_drawdown_pct']:.2f}%, "
                f"trades={summary['trade_count']}"
            )
        )

    lines.extend(["", "## Weakest strategies"])
    for result in bottom:
        summary = _summary_for_display(result)
        lines.append(
            (
                f"- `{result['strategy']['name']}` score={result['ranking']['score']:.2f}, "
                f"net_return={summary['net_return_pct']:.2f}%, "
                f"drawdown={summary['max_drawdown_pct']:.2f}%, "
                f"trades={summary['trade_count']}"
            )
        )

    lines.extend(["", "## Pattern notes"])
    if top_tags:
        lines.append(f"- Top tags seen most often: {_format_counter(top_tags)}")
    else:
        lines.append("- Top strategies did not include tags; add tags to make family-level learning easier.")
    if bottom_tags:
        lines.append(f"- Weak tags seen most often: {_format_counter(bottom_tags)}")
    if exit_reasons:
        lines.append(f"- Most common exit reasons: {_format_counter(exit_reasons)}")

    lines.extend(
        [
            "",
            "## Next-round guidance",
            "- Mutate the strongest family with only one or two parameter changes at a time.",
            "- Remove conditions that repeatedly appear in low-trade-count losers.",
            "- Keep testing on validation before touching out-of-sample.",
        ]
    )
    return "\n".join(lines) + "\n"


def _format_counter(counter: Counter[str], top_k: int = 3) -> str:
    return ", ".join(f"{name} ({count})" for name, count in counter.most_common(top_k))


def _summary_for_display(result: dict[str, Any]) -> dict[str, Any]:
    if "validation" in result:
        return result["validation"]["summary"]
    return result["summary"]
