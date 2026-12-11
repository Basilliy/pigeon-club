"""Exact handling of the metres text (the JSON number token as it came in the event)."""

import re
from decimal import MAX_EMAX, Decimal, localcontext
from fractions import Fraction

# JSON number grammar; groups: sign, integer part, fraction digits, exponent.
_NUMBER = re.compile(r"(-?)(0|[1-9][0-9]*)(?:\.([0-9]+))?(?:[eE]([+-]?[0-9]+))?")
MAX_METERS_TOKEN = 100  # R-8: a longer text is not a distance (Fraction() of it is quadratic)
_MAX_EXPONENT_DIGITS = 30  # a longer exponent is far outside 10^-30 <= metres < 10^30


def meters_value(token: str) -> Fraction | None:
    """Exact value of the metres, or None if the distance cannot be used (R-8, A-19).

    None for zero, a negative number and a number outside 10^-30 <= metres < 10^30. The order of
    the number is found from the text, so a huge exponent or digit string is never expanded.
    """
    if len(token) > MAX_METERS_TOKEN:  # first: the text is not even looked at (R-8)
        return None
    match = _NUMBER.fullmatch(token)
    if match is None:
        return None
    sign, whole, fraction, exponent_text = match.groups()
    digits = whole + (fraction or "")
    significant = digits.lstrip("0")
    if sign or not significant:
        return None
    exponent_digits = (exponent_text or "0").lstrip("+-").lstrip("0")
    if len(exponent_digits) > _MAX_EXPONENT_DIGITS:
        return None
    exponent = int(exponent_digits or "0") * (-1 if (exponent_text or "").startswith("-") else 1)
    # power of ten of the first significant digit
    order = len(whole) - (len(digits) - len(significant)) - 1 + exponent
    if not -30 <= order <= 29:
        return None
    return Fraction(Decimal(token))  # Decimal(str) is exact; Fraction(str) fails past 4300 digits


class NumberToken(str):
    """The exact text of a JSON number as it came in the body: `1e5` stays `1e5`."""

    __slots__ = ()


_INTEGER = re.compile(r"-?(0|[1-9][0-9]*)")


def integer_text(token: str) -> str | None:
    """Decimal text of an identifier written as a JSON number, or None (R-5).

    Only a number without a fractional part and an exponent is an integer here: `7.0` and `7e0`
    are None, because it is unknown which string the sender meant. `-0` is the integer 0.
    """
    if _INTEGER.fullmatch(token) is None:
        return None
    return "0" if token == "-0" else str(token)  # str(): a plain str, not a NumberToken


def token_to_int(token: str, lo: int, hi: int) -> int | None:
    """Value of a JSON number as an integer in lo..hi, or None (R-6).

    `1.0` is 1 and `1e3` is 1000; `1.5`, a number outside lo..hi and a malformed token are None.
    The order of the number is checked before `int()`, so `1e999999999` or a 6000-digit number
    never gets expanded.
    """
    match = _NUMBER.fullmatch(token)
    if match is None:
        return None
    sign, whole, fraction, exponent_text = match.groups()
    digits = (whole + (fraction or "")).lstrip("0")
    exponent_digits = (exponent_text or "0").lstrip("+-").lstrip("0")
    if not digits:
        return 0 if lo <= 0 <= hi else None
    if len(exponent_digits) > _MAX_EXPONENT_DIGITS:
        return None  # a non-zero number with such an exponent is fractional or far out of range
    exponent = int(exponent_digits or "0") * (-1 if (exponent_text or "").startswith("-") else 1)
    scale = exponent - len(fraction or "")  # value = digits * 10^scale
    stripped = digits.rstrip("0")
    scale += len(digits) - len(stripped)
    if scale < 0:
        return None  # the fractional part is not zero
    if len(stripped) + scale > max(len(str(abs(lo))), len(str(abs(hi)))):
        return None
    value = int(stripped) * 10**scale * (-1 if sign else 1)
    return value if lo <= value <= hi else None


def number_key(token: str) -> tuple[int, str, str]:
    """What makes two JSON numbers equal by value (R-11): sign, significant digits, order.

    `1e5`, `100000` and `100000.0` have one key; `100000.1234567` and `100000.123457` do not.
    The order is a decimal text and is computed with Decimal, so an exponent of any length
    works: `int()` would fail on one with more than 4300 digits.
    """
    match = _NUMBER.fullmatch(token)
    if match is None:
        raise ValueError(f"not a JSON number: {token[:40]!r}")  # tokens come from `normalize`
    sign, whole, fraction, exponent_text = match.groups()
    digits = whole + (fraction or "")
    significant = digits.lstrip("0")
    if not significant:
        return (0, "", "0")  # zero, of any sign and any spelling
    leading_zeros = len(digits) - len(significant)
    with localcontext() as context:
        context.prec = len(exponent_text or "") + len(str(len(digits))) + 5  # the sum stays exact
        context.Emax = MAX_EMAX
        order = Decimal(exponent_text or "0") + (len(whole) - leading_zeros - 1)
    return (-1 if sign else 1, significant.rstrip("0"), format(order, "f"))
