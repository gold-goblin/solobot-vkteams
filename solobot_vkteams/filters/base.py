from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseFilter(ABC):
    @abstractmethod
    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        ...

    def __and__(self, other: BaseFilter) -> BaseFilter:
        return AndFilter(self, other)

    def __or__(self, other: BaseFilter) -> BaseFilter:
        return OrFilter(self, other)

    def __invert__(self) -> BaseFilter:
        return InvertFilter(self)


class AndFilter(BaseFilter):
    def __init__(self, left: BaseFilter, right: BaseFilter):
        self.left = left
        self.right = right

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        return await self.left(event, **kwargs) and await self.right(event, **kwargs)


class OrFilter(BaseFilter):
    def __init__(self, left: BaseFilter, right: BaseFilter):
        self.left = left
        self.right = right

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        return await self.left(event, **kwargs) or await self.right(event, **kwargs)


class InvertFilter(BaseFilter):
    def __init__(self, target: BaseFilter):
        self.target = target

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        return not await self.target(event, **kwargs)
