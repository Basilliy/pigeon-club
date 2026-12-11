"""Protocol text of the results (R-1 ... R-3): the only place of sorting and rounding."""

import json
import math
from collections.abc import Mapping, Sequence
from fractions import Fraction

from pigeon.core.model import EntryResult, RaceOutcome


class Token(str):
    """Text that `render_json` writes as it is: a JSON number whose spelling must not change."""

    __slots__ = ()


def speed_token(speed: Fraction) -> str:
    """Speed rounded to two digits, half up, in exact arithmetic (A-10): `1250.00`, `1953.13`.

    The text is built from the integer count of hundredths, so no float is involved.
    """
    hundredths = math.floor(speed * 100 + Fraction(1, 2))
    return f"{hundredths // 100}.{hundredths % 100:02d}"


def render_json(value: object) -> str:
    """Compact JSON text; a `Token` is written verbatim instead of as a string."""
    if isinstance(value, Token):
        return str(value)
    if isinstance(value, Mapping):
        return "{" + ",".join(f"{json.dumps(k)}:{render_json(v)}" for k, v in value.items()) + "}"
    if isinstance(value, Sequence) and not isinstance(value, str):
        return "[" + ",".join(render_json(v) for v in value) + "]"
    return json.dumps(value)


def ranked(outcome: RaceOutcome) -> list[tuple[EntryResult, Fraction]]:
    """Finished entries with their exact speed: speed descending, then entry ring ascending (A-11).

    The only place of sorting: the protocol and the details of a race both take the order from here.
    """
    finished = []
    for e in outcome.entries:
        if e.status == "finished":
            if e.speed is None:  # a programming error, not a data error: 500 and a stack trace
                raise ValueError(f"finished entry {e.ring!r} has no speed")
            finished.append((e, e.speed))
    finished.sort(key=lambda item: (-item[1], item[0].ring))
    return finished


def to_protocol(outcome: RaceOutcome) -> str:
    return render_json(
        [
            {"ring": e.ring, "speed_m_per_min": Token(speed_token(speed))}
            for e, speed in ranked(outcome)
        ]
    )
