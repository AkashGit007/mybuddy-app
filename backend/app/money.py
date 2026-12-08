"""Money helpers. Amounts are stored as integer minor units (paise, cents, pence).

All four supported currencies (INR, USD, EUR, GBP) use 2 decimal places, so one
factor covers them. Financial arithmetic never uses floats or an LLM.
"""

from decimal import Decimal

MINOR_PER_MAJOR = 100
_TWO_PLACES = Decimal("0.01")


def to_minor_units(amount: Decimal) -> int:
    """Convert a major-unit amount (e.g. Decimal('1500.50')) to integer minor units."""
    if not isinstance(amount, Decimal):
        raise TypeError("amount must be a Decimal, not a float or string")
    if not amount.is_finite():
        raise ValueError("amount must be a finite number")
    scaled = amount * MINOR_PER_MAJOR
    if scaled != scaled.to_integral_value():
        raise ValueError("amount has more than 2 decimal places")
    return int(scaled)


def from_minor_units(minor: int) -> Decimal:
    """Convert integer minor units back to a Decimal with exactly 2 decimal places."""
    if isinstance(minor, bool) or not isinstance(minor, int):
        raise TypeError("minor units must be an integer")
    return (Decimal(minor) / MINOR_PER_MAJOR).quantize(_TWO_PLACES)
