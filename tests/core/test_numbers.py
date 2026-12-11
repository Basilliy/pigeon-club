"""meters_value (plan R-8): exact value or None outside 10^-30 <= meters < 10^30."""

from fractions import Fraction

import pytest

from pigeon.core.numbers import meters_value


@pytest.mark.parametrize(
    ("token", "value"),
    [
        ("100000", Fraction(100000)),
        ("100000.0", Fraction(100000)),
        ("1e5", Fraction(100000)),
        ("1E+5", Fraction(100000)),
        ("1.5e-3", Fraction(3, 2000)),
        ("0.5", Fraction(1, 2)),
        ("100000.4999999", Fraction(1000004999999, 10000000)),
        ("0.000000000000000000000000000001", Fraction(1, 10**30)),
        ("1e0000000000000000000000000000000000000000001", Fraction(10)),  # zeros in the exponent
    ],
)
def test_inside_the_limits(token: str, value: Fraction) -> None:
    assert meters_value(token) == value


@pytest.mark.parametrize(
    "token",
    ["0", "0.0", "0e5", "-0", "-5", "-1e-40", "1e30", "1e400", "1e999999999", "9e-31",
     "0.0000000000000000000000000000009", "1e-99999999999999999999999999999999999"],
)  # fmt: skip
def test_outside_the_limits_or_not_positive(token: str) -> None:
    assert meters_value(token) is None


@pytest.mark.timeout(5)
def test_many_digits_do_not_make_it_slow_or_fail() -> None:
    assert meters_value("1." + "0" * 100_000 + "1") == 1 + Fraction(1, 10**100_001)
    assert meters_value("9" * 5000) is None  # 5000 digits: beyond 10^30, above the int->str limit
