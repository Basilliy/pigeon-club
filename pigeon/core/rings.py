"""Ring classes (F-13, F-14, F-16, A-7 variant 2): rings linked by replacements are one bird."""

from collections import defaultdict
from collections.abc import Iterable

from pigeon.core.model import RingReplacement


def class_of(replacements: Iterable[RingReplacement], ring: str) -> frozenset[str]:
    """All rings linked to `ring` by replacements, directly or through others (undirected)."""
    neighbours: defaultdict[str, set[str]] = defaultdict(set)
    for r in replacements:
        neighbours[r.old_ring].add(r.new_ring)
        neighbours[r.new_ring].add(r.old_ring)
    seen = {ring}
    todo = [ring]
    while todo:  # `seen` makes cycles and self-loops harmless
        for other in neighbours[todo.pop()] - seen:
            seen.add(other)
            todo.append(other)
    return frozenset(seen)


def same_bird(replacements: Iterable[RingReplacement], a: str, b: str) -> bool:
    return b in class_of(replacements, a)
