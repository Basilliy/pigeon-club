"""Ring classes (F-13, F-14, F-16, A-7 variant 2): rings linked by replacements are one bird."""

from collections import defaultdict
from collections.abc import Iterable

from pigeon.core.model import RingReplacement


class RingIndex:
    """Classes of rings for one set of replacements: the graph is built once (plan, V4-4).

    A class, once found, is remembered for each of its rings, so a ring is walked at most once.
    """

    def __init__(self, replacements: Iterable[RingReplacement]) -> None:
        self._neighbours: defaultdict[str, set[str]] = defaultdict(set)
        for r in replacements:
            self._neighbours[r.old_ring].add(r.new_ring)
            self._neighbours[r.new_ring].add(r.old_ring)
        self._classes: dict[str, frozenset[str]] = {}

    def class_of(self, ring: str) -> frozenset[str]:
        """All rings linked to `ring` by replacements, directly or through others (undirected)."""
        known = self._classes.get(ring)
        if known is not None:
            return known
        seen = {ring}
        todo = [ring]
        while todo:  # `seen` makes cycles and self-loops harmless
            for other in self._neighbours[todo.pop()] - seen:
                seen.add(other)
                todo.append(other)
        found = frozenset(seen)
        for member in found:
            self._classes[member] = found
        return found


def class_of(replacements: Iterable[RingReplacement], ring: str) -> frozenset[str]:
    """All rings linked to `ring` by replacements, directly or through others (undirected)."""
    return RingIndex(replacements).class_of(ring)


def same_bird(replacements: Iterable[RingReplacement], a: str, b: str) -> bool:
    return b in class_of(replacements, a)
