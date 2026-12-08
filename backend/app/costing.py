"""Deterministic unit costing. Integer minor units in and out; Decimal in between."""

from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.money import from_minor_units, to_minor_units

Money = Field(ge=0, le=Decimal("1000000000"), decimal_places=2)


class CostLine(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    quantity: Decimal = Field(gt=0, le=10000, decimal_places=3)
    unit_cost: Decimal = Money


class CostSheetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    currency: str = Field(pattern="^(INR|USD|EUR|GBP)$")
    lines: list[CostLine] = Field(min_length=1, max_length=50)
    wastage_percent: Decimal = Field(ge=0, le=100, decimal_places=2)
    order_quantity: int = Field(gt=0, le=1_000_000)
    one_time_costs: Decimal = Money  # sampling, patterns, photography
    selling_price: Decimal = Money


def _round(value: Decimal) -> int:
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def calculate(sheet: CostSheetIn) -> dict:
    materials = sum(_round(line.quantity * to_minor_units(line.unit_cost)) for line in sheet.lines)
    unit = materials + _round(materials * sheet.wastage_percent / 100)
    price = to_minor_units(sheet.selling_price)
    one_time = to_minor_units(sheet.one_time_costs)
    margin = price - unit
    total = unit * sheet.order_quantity + one_time
    percent = (Decimal(margin * 100) / price).quantize(Decimal("0.1"), ROUND_HALF_UP) if price else None
    break_even = (
        int((Decimal(one_time) / margin).to_integral_value(ROUND_CEILING)) if margin > 0 else None
    )
    return {
        "unit_cost": str(from_minor_units(unit)),
        "unit_margin": str(from_minor_units(margin)),
        "margin_percent": None if percent is None else str(percent),
        "total_run_cost": str(from_minor_units(total)),
        "break_even_units": break_even,
    }
