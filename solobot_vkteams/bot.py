from __future__ import annotations

import json
import logging
from typing import Any

import aiohttp

from .keyboard import InlineKeyboardMarkup

logger = logging.getLogger(__name__)


def _kb_json(kb: Any) -> str | None:
    if kb is None:
        return None
    if isinstance(kb, InlineKeyboardMarkup):
        return kb.to_json()
    if isinstance(kb, list):
        return json.dumps(kb)
    return kb


def _fmt_json(fmt: Any) -> str | None:
    if fmt is None:
        return None
    if isinstance(fmt, (dict, list)):
        return json.dumps(fmt)
    return fmt


class Bot:
    def __init__(
        self,
        token: str,
        api_url_base: str = "https://api.icq.net/bot/v1",
        timeout_s: int = 20,
        poll_time_s: int = 60,
    ):
        self.token = token
        self.api_url_base = api_url_base.rstrip("/")
        self.timeout_s = timeout_s
        self.poll_time_s = poll_time_s
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.timeout_s + self.poll_time_s)
            )
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def _request(self, method: str, endpoint: str, **kwargs: Any) -> dict[str, Any]:
        session = await self._get_session()
        params: dict[str, Any] = kwargs.pop("params", {})
        params["token"] = self.token
        # Убираем None-значения
        params = {k: v for k, v in params.items() if v is not None}
        url = f"{self.api_url_base}/{endpoint}"

        async with session.request(method, url, params=params, **kwargs) as resp:
            if resp.status != 200:
                text = await resp.text()
                raise aiohttp.ClientResponseError(
                    resp.request_info,
                    resp.history,
                    status=resp.status,
                    message=f"API error {resp.status}: {text[:200]}",
                )
            result: dict[str, Any] = await resp.json(content_type=None)
            return result

    # --- Сообщения ---

    async def send_text(
        self,
        chat_id: str,
        text: str,
        reply_msg_id: str | None = None,
        forward_chat_id: str | None = None,
        forward_msg_id: str | None = None,
        inline_keyboard_markup: Any = None,
        parse_mode: str | None = None,
        format_: Any = None,
        thread_id: str | None = None,
    ) -> dict[str, Any]:
        if parse_mode and format_:
            raise ValueError("Cannot use format and parseMode at the same time")
        return await self._request("GET", "messages/sendText", params={
            "chatId": chat_id,
            "text": text,
            "replyMsgId": reply_msg_id,
            "forwardChatId": forward_chat_id,
            "forwardMsgId": forward_msg_id,
            "inlineKeyboardMarkup": _kb_json(inline_keyboard_markup),
            "parseMode": parse_mode,
            "format": _fmt_json(format_),
            "threadId": thread_id,
        })

    async def send_file(
        self,
        chat_id: str,
        file_id: str | None = None,
        file: Any = None,
        caption: str | None = None,
        reply_msg_id: str | None = None,
        forward_chat_id: str | None = None,
        forward_msg_id: str | None = None,
        inline_keyboard_markup: Any = None,
        parse_mode: str | None = None,
        format_: Any = None,
        thread_id: str | None = None,
    ) -> dict[str, Any]:
        if parse_mode and format_:
            raise ValueError("Cannot use format and parseMode at the same time")
        params = {
            "chatId": chat_id,
            "fileId": file_id,
            "caption": caption,
            "replyMsgId": reply_msg_id,
            "forwardChatId": forward_chat_id,
            "forwardMsgId": forward_msg_id,
            "inlineKeyboardMarkup": _kb_json(inline_keyboard_markup),
            "parseMode": parse_mode,
            "format": _fmt_json(format_),
            "threadId": thread_id,
        }
        if file is not None:
            data = aiohttp.FormData()
            data.add_field("file", file)
            return await self._request("POST", "messages/sendFile", params=params, data=data)
        return await self._request("GET", "messages/sendFile", params=params)

    async def send_voice(
        self,
        chat_id: str,
        file_id: str | None = None,
        file: Any = None,
        reply_msg_id: str | None = None,
        forward_chat_id: str | None = None,
        forward_msg_id: str | None = None,
        inline_keyboard_markup: Any = None,
        thread_id: str | None = None,
    ) -> dict[str, Any]:
        params = {
            "chatId": chat_id,
            "fileId": file_id,
            "replyMsgId": reply_msg_id,
            "forwardChatId": forward_chat_id,
            "forwardMsgId": forward_msg_id,
            "inlineKeyboardMarkup": _kb_json(inline_keyboard_markup),
            "threadId": thread_id,
        }
        if file is not None:
            data = aiohttp.FormData()
            data.add_field("file", file)
            return await self._request("POST", "messages/sendVoice", params=params, data=data)
        return await self._request("GET", "messages/sendVoice", params=params)

    async def edit_text(
        self,
        chat_id: str,
        msg_id: str,
        text: str,
        inline_keyboard_markup: Any = None,
        parse_mode: str | None = None,
        format_: Any = None,
    ) -> dict[str, Any]:
        if parse_mode and format_:
            raise ValueError("Cannot use format and parseMode at the same time")
        return await self._request("GET", "messages/editText", params={
            "chatId": chat_id,
            "msgId": msg_id,
            "text": text,
            "inlineKeyboardMarkup": _kb_json(inline_keyboard_markup),
            "parseMode": parse_mode,
            "format": _fmt_json(format_),
        })

    async def delete_messages(self, chat_id: str, msg_id: str) -> dict[str, Any]:
        return await self._request("GET", "messages/deleteMessages", params={
            "chatId": chat_id,
            "msgId": msg_id,
        })

    async def answer_callback_query(
        self,
        query_id: str,
        text: str = "",
        show_alert: bool = False,
        url: str | None = None,
    ) -> dict[str, Any]:
        return await self._request("GET", "messages/answerCallbackQuery", params={
            "queryId": query_id,
            "text": text,
            "showAlert": "true" if show_alert else "false",
            "url": url,
        })

    # --- Чаты ---

    async def get_chat_info(self, chat_id: str) -> dict[str, Any]:
        return await self._request("GET", "chats/getInfo", params={"chatId": chat_id})

    async def get_chat_admins(self, chat_id: str) -> dict[str, Any]:
        return await self._request("GET", "chats/getAdmins", params={"chatId": chat_id})

    async def get_chat_members(self, chat_id: str, cursor: str | None = None) -> dict[str, Any]:
        return await self._request("GET", "chats/getMembers", params={
            "chatId": chat_id, "cursor": cursor,
        })

    async def get_chat_blocked_users(self, chat_id: str) -> dict[str, Any]:
        return await self._request("GET", "chats/getBlockedUsers", params={"chatId": chat_id})

    async def get_chat_pending_users(self, chat_id: str) -> dict[str, Any]:
        return await self._request("GET", "chats/getPendingUsers", params={"chatId": chat_id})

    async def chat_block_user(
        self, chat_id: str, user_id: str, del_last_messages: bool = False
    ) -> dict[str, Any]:
        return await self._request("GET", "chats/blockUser", params={
            "chatId": chat_id,
            "userId": user_id,
            "delLastMessages": str(del_last_messages).lower(),
        })

    async def chat_unblock_user(self, chat_id: str, user_id: str) -> dict[str, Any]:
        return await self._request("GET", "chats/unblockUser", params={
            "chatId": chat_id, "userId": user_id,
        })

    async def chat_resolve_pending(
        self,
        chat_id: str,
        approve: bool = True,
        user_id: str = "",
        everyone: bool = False,
    ) -> dict[str, Any]:
        return await self._request("GET", "chats/resolvePending", params={
            "chatId": chat_id,
            "approve": str(approve).lower(),
            "userId": user_id,
            "everyone": str(everyone).lower(),
        })

    async def set_chat_title(self, chat_id: str, title: str) -> dict[str, Any]:
        return await self._request("GET", "chats/setTitle", params={
            "chatId": chat_id, "title": title,
        })

    async def set_chat_about(self, chat_id: str, about: str) -> dict[str, Any]:
        return await self._request("GET", "chats/setAbout", params={
            "chatId": chat_id, "about": about,
        })

    async def set_chat_rules(self, chat_id: str, rules: str) -> dict[str, Any]:
        return await self._request("GET", "chats/setRules", params={
            "chatId": chat_id, "rules": rules,
        })

    async def pin_message(self, chat_id: str, msg_id: str) -> dict[str, Any]:
        return await self._request("GET", "chats/pinMessage", params={
            "chatId": chat_id, "msgId": msg_id,
        })

    async def unpin_message(self, chat_id: str, msg_id: str) -> dict[str, Any]:
        return await self._request("GET", "chats/unpinMessage", params={
            "chatId": chat_id, "msgId": msg_id,
        })

    async def delete_chat_members(self, chat_id: str, members: list[str]) -> dict[str, Any]:
        return await self._request("GET", "chats/members/delete", params={
            "chatId": chat_id,
            "members": json.dumps([{"sn": m} for m in members]),
        })

    async def add_chat_members(self, chat_id: str, members: list[str]) -> dict[str, Any]:
        return await self._request("GET", "chats/members/add", params={
            "chatId": chat_id,
            "members": json.dumps([{"sn": m} for m in members]),
        })

    async def create_chat(
        self,
        name: str,
        about: str = "",
        rules: str = "",
        members: list[str] | None = None,
        public: bool = False,
        join_moderation: bool = False,
        default_role: str = "member",
    ) -> dict[str, Any]:
        return await self._request("GET", "chats/createChat", params={
            "name": name,
            "about": about,
            "rules": rules,
            "members": json.dumps([{"sn": m} for m in (members or [])]),
            "public": "true" if public else "false",
            "defaultRole": default_role,
            "joinModeration": "true" if join_moderation else "false",
        })

    # --- Файлы ---

    async def get_file_info(self, file_id: str) -> dict[str, Any]:
        return await self._request("GET", "files/getInfo", params={"fileId": file_id})

    # --- Прочее ---

    async def self_get(self) -> dict[str, Any]:
        return await self._request("GET", "self/get")

    async def send_actions(self, chat_id: str, actions: str) -> dict[str, Any]:
        return await self._request("GET", "chats/sendActions", params={
            "chatId": chat_id, "actions": actions,
        })

    # --- Треды (Threads) ---

    async def add_thread(self, chat_id: str, msg_id: str) -> "Thread":
        """Создаёт тред (обсуждение) к указанному сообщению.
        
        Args:
            chat_id: ID чата
            msg_id: ID сообщения, к которому создаётся тред
            
        Returns:
            Thread: Объект треда с thread_id
        """
        from .types import Thread

        result = await self._request("GET", "chats/addThread", params={
            "chatId": chat_id,
            "msgId": msg_id,
        })
        thread_id = result.get("threadId", "")
        return Thread(thread_id=thread_id, chat_id=chat_id, _bot=self)

    async def autosubscribe_to_threads(
        self, chat_id: str, enable: bool = True, with_existing: bool = False
    ) -> dict[str, Any]:
        """Включает/выключает автоподписку на треды в чате.
        
        Args:
            chat_id: ID чата
            enable: Включить или выключить автоподписку
            with_existing: Если True, бот также подпишется на уже существующие треды
            
        Returns:
            dict: Ответ API
        """
        return await self._request("GET", "chats/autosubscribeToThreads", params={
            "chatId": chat_id,
            "enable": "true" if enable else "false",
            "withExisting": "true" if with_existing else "false",
        })

    async def get_thread_subscribers(
        self, thread_id: str, cursor: str | None = None, page_size: int | None = None
    ) -> "ThreadSubscribers":
        """Получает список подписчиков треда.
        
        Args:
            thread_id: ID треда
            cursor: Курсор для пагинации (опционально)
            page_size: Размер страницы (опционально)
            
        Returns:
            ThreadSubscribers: Список подписчиков и курсор для следующей страницы
        """
        from .types import ThreadSubscribers, _parse_thread_subscribers

        params: dict[str, Any] = {"threadId": thread_id}
        if cursor is not None:
            params["cursor"] = cursor
        if page_size is not None:
            params["pageSize"] = page_size

        result = await self._request("GET", "chats/getThreadSubscribers", params=params)
        subscribers = _parse_thread_subscribers(result)
        subscribers._bot = self
        return subscribers
