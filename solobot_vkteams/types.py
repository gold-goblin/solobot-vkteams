from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from .enums import ChatType, EventType

if TYPE_CHECKING:
    from .bot import Bot


@dataclass
class Chat:
    chat_id: str
    type: ChatType | None = None
    title: str | None = None


@dataclass
class User:
    user_id: str
    first_name: str | None = None
    last_name: str | None = None


@dataclass
class Message:
    msg_id: str
    chat: Chat
    from_user: User | None = None
    text: str | None = None
    timestamp: int | None = None
    parts: list[dict[str, Any]] | None = None
    format: dict[str, Any] | None = None
    _bot: Bot | None = field(default=None, repr=False)

    async def answer(self, text: str, **kwargs: Any) -> dict[str, Any]:
        if self._bot is None:
            raise RuntimeError("Bot is not injected into this Message")
        return await self._bot.send_text(self.chat.chat_id, text, **kwargs)

    async def reply(self, text: str, **kwargs: Any) -> dict[str, Any]:
        if self._bot is None:
            raise RuntimeError("Bot is not injected into this Message")
        return await self._bot.send_text(
            self.chat.chat_id, text, reply_msg_id=self.msg_id, **kwargs
        )

    async def add_thread(self) -> Thread:
        """Создаёт тред (обсуждение) к этому сообщению.
        
        Returns:
            Thread: Объект созданного треда с thread_id
        """
        if self._bot is None:
            raise RuntimeError("Bot is not injected into this Message")
        return await self._bot.add_thread(self.chat.chat_id, self.msg_id)


@dataclass
class CallbackQuery:
    query_id: str
    chat: Chat
    from_user: User | None = None
    message: Message | None = None
    callback_data: str | None = None
    _bot: Bot | None = field(default=None, repr=False)

    async def answer(self, text: str = "", show_alert: bool = False, url: str | None = None) -> dict[str, Any]:
        if self._bot is None:
            raise RuntimeError("Bot is not injected into this CallbackQuery")
        return await self._bot.answer_callback_query(
            self.query_id, text, show_alert=show_alert, url=url
        )


@dataclass
class ChatMembersEvent:
    chat: Chat
    members: list[User] = field(default_factory=list)
    added_by: User | None = None
    _bot: Bot | None = field(default=None, repr=False)


@dataclass
class PinEvent:
    chat: Chat
    msg_id: str | None = None
    from_user: User | None = None
    _bot: Bot | None = field(default=None, repr=False)


@dataclass
class ChatInfoChanged:
    chat: Chat
    changed_by: User | None = None
    _bot: Bot | None = field(default=None, repr=False)


@dataclass
class Thread:
    """Представляет тред (обсуждение) в чате."""
    thread_id: str
    chat_id: str | None = None
    _bot: Bot | None = field(default=None, repr=False)

    async def send_text(self, text: str, **kwargs: Any) -> dict[str, Any]:
        """Отправляет текстовое сообщение в этот тред.
        
        Args:
            text: Текст сообщения
            **kwargs: Дополнительные параметры (parse_mode, inline_keyboard_markup и т.д.)
            
        Returns:
            dict: Ответ API
            
        Raises:
            RuntimeError: Если bot не установлен или thread_id отсутствует
        """
        if self._bot is None:
            raise RuntimeError("Bot is not injected into this Thread")
        if not self.thread_id:
            raise RuntimeError("Thread ID is not set for this Thread")
        return await self._bot.send_text(
            chat_id=self.thread_id,
            text=text,
            **kwargs
        )

    async def send_file(self, **kwargs: Any) -> dict[str, Any]:
        """Отправляет файл в этот тред.
        
        Args:
            **kwargs: Дополнительные параметры (file_id, file, caption и т.д.)
            
        Returns:
            dict: Ответ API
            
        Raises:
            RuntimeError: Если bot не установлен или thread_id отсутствует
        """
        if self._bot is None:
            raise RuntimeError("Bot is not injected into this Thread")
        if not self.thread_id:
            raise RuntimeError("Thread ID is not set for this Thread")
        return await self._bot.send_file(
            chat_id=self.thread_id,
            **kwargs
        )

    async def send_voice(self, **kwargs: Any) -> dict[str, Any]:
        """Отправляет голосовое сообщение в этот тред.
        
        Args:
            **kwargs: Дополнительные параметры (file_id, file и т.д.)
            
        Returns:
            dict: Ответ API
            
        Raises:
            RuntimeError: Если bot не установлен или thread_id отсутствует
        """
        if self._bot is None:
            raise RuntimeError("Bot is not injected into this Thread")
        if not self.thread_id:
            raise RuntimeError("Thread ID is not set for this Thread")
        return await self._bot.send_voice(
            chat_id=self.thread_id,
            **kwargs
        )


@dataclass
class Subscriber:
    """Представляет подписчика треда."""
    user_id: str
    _bot: Bot | None = field(default=None, repr=False)


@dataclass
class ThreadSubscribers:
    """Список подписчиков треда с информацией о пагинации."""
    subscribers: list[Subscriber] = field(default_factory=list)
    cursor: str | None = None
    _bot: Bot | None = field(default=None, repr=False)


def _parse_chat(data: dict[str, Any]) -> Chat:
    return Chat(
        chat_id=data.get("chatId", ""),
        type=ChatType(data["type"]) if "type" in data else None,
        title=data.get("title"),
    )


def _parse_user(data: dict[str, Any] | None) -> User | None:
    if not data:
        return None
    return User(
        user_id=data.get("userId", data.get("sn", "")),
        first_name=data.get("firstName"),
        last_name=data.get("lastName"),
    )


def _parse_users(data: list[dict[str, Any]] | None) -> list[User]:
    if not data:
        return []
    return [u for d in data if (u := _parse_user(d)) is not None]


def _parse_subscriber(data: dict[str, Any]) -> Subscriber | None:
    """Парсит подписчика из данных API."""
    user_id = data.get("userId") or data.get("sn")
    if not user_id:
        return None
    return Subscriber(user_id=user_id)


def _parse_thread_subscribers(data: dict[str, Any]) -> ThreadSubscribers:
    """Парсит список подписчиков треда из данных API."""
    subscribers_data = data.get("subscribers", [])
    subscribers = [
        s for d in subscribers_data
        if (s := _parse_subscriber(d)) is not None
    ]
    return ThreadSubscribers(
        subscribers=subscribers,
        cursor=data.get("cursor"),
    )


Event = Message | CallbackQuery | ChatMembersEvent | PinEvent | ChatInfoChanged


def parse_event(raw: dict[str, Any]) -> tuple[EventType, Event | dict[str, Any]]:
    event_type = EventType(raw["type"])
    payload = raw.get("payload", {})

    if event_type in (EventType.NEW_MESSAGE, EventType.EDITED_MESSAGE, EventType.DELETED_MESSAGE):
        chat_data = payload.get("chat", {})
        return event_type, Message(
            msg_id=payload.get("msgId", ""),
            chat=_parse_chat(chat_data),
            from_user=_parse_user(payload.get("from")),
            text=payload.get("text"),
            timestamp=payload.get("timestamp"),
            parts=payload.get("parts"),
            format=payload.get("format"),
        )

    if event_type == EventType.CALLBACK_QUERY:
        msg_data = payload.get("message", {})
        chat_data = msg_data.get("chat", {})
        # queryId содержит user_id: queryId.split(':')[1]
        query_id = payload.get("queryId", "")
        from_user = _parse_user(payload.get("from"))
        if from_user is None and ":" in query_id:
            from_user = User(user_id=query_id.split(":")[1])
        message = Message(
            msg_id=msg_data.get("msgId", ""),
            chat=_parse_chat(chat_data),
            from_user=_parse_user(msg_data.get("from")),
            text=msg_data.get("text"),
            timestamp=msg_data.get("timestamp"),
        )
        return event_type, CallbackQuery(
            query_id=query_id,
            chat=_parse_chat(chat_data),
            from_user=from_user,
            message=message,
            callback_data=payload.get("callbackData"),
        )

    if event_type in (EventType.NEW_CHAT_MEMBERS, EventType.LEFT_CHAT_MEMBERS):
        chat_data = payload.get("chat", {})
        return event_type, ChatMembersEvent(
            chat=_parse_chat(chat_data),
            members=_parse_users(payload.get("newMembers") or payload.get("leftMembers")),
            added_by=_parse_user(payload.get("addedBy") or payload.get("removedBy")),
        )

    if event_type in (EventType.PINNED_MESSAGE, EventType.UNPINNED_MESSAGE):
        chat_data = payload.get("chat", {})
        return event_type, PinEvent(
            chat=_parse_chat(chat_data),
            msg_id=payload.get("msgId"),
            from_user=_parse_user(payload.get("from")),
        )

    if event_type == EventType.CHANGED_CHAT_INFO:
        chat_data = payload.get("chat", {})
        return event_type, ChatInfoChanged(
            chat=_parse_chat(chat_data),
            changed_by=_parse_user(payload.get("from")),
        )

    return event_type, payload
