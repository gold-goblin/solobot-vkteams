from __future__ import annotations

import asyncio
import logging
import signal
from typing import Any, Callable

from .bot import Bot
from .enums import EventType
from .filters.base import BaseFilter
from .filters.magic import MagicFilter
from .fsm.context import FSMContext
from .fsm.storage import BaseStorage, MemoryStorage
from .middlewares.base import BaseMiddleware, _build_middleware_chain
from .polling import Polling
from .router import Router, HandlerType
from .types import Message, CallbackQuery, ChatMembersEvent, PinEvent, ChatInfoChanged

logger = logging.getLogger(__name__)


def _get_fsm_key(event: Any) -> str:
    """Формирует уникальный ключ для FSM-хранилища из события."""
    if isinstance(event, Message):
        user_id = event.from_user.user_id if event.from_user else "unknown"
        return f"{event.chat.chat_id}:{user_id}"
    if isinstance(event, CallbackQuery):
        user_id = event.from_user.user_id if event.from_user else "unknown"
        return f"{event.chat.chat_id}:{user_id}"
    if isinstance(event, ChatMembersEvent):
        return f"{event.chat.chat_id}:members"
    if isinstance(event, PinEvent):
        return f"{event.chat.chat_id}:pin"
    if isinstance(event, ChatInfoChanged):
        return f"{event.chat.chat_id}:info"
    return "unknown"


class Dispatcher:
    def __init__(self, storage: BaseStorage | None = None):
        self._root_router = Router(name="__root__")
        self.storage = storage or MemoryStorage()
        self.outer_middlewares: list[BaseMiddleware] = []

    # --- Делегирование декораторов корневому роутеру ---

    def message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._root_router.message(*filters)

    def callback_query(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._root_router.callback_query(*filters)

    def edited_message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._root_router.edited_message(*filters)

    def deleted_message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._root_router.deleted_message(*filters)

    def new_chat_members(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._root_router.new_chat_members(*filters)

    def left_chat_members(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._root_router.left_chat_members(*filters)

    def pinned_message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._root_router.pinned_message(*filters)

    def unpinned_message(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._root_router.unpinned_message(*filters)

    def changed_chat_info(self, *filters: BaseFilter | MagicFilter) -> Callable[[HandlerType], HandlerType]:
        return self._root_router.changed_chat_info(*filters)

    def include_router(self, router: Router) -> None:
        self._root_router.include_router(router)

    # --- Обработка событий ---

    async def _process_event(
        self, event_type: EventType, event: Any, bot: Bot
    ) -> None:
        # Внедряем бота в событие
        if hasattr(event, "_bot"):
            event._bot = bot
        # Также внедряем бота во вложенное сообщение CallbackQuery
        if isinstance(event, CallbackQuery) and event.message:
            event.message._bot = bot

        # Создаём FSM-контекст
        fsm_key = _get_fsm_key(event)
        state = FSMContext(self.storage, fsm_key)

        data: dict[str, Any] = {
            "bot": bot,
            "state": state,
            "dispatcher": self,
        }

        # Оборачиваем обработку корневого роутера внешними middleware
        async def root_handler(ev: Any, d: dict[str, Any]) -> Any:
            return await self._root_router.propagate_event(event_type, ev, d)

        wrapped = _build_middleware_chain(root_handler, self.outer_middlewares)
        try:
            await wrapped(event, data)
        except Exception:
            logger.exception("Error processing event %s", event_type)

    # --- Поллинг ---

    async def start_polling(self, bot: Bot) -> None:
        polling = Polling(bot)
        logger.info("Started polling...")

        async for event_type, event in polling.start():
            asyncio.create_task(self._process_event(event_type, event, bot))

    async def run_polling(self, bot: Bot) -> None:
        loop = asyncio.get_running_loop()
        stop_event = asyncio.Event()

        def _signal_handler() -> None:
            logger.info("Shutting down...")
            stop_event.set()

        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, _signal_handler)
            except NotImplementedError:
                # Windows не поддерживает add_signal_handler
                pass

        polling_task = asyncio.create_task(self.start_polling(bot))

        try:
            # На Windows используем альтернативный подход для обработки сигналов
            if not hasattr(signal, "SIGTERM") or True:
                # Подход с ожиданием задачи, совместимый с Windows
                try:
                    await polling_task
                except asyncio.CancelledError:
                    pass
        except KeyboardInterrupt:
            logger.info("Interrupted, shutting down...")
        finally:
            polling_task.cancel()
            try:
                await polling_task
            except asyncio.CancelledError:
                pass
            await bot.close()
            await self.storage.close()
            logger.info("Bot stopped.")
