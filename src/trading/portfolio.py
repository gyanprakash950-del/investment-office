"""Portfolio management for paper trading."""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional

from src.models.position import Position, PositionSide, PositionStatus


@dataclass
class TaxLot:
    """Tax lot for cost basis tracking."""
    symbol_id: int
    quantity: Decimal
    purchase_price: Decimal
    purchase_date: date
    remaining_quantity: Decimal
    strategy_id: Optional[int] = None


class Portfolio:
    """Portfolio management with P&L, risk metrics, and tax optimization."""

    def __init__(
        self,
        portfolio_id: int,
        cash: Decimal,
        initial_capital: Decimal,
    ) -> None:
        self.portfolio_id = portfolio_id
        self.cash = cash
        self.initial_capital = initial_capital
        self.positions: Dict[int, Position] = {}  # symbol_id -> Position
        self.tax_lots: List[TaxLot] = []
        self.closed_positions: List[Position] = []
        self._daily_pnl = Decimal("0")
        self._realized_pnl = Decimal("0")

    @property
    def invested_value(self) -> Decimal:
        """Total invested value (market value of positions)."""
        return sum(
            pos.quantity * (pos.current_price or pos.avg_entry_price)
            for pos in self.positions.values()
            if pos.status == PositionStatus.OPEN
        )

    @property
    def total_value(self) -> Decimal:
        """Total portfolio value (cash + invested)."""
        return self.cash + self.invested_value

    @property
    def cash_pct(self) -> Decimal:
        """Cash as percentage of total value."""
        if self.total_value == 0:
            return Decimal("100")
        return (self.cash / self.total_value) * Decimal("100")

    @property
    def unrealized_pnl(self) -> Decimal:
        """Total unrealized P&L."""
        return sum(
            pos.unrealized_pnl for pos in self.positions.values()
            if pos.status == PositionStatus.OPEN
        )

    @property
    def realized_pnl(self) -> Decimal:
        """Total realized P&L."""
        return self._realized_pnl

    @property
    def total_pnl(self) -> Decimal:
        """Total P&L (realized + unrealized)."""
        return self.realized_pnl + self.unrealized_pnl

    @property
    def total_pnl_pct(self) -> Decimal:
        """Total P&L as percentage of initial capital."""
        if self.initial_capital == 0:
            return Decimal("0")
        return (self.total_pnl / self.initial_capital) * Decimal("100")

    def add_position(self, position: Position) -> None:
        """Add a position to the portfolio."""
        self.positions[position.symbol_id] = position

    def remove_position(self, symbol_id: int) -> Optional[Position]:
        """Remove and return a position."""
        return self.positions.pop(symbol_id, None)

    def get_position(self, symbol_id: int) -> Optional[Position]:
        """Get position by symbol ID."""
        return self.positions.get(symbol_id)

    def get_all_positions(self) -> List[Position]:
        """Get all open positions."""
        return [
            pos for pos in self.positions.values()
            if pos.status == PositionStatus.OPEN
        ]

    def get_sector_exposure(self) -> Dict[str, Decimal]:
        """Get sector exposure as percentage of portfolio."""
        exposure = {}
        total = self.total_value

        for pos in self.get_all_positions():
            if pos.symbol and pos.symbol.sector:
                sector = pos.symbol.sector
                value = pos.quantity * (pos.current_price or pos.avg_entry_price)
                exposure[sector] = exposure.get(sector, Decimal("0")) + value

        # Convert to percentages
        if total > 0:
            return {k: (v / total) * Decimal("100") for k, v in exposure.items()}
        return {}

    def get_concentration(self) -> Dict[str, Decimal]:
        """Get position concentration (top positions as % of portfolio)."""
        total = self.total_value
        if total == 0:
            return {}

        concentrations = {}
        for pos in self.get_all_positions():
            symbol = pos.symbol.symbol if pos.symbol else f"id_{pos.symbol_id}"
            value = pos.quantity * (pos.current_price or pos.avg_entry_price)
            concentrations[symbol] = (value / total) * Decimal("100")

        # Sort by concentration descending
        return dict(sorted(concentrations.items(), key=lambda x: x[1], reverse=True))

    def calculate_var(self, confidence: float = 0.95, horizon_days: int = 1) -> Decimal:
        """
        Calculate Value at Risk (simplified parametric VaR).

        Args:
            confidence: Confidence level (0.95 or 0.99)
            horizon_days: Time horizon in days

        Returns:
            VaR estimate
        """
        # Simplified: assume 15% annual volatility
        import math
        annual_vol = Decimal("0.15")
        daily_vol = annual_vol / Decimal(str(252 ** 0.5))
        horizon_vol = daily_vol * Decimal(str(horizon_days ** 0.5))

        # Z-score for confidence level
        z_score = Decimal("1.645") if confidence == 0.95 else Decimal("2.326")

        var = self.total_value * horizon_vol * z_score
        return var

    def calculate_sharpe(self, risk_free_rate: Decimal = Decimal("0.07")) -> Decimal:
        """Calculate Sharpe ratio (annualized)."""
        # Would need historical returns - simplified
        return Decimal("0")

    def calculate_max_drawdown(self, snapshots: List) -> Decimal:
        """Calculate maximum drawdown from snapshots."""
        if not snapshots:
            return Decimal("0")

        peak = snapshots[0].total_value
        max_dd = Decimal("0")

        for snap in snapshots:
            if snap.total_value > peak:
                peak = snap.total_value
            dd = (peak - snap.total_value) / peak if peak > 0 else Decimal("0")
            if dd > max_dd:
                max_dd = dd

        return max_dd

    def rebalance(
        self,
        target_weights: Dict[str, Decimal],
        current_prices: Dict[int, Decimal],
    ) -> List[Dict]:
        """
        Calculate trades needed for rebalancing.

        Args:
            target_weights: Strategy/symbol -> target weight (0-1)
            current_prices: symbol_id -> current price

        Returns:
            List of trade instructions
        """
        trades = []
        total_value = self.total_value

        for symbol_id, target_weight in target_weights.items():
            target_value = total_value * target_weight
            position = self.positions.get(symbol_id)
            current_value = Decimal("0")

            if position:
                price = current_prices.get(symbol_id, position.current_price or position.avg_entry_price)
                current_value = position.quantity * price

            diff = target_value - current_value

            if abs(diff) > total_value * Decimal("0.01"):  # 1% threshold
                price = current_prices.get(symbol_id, position.avg_entry_price if position else Decimal("0"))
                if price > 0:
                    quantity = abs(diff) / price
                    trades.append({
                        "symbol_id": symbol_id,
                        "side": "buy" if diff > 0 else "sell",
                        "quantity": quantity,
                        "target_weight": target_weight,
                        "current_weight": current_value / total_value if total_value > 0 else Decimal("0"),
                    })

        return trades

    def harvest_tax_losses(self, min_loss_pct: Decimal = Decimal("0.10")) -> List[Dict]:
        """
        Identify tax loss harvesting opportunities.

        Args:
            min_loss_pct: Minimum loss percentage to consider

        Returns:
            List of tax loss opportunities
        """
        opportunities = []

        for pos in self.get_all_positions():
            if pos.unrealized_pnl < 0:
                loss_pct = abs(pos.unrealized_pnl) / pos.total_cost if pos.total_cost > 0 else Decimal("0")
                if loss_pct >= min_loss_pct:
                    opportunities.append({
                        "symbol_id": pos.symbol_id,
                        "symbol": pos.symbol.symbol if pos.symbol else str(pos.symbol_id),
                        "quantity": pos.quantity,
                        "loss_amount": pos.unrealized_pnl,
                        "loss_pct": loss_pct,
                        "cost_basis": pos.avg_entry_price,
                        "current_price": pos.current_price,
                        "days_held": (date.today() - pos.opened_at.date()).days if pos.opened_at else 0,
                    })

        return opportunities

    def add_tax_lot(self, tax_lot: TaxLot) -> None:
        """Add a tax lot for cost basis tracking."""
        self.tax_lots.append(tax_lot)

    def get_tax_lots(self, symbol_id: int) -> List[TaxLot]:
        """Get tax lots for a symbol (FIFO order)."""
        return [lot for lot in self.tax_lots if lot.symbol_id == symbol_id and lot.remaining_quantity > 0]

    def consume_tax_lots(self, symbol_id: int, quantity: Decimal) -> List[TaxLot]:
        """Consume tax lots for a sale (FIFO)."""
        lots = self.get_tax_lots(symbol_id)
        consumed = []
        remaining = quantity

        for lot in lots:
            if remaining <= 0:
                break

            take = min(lot.remaining_quantity, remaining)
            lot.remaining_quantity -= take
            consumed.append(TaxLot(
                symbol_id=lot.symbol_id,
                quantity=take,
                purchase_price=lot.purchase_price,
                purchase_date=lot.purchase_date,
                remaining_quantity=Decimal("0"),
                strategy_id=lot.strategy_id,
            ))
            remaining -= take

        return consumed

    def get_performance_summary(self) -> Dict:
        """Get portfolio performance summary."""
        return {
            "portfolio_id": self.portfolio_id,
            "total_value": float(self.total_value),
            "cash": float(self.cash),
            "invested_value": float(self.invested_value),
            "cash_pct": float(self.cash_pct),
            "unrealized_pnl": float(self.unrealized_pnl),
            "realized_pnl": float(self.realized_pnl),
            "total_pnl": float(self.total_pnl),
            "total_pnl_pct": float(self.total_pnl_pct),
            "position_count": len(self.get_all_positions()),
            "sector_exposure": {k: float(v) for k, v in self.get_sector_exposure().items()},
            "concentration": {k: float(v) for k, v in self.get_concentration().items()},
            "var_95": float(self.calculate_var(0.95)),
            "var_99": float(self.calculate_var(0.99)),
        }