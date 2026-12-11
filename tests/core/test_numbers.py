"""meters_value (plan R-8): exact value or None outside 10^-30 <= meters < 10^30."""

import time
from fractions import Fraction

import pytest

from pigeon.core.numbers import (
    MAX_METERS_TOKEN,
    integer_text,
    meters_value,
    number_key,
    token_to_int,
)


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
    # V4-1: a token longer than 100 characters is not a distance, whatever its digits
    assert meters_value("1." + "0" * 100_000 + "1") is None
    assert meters_value("9" * 5000) is None  # 5000 digits: beyond 10^30, above the int->str limit


@pytest.mark.timeout(5)
def test_t4_22_a_million_digits_is_no_value_at_once() -> None:
    start = time.perf_counter()
    assert meters_value("1." + "7" * 1_000_000) is None
    assert time.perf_counter() - start < 1


def test_t4_22_the_length_limit_is_100_characters() -> None:
    at_limit = "1." + "7" * 98  # 100 characters
    assert len(at_limit) == MAX_METERS_TOKEN == 100
    assert meters_value(at_limit) == Fraction(int("1" + "7" * 98), 10**98)
    assert meters_value(at_limit + "7") is None  # 101 characters


@pytest.mark.timeout(5)
@pytest.mark.parametrize(
    ("token", "value"),
    [
        ("0", 0),
        ("-0", 0),
        ("0e999999999", 0),
        ("1", 1),
        ("1.0", 1),
        ("1e3", 1000),
        ("12e-1", None),
        ("120e-1", 12),
        ("1.50e1", 15),
        ("1.5", None),
        ("9007199254740993", 9007199254740993),
        ("9223372036854775807", 2**63 - 1),
        ("9223372036854775808", None),
        ("-9223372036854775808", -(2**63)),
        ("-9223372036854775809", None),
        ("922337203685477580.7e1", 2**63 - 1),
        ("1e999999999", None),
        ("1e-999999999", None),
        ("1e9999999999999999999", None),
        ("1" + "0" * 6000, None),
        ("not a number", None),
    ],
)
def test_token_to_int_r6(token: str, value: int | None) -> None:
    assert token_to_int(token, -(2**63), 2**63 - 1) == value


@pytest.mark.parametrize(
    ("token", "text"),
    [("7", "7"), ("-3", "-3"), ("0", "0"), ("-0", "0"), ("7.0", None), ("7e0", None), ("07", None)],
)
def test_integer_text_r5(token: str, text: str | None) -> None:
    assert integer_text(token) == text


@pytest.mark.timeout(5)
@pytest.mark.parametrize(
    "group",
    [
        ["100000", "100000.0", "1e5", "1E+5", "1.0e5", "0.1e6", "10e4", "1000e2", "100000.000"],
        ["0", "0.0", "-0", "-0.0", "0e5", "0e-999999999", "0.000"],
        ["1e400", "10e399", "1.0e+400", "0.1e401"],
        ["1e999999999", "10e999999998", "0.1e1000000000"],
        ["1e" + "9" * 6000, "10e" + "9" * 5999 + "8"],
        ["0.1234567890123456789012345678901234567890",
         "1234567890123456789012345678901234567890e-40"],
        ["-5", "-5.0", "-50e-1"],
    ],
)  # fmt: skip
def test_number_key_equal_by_value(group: list[str]) -> None:
    assert len({number_key(t) for t in group}) == 1


@pytest.mark.timeout(5)
@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("100000.1234567", "100000.123457"),
        ("1e5", "1e6"),
        ("5", "-5"),
        ("0", "1e-999999999"),
        ("1e999999999", "1e999999998"),
        ("1e" + "9" * 6000, "1e" + "9" * 5999 + "8"),
        ("1.5", "15"),
        ("0.001", "0.01"),
    ],
)
def test_number_key_different_values(a: str, b: str) -> None:
    assert number_key(a) != number_key(b)
