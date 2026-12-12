"""Cost engine for Indian market trading costs."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import TYPE_CHECKING
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.config import SystemConfig, ConfigScope
from app.models.trading import OrderSide, TradeStatus

if TYPE_CHECKING:
    from app.models.trading import Order, Trade


@dataclass
class CostBreakdown:
    """Detailed cost breakdown for a trade."""
    commission: Decimal
    stt: Decimal
    exchange_charges: Decimal
    sebi_fees: Decimal
    stamp_duty: Decimal
    gst: Decimal
    dp_charges: Decimal
    total_cost: Decimal
    gross_value: Decimal
    net_value: Decimal


class CostEngine:
    """Calculate trading costs for Indian markets (NSE/BSE)."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self._cache: dict[str, Decimal] = {}

    async def _get_config(self, key: str, default: float) -> Decimal:
        """Get configuration value from database or cache."""
        if key in self._cache:
            return self._cache[key]

        from sqlalchemy import select
        result = await self.session.execute(
            select(SystemConfig).where(
                SystemConfig.config_key == key,
                SystemConfig.scope == ConfigScope.GLOBAL
            )
        )
        config = result.scalar_one_or_none()

        value = Decimal(str(config.value)) if config else Decimal(str(default))
        self._cache[key] = value
        return value

    def _round(self, value: Decimal) -> Decimal:
        """Round to 2 decimal places (paise)."""
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    async def calculate_order_costs(
        self,
        side: OrderSide,
        quantity: int,
        price: Decimal,
        is_intraday: bool = False,
        is_delivery: bool = True,
    ) -> CostBreakdown:
        """Calculate estimated costs for an order."""
        gross_value = Decimal(str(quantity)) * price

        # Brokerage
        brokerage_rate = await self._get_config("brokerage_rate", settings.brokerage_rate)
        brokerage_min = await self._get_config("brokerage_min", settings.brokerage_min)
        commission = max(gross_value * brokerage_rate, Decimal(str(brokerage_min)))

        # STT (Securities Transaction Tax)
        if side == OrderSide.BUY:
            if is_delivery:
                stt_rate = await self._get_config("stt_delivery_rate", settings.stt_delivery_rate)
                stt = gross_value * stt_rate
            else:
                stt = Decimal("0")  # No STT on buy side for intraday
        else:  # SELL
            if is_intraday:
                stt_rate = await self._get_config("stt_intraday_rate", settings.stt_intraday_rate)
                stt = gross_value * stt_rate
            else:
                stt_rate = await self._get_config("stt_delivery_rate", settings.stt_delivery_rate)
                stt = gross_value * stt_rate

        # Exchange Charges
        exchange_charge_rate = await self._get_config("exchange_charge_rate", settings.exchange_charge_rate)
        exchange_charges = gross_value * exchange_charge_rate

        # SEBI Fees
        sebi_fee_rate = await self._get_config("sebi_fee_rate", settings.sebi_fee_rate)
        sebi_fees = gross_value * sebi_fee_rate

        # Stamp Duty (only on buy side)
        if side == OrderSide.BUY:
            stamp_duty_rate = await self._get_config("stamp_duty_buy_rate", settings.stamp_duty_buy_rate)
            stamp_duty = gross_value * stamp_duty_rate
        else:
            stamp_duty = Decimal("0")

        # GST (on brokerage + exchange charges + sebi fees)
        gst_rate = await self._get_config("gst_rate", settings.gst_rate)
        taxable_amount = commission + exchange_charges + sebi_fees
        gst = taxable_amount * gst_rate

        # DP Charges (only on sell side for delivery)
        if side == OrderSide.SELL and not is_intraday:
            dp_charges = await self._get_config("dp_charges_sell", settings.dp_charges_sell)
            dp_charges = Decimal(str(dp_charges))
        else:
            dp_charges = Decimal("0")

        total_cost = commission + stt + exchange_charges + sebi_fees + stamp_duty + gst + dp_charges
        net_value = gross_value - total_cost if side == OrderSide.SELL else gross_value + total_cost

        return CostBreakdown(
            commission=self._round(commission),
            stt=self._round(stt),
            exchange_charges=self._round(exchange_charges),
            sebi_fees=self._round(sebi_fees),
            stamp_duty=self._round(stamp_duty),
            gst=self._round(gst),
            dp_charges=self._round(dp_charges),
            total_cost=self._round(total_cost),
            gross_value=self._round(gross_value),
            net_value=self._round(net_value),
        )

    async def calculate_trade_costs(
        self,
        trade_id: int,
    ) -> CostBreakdown:
        """Calculate actual costs for an executed trade."""
        from sqlalchemy import select
        from app.models.trading import Trade

        result = await self.session.execute(
            select(Trade).where(Trade.id == trade_id)
        )
        trade = result.scalar_one_or_none()

        if not trade:
            raise ValueError(f"Trade {trade_id} not found")

        return await self.calculate_order_costs(
            side=trade.side,
            quantity=trade.quantity,
            price=Decimal(str(trade.price)),
            is_intraday=trade.is_intraday,
            is_delivery=not trade.is_intraday,
        )

    def clear_cache(self) -> None:
        """Clear configuration cache."""
        self._cache.clear()

    async def estimate_slippage(
        self,
        symbol: str,
        side: OrderSide,
        quantity: int,
        market_data: dict,
    ) -> Decimal:
        """Estimate slippage based on market conditions."""
        # Simple slippage model based on spread and volume
        bid = Decimal(str(market_data.get("bid_price", 0)))
        ask = Decimal(str(market_data.get("ask_price", 0)))
        volume = market_data.get("volume", 0)
        avg_volume = market_data.get("avg_volume", volume)

        if bid == 0 or ask == 0:
            return Decimal("0")

        spread = ask - bid
        mid_price = (bid + ask) / 2
        spread_pct = spread / mid_price if mid_price > 0 else Decimal("0")

        # Volume impact
        volume_ratio = Decimal(str(quantity)) / Decimal(str(max(avg_volume, 1)))
        volume_impact = min(volume_ratio * Decimal("0.001"), Decimal("0.01"))  # Max 1%

        # Base slippage = half spread + volume impact
        slippage_pct = (spread_pct / 2) + volume_impact

        # Apply direction
        if side == OrderSide.BUY:
            slippage = mid_price * slippage_pct
        else:
            slippage = mid_price * slippage_pct

        return self._round(slippage)


# Standalone functions for quick calculations without DB
def calculate_brokerage(gross_value: float, rate: float = 0.0003, min_brokerage: float = 20.0) -> float:
    """Calculate brokerage."""
    return max(gross_value * rate, min_brokerage)


def calculate_stt(gross_value: float, side: str, is_intraday: bool = False, is_delivery: bool = True) -> float:
    """Calculate STT."""
    if side.upper() == "BUY":
        if is_delivery:
            return gross_value * 0.001
        return 0.0
    else:  # SELL
        if is_intraday:
            return gross_value * 0.00025
        return gross_value * 0.001


def calculate_exchange_charges(gross_value: float, rate: float = 0.0000345) -> float:
    """Calculate exchange transaction charges."""
    return gross_value * rate


def calculate_sebi_fees(gross_value: float, rate: float = 0.000001) -> float:
    """Calculate SEBI turnover fees."""
    return gross_value * rate


def calculate_stamp_duty(gross_value: float, side: str, rate: float = 0.00015) -> float:
    """Calculate stamp duty (buy side only)."""
    if side.upper() == "BUY":
        return gross_value * rate
    return 0.0


def calculate_gst(taxable_amount: float, rate: float = 0.18) -> float:
    """Calculate GST."""
    return taxable_amount * rate


def calculate_dp_charges(side: str, is_intraday: bool = False, charge: float = 13.5) -> float:
    """Calculate DP charges (sell delivery only)."""
    if side.upper() == "SELL" and not is_intraday:
        return charge
    return 0.0


def calculate_total_costs(
    gross_value: float,
    side: str,
    is_intraday: bool = False,
    is_delivery: bool = True,
    brokerage_rate: float = 0.0003,
    brokerage_min: float = 20.0,
    stt_delivery_rate: float = 0.001,
    stt_intraday_rate: float = 0.00025,
    exchange_charge_rate: float = 0.0000345,
    sebi_fee_rate: float = 0.000001,
    stamp_duty_rate: float = 0.00015,
    gst_rate: float = 0.18,
    dp_charge: float = 13.5,
) -> dict:
    """Calculate all costs for a trade."""
    commission = calculate_brokerage(gross_value, brokerage_rate, brokerage_min)
    stt = calculate_stt(gross_value, side, is_intraday, is_delivery)
    exchange_charges = calculate_exchange_charges(gross_value, exchange_charge_rate)
    sebi_fees = calculate_sebi_fees(gross_value, sebi_fee_rate)
    stamp_duty = calculate_stamp_duty(gross_value, side, stamp_duty_rate)

    taxable = commission + exchange_charges + sebi_fees
    gst = calculate_gst(taxable, gst_rate)

    dp_charges = calculate_dp_charges(side, is_intraday, dp_charge)

    total = commission + stt + exchange_charges + sebi_fees + stamp_duty + gst + dp_charges

    return {
        "commission": round(commission, 2),
        "stt": round(stt, 2),
        "exchange_charges": round(exchange_charges, 2),
        "sebi_fees": round(sebi_fees, 2),
        "stamp_duty": round(stamp_duty, 2),
        "gst": round(gst, 2),
        "dp_charges": round(dp_charges, 2),
        "total_cost": round(total, 2),
        "gross_value": round(gross_value, 2),
        "net_value": round(gross_value - total if side.upper() == "SELL" else gross_value + total, 2),
    }