"""Step 3: ring classes (T3.1 ... T3.8). A replacement links two rings; direction is irrelevant."""

import pytest

from pigeon.core.model import RingReplacement
from pigeon.core.rings import RingIndex, class_of, same_bird

A, B, C = "UA-26-0008", "UA-26-0108", "UA-26-0208"
CHAIN = [RingReplacement(A, B), RingReplacement(B, C)]

pytestmark = pytest.mark.timeout(5)


def test_t3_1_two_links_ends_of_the_chain() -> None:
    assert same_bird(CHAIN, A, C)


def test_t3_2_only_the_first_link() -> None:
    assert not same_bird(CHAIN[:1], A, C)


def test_t3_3_no_replacements() -> None:
    assert not same_bird([], A, C)
    assert same_bird([], A, A)


def test_t3_4_links_in_reverse_order_of_the_list() -> None:
    assert same_bird(list(reversed(CHAIN)), A, C)


def test_t3_5_query_in_reverse_direction() -> None:
    assert same_bird(CHAIN, C, A)


def test_t3_6_cycle_and_self_loop_terminate() -> None:
    replacements = [RingReplacement("A", "B"), RingReplacement("B", "A"), RingReplacement("C", "C")]
    assert same_bird(replacements, "A", "B")
    assert not same_bird(replacements, "A", "C")
    assert class_of(replacements, "C") == {"C"}


def test_t3_7_rings_are_compared_exactly() -> None:
    assert not same_bird(CHAIN, "ua-26-0008", A)
    assert not same_bird(CHAIN, A + " ", A)


def test_t3_8_class_of_the_middle_ring() -> None:
    assert class_of(CHAIN, B) == frozenset({A, B, C})


def test_class_of_a_ring_without_replacements_is_itself() -> None:
    assert class_of(CHAIN, "X") == frozenset({"X"})
    assert class_of([], "X") == frozenset({"X"})


def test_two_separate_birds_do_not_merge() -> None:
    replacements = [*CHAIN, RingReplacement("X", "Y")]
    assert not same_bird(replacements, A, "X")
    assert same_bird(replacements, "Y", "X")
    assert class_of(replacements, "X") == {"X", "Y"}


def test_replacements_may_be_a_one_shot_iterator() -> None:
    assert same_bird(iter(CHAIN), A, C)


def test_ring_index_remembers_the_class_for_each_of_its_rings() -> None:
    index = RingIndex(CHAIN)
    first = index.class_of(A)
    assert first == frozenset({A, B, C})
    assert index.class_of(C) is first  # found while walking from A: the same object
    assert index.class_of("X") == frozenset({"X"})
    assert index.class_of("X") is index.class_of("X")
