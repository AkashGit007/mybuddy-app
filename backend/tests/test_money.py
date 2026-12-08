from decimal import Decimal

import pytest

from app.money import from_minor_units, to_minor_units


@pytest.mark.parametrize(
    ("amount", "minor"),
    [
        ("1500.00", 150000),
        ("1500.5", 150050),
        ("0.01", 1),
        ("1234567.89", 123456789),
        ("999999999999.99", 99999999999999),
    ],
)
def test_to_minor_units(amount, minor):
    assert to_minor_units(Decimal(amount)) == minor


def test_no_float_drift():
    # 0.1 + 0.2 != 0.3 with floats; Decimal keeps it exact.
    total = Decimal("0.10") + Decimal("0.20")
    assert to_minor_units(total) == 30


def test_more_than_two_decimals_rejected():
    with pytest.raises(ValueError):
        to_minor_units(Decimal("10.005"))


@pytest.mark.parametrize("bad", [Decimal("NaN"), Decimal("Infinity")])
def test_non_finite_rejected(bad):
    with pytest.raises(ValueError):
        to_minor_units(bad)


def test_floats_and_strings_rejected():
    with pytest.raises(TypeError):
        to_minor_units(10.5)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        to_minor_units("10.50")  # type: ignore[arg-type]


@pytest.mark.parametrize(("minor", "text"), [(0, "0.00"), (5, "0.05"), (150050, "1500.50")])
def test_from_minor_units(minor, text):
    result = from_minor_units(minor)
    assert isinstance(result, Decimal)
    assert result == Decimal(text)
    assert str(result) == text


def test_from_minor_units_rejects_non_int():
    with pytest.raises(TypeError):
        from_minor_units(1.5)  # type: ignore[arg-type]


@pytest.mark.parametrize("amount", ["0.01", "1.10", "250000.00", "99.99"])
def test_round_trip(amount):
    assert from_minor_units(to_minor_units(Decimal(amount))) == Decimal(amount)
