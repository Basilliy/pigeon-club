"""Exact handling of the metres text (the JSON number token as it came in the event)."""

import re
from decimal import Decimal
from fractions import Fraction

# JSON number grammar; groups: sign, integer part, fraction digits, exponent.
_NUMBER = re.compile(r"(-?)(0|[1-9][0-9]*)(?:\.([0-9]+))?(?:[eE]([+-]?[0-9]+))?")
_MAX_EXPONENT_DIGITS = 30  # a longer exponent is far outside 10^-30 <= metres < 10^30


def meters_value(token: str) -> Fraction | None:
    """Exact value of the metres, or None if the distance cannot be used (R-8, A-19).

    None for zero, a negative number and a number outside 10^-30 <= metres < 10^30. The order of
    the number is found from the text, so a huge exponent or digit string is never expanded.
    """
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
