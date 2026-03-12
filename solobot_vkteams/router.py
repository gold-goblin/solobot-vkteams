from __future__ import annotations

import inspect
import logging
from typing import Any, Callable, Awaitable, Union

from .enums import EventType
from .filters.base import BaseFilter
from .filters.magic import MagicFilter
from .middlewares.base import BaseMiddleware, _build_middleware_chain

logger = logging.getLogger(__name__)

HandlerType = Callable[..., Awaitable[Any]]


class _HandlerRecord:
    __slots__ = ("callback", "filters")

    def __init__(self, callback: HandlerType, filters: list[BaseFilter | MagicFilter]):
        self.callback = callback
        self.filters = filters


class Router:
    def __init__(self, name: str | None = None):
        self.name = name or ""
        self._handlers: dict[EventType, list[_HandlerRecord]] = {}
        self._sub_routers: list[Router] = []
        self.outer_middlewares: list[BaseMiddleware] = []
        self.inner_middlewares: list[BaseMiddleware] = []

    def include_router(self, router: Router) -> None:
        self._sub_routers.append(router)

    # --- Фабрики декораторов ---

    def _register(self, event_type: EventType, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        def decorator(callback: HandlerType) -> HandlerType:
            record = _HandlerRecord(callback, list(filters))
            self._handlers.setdefault(event_type, []).append(record)
            return callback
        return decorator

    def message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._register(EventType.NEW_MESSAGE, *filters)

    def callback_query(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._register(EventType.CALLBACK_QUERY, *filters)

    def edited_message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._register(EventType.EDITED_MESSAGE, *filters)

    def deleted_message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._register(EventType.DELETED_MESSAGE, *filters)

    def new_chat_members(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._register(EventType.NEW_CHAT_MEMBERS, *filters)

    def left_chat_members(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._register(EventType.LEFT_CHAT_MEMBERS, *filters)

    def pinned_message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._register(EventType.PINNED_MESSAGE, *filters)

    def unpinned_message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._register(EventType.UNPINNED_MESSAGE, *filters)

    def changed_chat_info(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._register(EventType.CHANGED_CHAT_INFO, *filters)

    # --- Распространение событий ---

    async def propagate_event(
        self,
        event_type: EventType,
        event: Any,
        data: dict[str, Any],
    ) -> bool:
        # Сначала проверяем собственные обработчики
        for record in self._handlers.get(event_type, []):
            if await self._check_filters(record.filters, event, data):
                handler = self._inject_handler(record.callback, event, data)
                # Оборачиваем внутренними middleware
                wrapped = _build_middleware_chain(handler, self.inner_middlewares)
                await wrapped(event, data)
                return True

        # Затем пробуем дочерние роутеры
        for sub in self._sub_routers:
            # Оборачиваем обработку дочернего роутера его внешними middleware
            async def sub_propagate(ev: Any, d: dict[str, Any], r: Router = sub) -> bool:
                return await r.propagate_event(event_type, ev, d)

            wrapped_sub = _build_middleware_chain(
                self._make_sub_handler(sub, event_type), sub.outer_middlewares
            )
            result = await wrapped_sub(event, data)
            if result:
                return True

        return False

    @staticmethod
    def _make_sub_handler(sub: Router, event_type: EventType) -> Callable[[Any, dict[str, Any]], Awaitable[bool]]:
        async def handler(event: Any, data: dict[str, Any]) -> bool:
            return await sub.propagate_event(event_type, event, data)
        return handler

    @staticmethod
    async def _check_filters(
        filters: list[BaseFilter | MagicFilter], event: Any, data: dict[str, Any]
    ) -> bool:
        for f in filters:
            result = await f(event, **data)
            if not result:
                return False
        return True

    @staticmethod
    def _inject_handler(
        callback: HandlerType, event: Any, data: dict[str, Any]
    ) -> Callable[[Any, dict[str, Any]], Awaitable[Any]]:
        sig = inspect.signature(callback)
        params = list(sig.parameters.keys())

        async def handler(ev: Any, d: dict[str, Any]) -> Any:
            kwargs: dict[str, Any] = {}
            for name in params:
                if name == "event":
                    kwargs["event"] = ev
                elif name in d:
                    kwargs[name] = d[name]
            return await callback(**kwargs)

        return handler
