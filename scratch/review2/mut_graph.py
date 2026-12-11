import sys
p = "/tmp/review2/mut/pigeon/core/rings.py"
s = open(p).read()
old = '''        self._neighbours: defaultdict[str, set[str]] = defaultdict(set)
        for r in replacements:
            self._neighbours[r.old_ring].add(r.new_ring)
            self._neighbours[r.new_ring].add(r.old_ring)
        self._classes: dict[str, frozenset[str]] = {}

    def class_of(self, ring: str) -> frozenset[str]:
        """All rings linked to `ring` by replacements, directly or through others (undirected)."""
        known = self._classes.get(ring)
        if known is not None:
            return known
'''
new = '''        self._reps = list(replacements)
        self._classes: dict[str, frozenset[str]] = {}

    def class_of(self, ring: str) -> frozenset[str]:
        self._neighbours: defaultdict[str, set[str]] = defaultdict(set)
        for r in self._reps:
            self._neighbours[r.old_ring].add(r.new_ring)
            self._neighbours[r.new_ring].add(r.old_ring)
'''
assert s.count(old) == 1
open(p, "w").write(s.replace(old, new))
