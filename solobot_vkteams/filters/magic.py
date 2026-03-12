from __future__ import annotations

import re
from typing import Any, Callable

from .base import BaseFilter


class _Resolver:
    """Разрешает цепочку обращений к атрибутам объекта."""

    def __init__(self, attrs: tuple[str, ...]):
        self._attrs = attrs

    def resolve(self, obj: Any) -> Any:
        val = obj
        for attr in self._attrs:
            if val is None:
                return None
            val = getattr(val, attr, None)
        return val


class MagicFilter(BaseFilter):
    def __init__(self, attrs: tuple[str, ...] = (), check: Callable[[Any], bool] | None = None):
        self._attrs = attrs
        self._check = check

    def __getattr__(self, name: str) -> MagicFilter:
        if name.startswith("_"):
            raise AttributeError(name)
        return MagicFilter(self._attrs + (name,), self._check)

    # --- Операторы сравнения ---

    def __eq__(self, other: Any) -> MagicFilter:  # type: ignore[override]
        return MagicFilter(self._attrs, lambda v, o=other: v == o)

    def __ne__(self, other: Any) -> MagicFilter:  # type: ignore[override]
        return MagicFilter(self._attrs, lambda v, o=other: v != o)

    def __gt__(self, other: Any) -> MagicFilter:
        return MagicFilter(self._attrs, lambda v, o=other: v is not None and v > o)

    def __ge__(self, other: Any) -> MagicFilter:
        return MagicFilter(self._attrs, lambda v, o=other: v is not None and v >= o)

    def __lt__(self, other: Any) -> MagicFilter:
        return MagicFilter(self._attrs, lambda v, o=other: v is not None and v < o)

    def __le__(self, other: Any) -> MagicFilter:
        return MagicFilter(self._attrs, lambda v, o=other: v is not None and v <= o)

    # --- Строковые методы ---

    def startswith(self, prefix: str) -> MagicFilter:
        return MagicFilter(self._attrs, lambda v, p=prefix: isinstance(v, str) and v.startswith(p))

    def endswith(self, suffix: str) -> MagicFilter:
        return MagicFilter(self._attrs, lambda v, s=suffix: isinstance(v, str) and v.endswith(s))

    def contains(self, sub: str) -> MagicFilter:
        return MagicFilter(self._attrs, lambda v, s=sub: isinstance(v, str) and s in v)

    def regexp(self, pattern: str, flags: int = 0) -> MagicFilter:
        compiled = re.compile(pattern, flags)
        return MagicFilter(self._attrs, lambda v, r=compiled: isinstance(v, str) and r.search(v) is not None)

    def in_(self, collection: Any) -> MagicFilter:
        return MagicFilter(self._attrs, lambda v, c=collection: v in c)

    # --- Композиция ---

    def __and__(self, other: BaseFilter) -> BaseFilter:
        from .base import AndFilter
        return AndFilter(self, other)

    def __or__(self, other: BaseFilter) -> BaseFilter:
        from .base import OrFilter
        return OrFilter(self, other)

    def __invert__(self) -> BaseFilter:
        from .base import InvertFilter
        return InvertFilter(self)

    # --- Вычисление ---

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        resolver = _Resolver(self._attrs)
        value = resolver.resolve(event)
        if self._check is not None:
            return bool(self._check(value))
        return bool(value)

    def __hash__(self) -> int:
        return id(self)


F = MagicFilter()
