"""Shared snapshot indexes used by the bench and editor."""

from __future__ import annotations

from collections.abc import Iterator, MutableMapping
from typing import Generic, TypeVar


K = TypeVar("K")
V = TypeVar("V")


class SnapshotMap(MutableMapping[K, V], Generic[K, V]):
    """Hash table whose copies share buckets until a writer changes one."""

    def __init__(self, values=()):
        self._buckets = [{} for _ in range(128)]
        self._owned = set(range(len(self._buckets)))
        self._size = 0
        self.update(values)

    def copy(self):
        clone = type(self).__new__(type(self))
        clone._buckets = self._buckets.copy()
        clone._size = self._size
        clone._owned = set()
        self._owned.clear()
        return clone

    def _bucket(self, key, *, write=False):
        index = hash(key) % len(self._buckets)
        if write and index not in self._owned:
            self._buckets[index] = self._buckets[index].copy()
            self._owned.add(index)
        return self._buckets[index]

    def __getitem__(self, key):
        return self._bucket(key)[key]

    def __setitem__(self, key, value):
        bucket = self._bucket(key, write=True)
        if key not in bucket:
            self._size += 1
        bucket[key] = value

    def __delitem__(self, key):
        del self._bucket(key, write=True)[key]
        self._size -= 1

    def __len__(self):
        return self._size

    def __iter__(self) -> Iterator[K]:
        for bucket in self._buckets:
            yield from bucket


class TextIndex:
    """Case-insensitive contains search with stable result ordering."""

    def __init__(self, entries):
        self._entries = []
        self._postings: dict[str, list[int]] = {}
        for value, texts in entries:
            index = len(self._entries)
            normalized = tuple(text.casefold() for text in texts)
            self._entries.append((value, normalized))
            grams = {
                text[start:start + size]
                for text in normalized for size in (1, 2, 3)
                for start in range(len(text) - size + 1)
            }
            for gram in grams:
                self._postings.setdefault(gram, []).append(index)

    def find(self, query: str, *, prefix_first=False):
        needle = query.casefold()
        if not needle:
            return (value for value, _ in self._entries)
        width = min(len(needle), 3)
        grams = {needle[i:i + width] for i in range(len(needle) - width + 1)}
        candidates = min((self._postings.get(gram, ()) for gram in grams), key=len)

        def matches(first):
            for index in candidates:
                value, texts = self._entries[index]
                prefix = texts[0].startswith(needle)
                if (first is None or prefix == first) and any(needle in text for text in texts):
                    yield value

        if prefix_first:
            from itertools import chain

            return chain(matches(True), matches(False))
        return matches(None)


class NameIndex:
    """Substring postings for names whose set changes during editing."""

    def __init__(self, names):
        self._postings = SnapshotMap()
        for name in names:
            for gram in self._grams(name):
                self._postings.setdefault(gram, set()).add(name)

    @staticmethod
    def _grams(name):
        text = name.casefold()
        return {text[start:start + width] for width in (1, 2, 3)
                for start in range(len(text) - width + 1)}

    def updated(self, removed, added):
        clone = type(self).__new__(type(self))
        clone._postings = self._postings.copy()
        changed = {}
        for names, add in ((removed, False), (added, True)):
            for name in names:
                for gram in self._grams(name):
                    posting = changed.get(gram)
                    if posting is None:
                        posting = changed[gram] = set(self._postings.get(gram, ()))
                    if add:
                        posting.add(name)
                    else:
                        posting.discard(name)
        for gram, posting in changed.items():
            if posting:
                clone._postings[gram] = posting
            else:
                clone._postings.pop(gram, None)
        return clone

    def find(self, query):
        needle = query.casefold()
        if not needle:
            return iter(())
        width = min(len(needle), 3)
        grams = {needle[i:i + width] for i in range(len(needle) - width + 1)}
        candidates = min((self._postings.get(gram, ()) for gram in grams), key=len)
        return (name for name in sorted(candidates) if needle in name.casefold())
