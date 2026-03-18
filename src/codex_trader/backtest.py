from __future__ import annotations

import math
from dataclasses import asdict

from .features import collect_feature_names, compute_feature_rows
from .strategy import evaluate_rule_block, load_candidate_dicts, load_strategies
from .types import BacktestResult, Bar, Strategy, Trade


def backtest_candidates(
    bars: list[Bar],
    candidate_path: str,
    *,
    trade_start: str | None = None,
    trade_end: str | None = None,
) -> list[BacktestResult]:
    candidate_dicts = load_candidate_dicts(candidate_path)
    feature_rows = compute_feature_rows(bars, collect_feature_names(candidate_dicts))
    strategies = load_strategies(candidate_path)
    return [
        run_backtest(
            strategy,
            bars,
            feature_rows,
            trade_start=trade_start,
            trade_end=trade_end,
        )
        for strategy in strategies
    ]


def run_backtest(
    strategy: Strategy,
    bars: list[Bar],
    feature_rows: list[dict[str, float | None]],
    initial_equity: float = 10_000.0,
    trade_start: str | None = None,
    trade_end: str | None = None,
) -> BacktestResult:
    fee_rate = strategy.risk.fee_bps / 10_000.0
    slippage_rate = strategy.risk.slippage_bps / 10_000.0

    cash = initial_equity
    units = 0.0
    entry_price = 0.0
    entry_timestamp = ""
    entry_index = -1
    entry_equity = initial_equity
    bars_held = 0
    trades: list[Trade] = []
    equity_curve: list[dict[str, float | str]] = []

    for index, bar in enumerate(bars):
        current_equity = cash + (units * bar.close)
        decision_row = feature_rows[index - 1] if index > 0 else None
        started_with_position = not math.isclose(units, 0.0)
        before_trade_window = trade_start is not None and bar.timestamp < trade_start
        after_trade_window = trade_end is not None and bar.timestamp > trade_end

        if started_with_position:
            if after_trade_window:
                cash, trade = _close_position(
                    strategy=strategy,
                    cash=cash,
                    units=units,
                    raw_exit_price=bar.open,
                    fee_rate=fee_rate,
                    slippage_rate=slippage_rate,
                    exit_timestamp=bar.timestamp,
                    entry_timestamp=entry_timestamp,
                    entry_price=entry_price,
                    entry_equity=entry_equity,
                    exit_reason="range_end",
                    bars_held=index - entry_index,
                )
                trades.append(trade)
                units = 0.0
                entry_price = 0.0
                entry_timestamp = ""
                entry_index = -1
                entry_equity = cash
            else:
                reason, raw_exit = _gap_or_signal_exit(
                    strategy=strategy,
                    bar=bar,
                    decision_row=decision_row,
                    entry_price=entry_price,
                    bars_held=index - entry_index,
                )
                if reason is not None:
                    cash, trade = _close_position(
                        strategy=strategy,
                        cash=cash,
                        units=units,
                        raw_exit_price=raw_exit,
                        fee_rate=fee_rate,
                        slippage_rate=slippage_rate,
                        exit_timestamp=bar.timestamp,
                        entry_timestamp=entry_timestamp,
                        entry_price=entry_price,
                        entry_equity=entry_equity,
                        exit_reason=reason,
                        bars_held=index - entry_index,
                    )
                    trades.append(trade)
                    units = 0.0
                    entry_price = 0.0
                    entry_timestamp = ""
                    entry_index = -1
                    entry_equity = cash
                else:
                    intrabar_reason, intrabar_exit = _intrabar_exit(strategy, bar, entry_price)
                    if intrabar_reason is not None:
                        cash, trade = _close_position(
                            strategy=strategy,
                            cash=cash,
                            units=units,
                            raw_exit_price=intrabar_exit,
                            fee_rate=fee_rate,
                            slippage_rate=slippage_rate,
                            exit_timestamp=bar.timestamp,
                            entry_timestamp=entry_timestamp,
                            entry_price=entry_price,
                            entry_equity=entry_equity,
                            exit_reason=intrabar_reason,
                            bars_held=index - entry_index + 1,
                        )
                        trades.append(trade)
                        units = 0.0
                        entry_price = 0.0
                        entry_timestamp = ""
                        entry_index = -1
                        entry_equity = cash

        if (
            math.isclose(units, 0.0)
            and (not started_with_position)
            and decision_row is not None
            and not before_trade_window
            and not after_trade_window
        ):
            if evaluate_rule_block(strategy.entry, decision_row):
                units, cash, entry_price = _open_position(
                    strategy=strategy,
                    equity=cash,
                    cash=cash,
                    raw_open_price=bar.open,
                    fee_rate=fee_rate,
                    slippage_rate=slippage_rate,
                )
                entry_timestamp = bar.timestamp
                entry_index = index
                entry_equity = cash + (units * bar.open)
                intrabar_reason, intrabar_exit = _intrabar_exit(strategy, bar, entry_price)
                if intrabar_reason is not None:
                    cash, trade = _close_position(
                        strategy=strategy,
                        cash=cash,
                        units=units,
                        raw_exit_price=intrabar_exit,
                        fee_rate=fee_rate,
                        slippage_rate=slippage_rate,
                        exit_timestamp=bar.timestamp,
                        entry_timestamp=entry_timestamp,
                        entry_price=entry_price,
                        entry_equity=entry_equity,
                        exit_reason=intrabar_reason,
                        bars_held=1,
                    )
                    trades.append(trade)
                    units = 0.0
                    entry_price = 0.0
                    entry_timestamp = ""
                    entry_index = -1
                    entry_equity = cash

        mark_price = bar.close
        equity_curve.append(
            {
                "timestamp": bar.timestamp,
                "equity": round(cash + (units * mark_price), 6),
            }
        )

    if not math.isclose(units, 0.0):
        last_bar = bars[-1]
        cash, trade = _close_position(
            strategy=strategy,
            cash=cash,
            units=units,
            raw_exit_price=last_bar.close,
            fee_rate=fee_rate,
            slippage_rate=slippage_rate,
            exit_timestamp=last_bar.timestamp,
            entry_timestamp=entry_timestamp,
            entry_price=entry_price,
            entry_equity=entry_equity,
            exit_reason="final_bar",
            bars_held=len(bars) - entry_index,
        )
        trades.append(trade)
        equity_curve[-1]["equity"] = round(cash, 6)

    summary = _build_summary(initial_equity, equity_curve, trades)
    return BacktestResult(
        strategy=asdict(strategy),
        summary=summary,
        trades=[trade.to_dict() for trade in trades],
        equity_curve=equity_curve,
    )


def _open_position(
    strategy: Strategy,
    equity: float,
    cash: float,
    raw_open_price: float,
    fee_rate: float,
    slippage_rate: float,
) -> tuple[float, float, float]:
    side = 1.0 if strategy.side == "long" else -1.0
    execution_price = _apply_slippage(raw_open_price, side=side, is_entry=True, slippage_rate=slippage_rate)
    notional = equity * strategy.position.size_pct
    units = side * (notional / execution_price)
    fee = notional * fee_rate
    if strategy.side == "long":
        cash -= notional + fee
    else:
        cash += notional - fee
    return units, cash, execution_price


def _close_position(
    strategy: Strategy,
    cash: float,
    units: float,
    raw_exit_price: float,
    fee_rate: float,
    slippage_rate: float,
    exit_timestamp: str,
    entry_timestamp: str,
    entry_price: float,
    entry_equity: float,
    exit_reason: str,
    bars_held: int,
) -> tuple[float, Trade]:
    side = 1.0 if strategy.side == "long" else -1.0
    execution_price = _apply_slippage(raw_exit_price, side=side, is_entry=False, slippage_rate=slippage_rate)
    notional = abs(units) * execution_price
    fee = notional * fee_rate
    cash += (units * execution_price) - fee
    final_equity = cash
    gross_pnl = (execution_price - entry_price) * units
    net_pnl = final_equity - entry_equity
    trade = Trade(
        strategy_name=strategy.name,
        side=strategy.side,
        entry_timestamp=entry_timestamp,
        exit_timestamp=exit_timestamp,
        entry_price=round(entry_price, 6),
        exit_price=round(execution_price, 6),
        units=round(units, 10),
        gross_pnl=round(gross_pnl, 6),
        net_pnl=round(net_pnl, 6),
        return_pct=round((net_pnl / entry_equity) * 100.0, 6) if entry_equity else 0.0,
        exit_reason=exit_reason,
        bars_held=bars_held,
    )
    return cash, trade


def _gap_or_signal_exit(
    strategy: Strategy,
    bar: Bar,
    decision_row: dict[str, float | None] | None,
    entry_price: float,
    bars_held: int,
) -> tuple[str | None, float | None]:
    stop_price, take_price = _risk_prices(strategy.side, entry_price, strategy.risk.stop_loss_pct, strategy.risk.take_profit_pct)
    if strategy.side == "long":
        if bar.open <= stop_price:
            return "gap_stop_loss", bar.open
        if bar.open >= take_price:
            return "gap_take_profit", bar.open
    else:
        if bar.open >= stop_price:
            return "gap_stop_loss", bar.open
        if bar.open <= take_price:
            return "gap_take_profit", bar.open

    if bars_held >= strategy.risk.max_holding_bars:
        return "max_holding", bar.open

    if decision_row is not None and evaluate_rule_block(strategy.exit, decision_row):
        return "signal_exit", bar.open

    return None, None


def _intrabar_exit(strategy: Strategy, bar: Bar, entry_price: float) -> tuple[str | None, float | None]:
    stop_price, take_price = _risk_prices(strategy.side, entry_price, strategy.risk.stop_loss_pct, strategy.risk.take_profit_pct)
    if strategy.side == "long":
        hit_stop = bar.low <= stop_price
        hit_take = bar.high >= take_price
    else:
        hit_stop = bar.high >= stop_price
        hit_take = bar.low <= take_price

    if hit_stop and hit_take:
        return "stop_loss_ambiguous_bar", stop_price
    if hit_stop:
        return "stop_loss", stop_price
    if hit_take:
        return "take_profit", take_price
    return None, None


def _risk_prices(side: str, entry_price: float, stop_loss_pct: float, take_profit_pct: float) -> tuple[float, float]:
    if side == "long":
        return entry_price * (1.0 - stop_loss_pct), entry_price * (1.0 + take_profit_pct)
    return entry_price * (1.0 + stop_loss_pct), entry_price * (1.0 - take_profit_pct)


def _apply_slippage(raw_price: float, side: float, is_entry: bool, slippage_rate: float) -> float:
    if is_entry:
        return raw_price * (1.0 + (slippage_rate * side))
    return raw_price * (1.0 - (slippage_rate * side))


def _build_summary(
    initial_equity: float,
    equity_curve: list[dict[str, float | str]],
    trades: list[Trade],
) -> dict[str, float | int]:
    equities = [point["equity"] for point in equity_curve]
    final_equity = equities[-1] if equities else initial_equity
    returns = []
    for idx in range(1, len(equities)):
        previous = equities[idx - 1]
        current = equities[idx]
        if previous:
            returns.append((current / previous) - 1.0)

    win_count = sum(1 for trade in trades if trade.net_pnl > 0)
    loss_count = sum(1 for trade in trades if trade.net_pnl < 0)
    max_drawdown_pct = _max_drawdown_pct(equities)
    avg_trade_return = sum(trade.return_pct for trade in trades) / len(trades) if trades else 0.0
    sharpe_like = _sharpe_like(returns)
    profit_factor = _profit_factor(trades)
    return {
        "initial_equity": round(initial_equity, 6),
        "final_equity": round(final_equity, 6),
        "net_return_pct": round(((final_equity / initial_equity) - 1.0) * 100.0, 6),
        "max_drawdown_pct": round(max_drawdown_pct, 6),
        "trade_count": len(trades),
        "win_rate_pct": round((win_count / len(trades)) * 100.0, 6) if trades else 0.0,
        "avg_trade_return_pct": round(avg_trade_return, 6),
        "profit_factor": round(profit_factor, 6),
        "sharpe_like": round(sharpe_like, 6),
        "wins": win_count,
        "losses": loss_count,
    }


def _max_drawdown_pct(equities: list[float]) -> float:
    if not equities:
        return 0.0
    peak = equities[0]
    max_drawdown = 0.0
    for value in equities:
        peak = max(peak, value)
        if peak:
            drawdown = ((peak - value) / peak) * 100.0
            max_drawdown = max(max_drawdown, drawdown)
    return max_drawdown


def _sharpe_like(returns: list[float]) -> float:
    if len(returns) < 2:
        return 0.0
    mean = sum(returns) / len(returns)
    variance = sum((value - mean) ** 2 for value in returns) / (len(returns) - 1)
    stddev = math.sqrt(variance)
    if math.isclose(stddev, 0.0):
        return 0.0
    return (mean / stddev) * math.sqrt(len(returns))


def _profit_factor(trades: list[Trade]) -> float:
    gross_profit = sum(trade.net_pnl for trade in trades if trade.net_pnl > 0)
    gross_loss = abs(sum(trade.net_pnl for trade in trades if trade.net_pnl < 0))
    if math.isclose(gross_loss, 0.0):
        return gross_profit if gross_profit > 0 else 0.0
    return gross_profit / gross_loss
