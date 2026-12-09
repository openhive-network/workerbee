"""Insertion-ordered set matching JavaScript ``Set`` iteration semantics."""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Iterator, MutableSet
from typing import TypeVar

# not in the syntax of PEP 695: get_type_hints() of Python 3.12.0 - 3.12.3 cannot resolve it (CPython gh-114053)
T = TypeVar("T", bound=Hashable)


class OrderedSet(MutableSet[T]):
    """A small mutable set that preserves first-insertion order when iterated."""

    def __init__(self, values: Iterable[T] = ()) -> None:
        self._items: dict[T, None] = {}
        for value in values:
            self.add(value)

    def __contains__(self, value: object) -> bool:
        return value in self._items

    def __iter__(self) -> Iterator[T]:
        return iter(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def add(self, value: T) -> None:
        self._items[value] = None

    def discard(self, value: T) -> None:
        self._items.pop(value, None)
