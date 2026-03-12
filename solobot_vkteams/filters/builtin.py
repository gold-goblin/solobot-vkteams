from __future__ import annotations

import re
from typing import Any

from .base import BaseFilter
from ..enums import ChatType, Parts
from ..fsm.state import State


class Command(BaseFilter):
    def __init__(self, *commands: str):
        self.commands = [c.lower() for c in commands]

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        text = getattr(event, "text", None)
        if not text or not isinstance(text, str):
            return False
        # VK Teams поддерживает префиксы / и .
        if not text.startswith("/") and not text.startswith("."):
            return False
        cmd = text.split()[0][1:].lower()
        if not self.commands:
            return True  # любая команда
        return cmd in self.commands


class Regexp(BaseFilter):
    def __init__(self, pattern: str, flags: int = 0):
        self._re = re.compile(pattern, flags)

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        text = getattr(event, "text", None)
        if not text or not isinstance(text, str):
            return False
        return self._re.search(text) is not None


class ChatTypeFilter(BaseFilter):
    def __init__(self, chat_type: ChatType):
        self.chat_type = chat_type

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        chat = getattr(event, "chat", None)
        if chat is None:
            return False
        return getattr(chat, "type", None) == self.chat_type


class CallbackData(BaseFilter):
    def __init__(self, data: str):
        self.data = data

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        return getattr(event, "callback_data", None) == self.data


class CallbackDataPrefix(BaseFilter):
    def __init__(self, prefix: str):
        self.prefix = prefix

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        cd = getattr(event, "callback_data", None)
        return isinstance(cd, str) and cd.startswith(self.prefix)


def _has_part(event: Any, part_type: str | Parts) -> bool:
    parts: list[dict[str, Any]] | None = getattr(event, "parts", None)
    if not parts:
        return False
    return any(p.get("type") == part_type for p in parts if isinstance(p, dict))


class HasFile(BaseFilter):
    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        return _has_part(event, Parts.FILE)


class HasImage(BaseFilter):
    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        parts: list[dict[str, Any]] | None = getattr(event, "parts", None)
        if not parts:
            return False
        for p in parts:
            if isinstance(p, dict) and p.get("type") == Parts.FILE:
                payload: dict[str, Any] = p.get("payload", {})
                mime: str = payload.get("mimeType", "") if isinstance(payload, dict) else ""
                if mime.startswith("image/"):
                    return True
        return False


class HasSticker(BaseFilter):
    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        return _has_part(event, Parts.STICKER)


class HasMention(BaseFilter):
    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        return _has_part(event, Parts.MENTION)


class IsReply(BaseFilter):
    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        return _has_part(event, Parts.REPLY)


class IsForward(BaseFilter):
    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        return _has_part(event, Parts.FORWARD)


class StateFilter(BaseFilter):
    def __init__(self, *states: State | str | None):
        self.states: tuple[State | str | None, ...] = states

    async def __call__(self, event: Any, **kwargs: Any) -> bool:
        from ..fsm.context import FSMContext

        fsm_ctx: FSMContext | None = kwargs.get("state")
        if fsm_ctx is None:
            return None in self.states
        current = await fsm_ctx.get_state()
        return current in self.states
