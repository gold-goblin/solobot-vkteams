from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Awaitable


class BaseMiddleware(ABC):
    @abstractmethod
    async def __call__(
        self,
        handler: Callable[[Any, dict[str, Any]], Awaitable[Any]],
        event: Any,
        data: dict[str, Any],
    ) -> Any:
        ...


def _build_middleware_chain(
    handler: Callable[[Any, dict[str, Any]], Awaitable[Any]],
    middlewares: list[BaseMiddleware],
) -> Callable[[Any, dict[str, Any]], Awaitable[Any]]:
    for mw in reversed(middlewares):
        prev_handler = handler

        async def wrapped(event: Any, data: dict[str, Any], _mw=mw, _h=prev_handler) -> Any:
            return await _mw(_h, event, data)

        handler = wrapped
    return handler
