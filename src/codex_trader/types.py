from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class Bar:
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(slots=True)
class Condition:
    lhs: str
    op: str
    rhs: float | str


@dataclass(slots=True)
class RuleBlock:
    all: list[Condition] = field(default_factory=list)
    any: list[Condition] = field(default_factory=list)


@dataclass(slots=True)
class RiskConfig:
    stop_loss_pct: float
    take_profit_pct: float
    max_holding_bars: int
    fee_bps: float
    slippage_bps: float


@dataclass(slots=True)
class PositionConfig:
    size_pct: float


@dataclass(slots=True)
class Strategy:
    name: str
    description: str
    market: str
    timeframe: str
    side: str
    entry: RuleBlock
    exit: RuleBlock
    risk: RiskConfig
    position: PositionConfig
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Trade:
    strategy_name: str
    side: str
    entry_timestamp: str
    exit_timestamp: str
    entry_price: float
    exit_price: float
    units: float
    gross_pnl: float
    net_pnl: float
    return_pct: float
    exit_reason: str
    bars_held: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class BacktestResult:
    strategy: dict[str, Any]
    summary: dict[str, Any]
    trades: list[dict[str, Any]]
    equity_curve: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
