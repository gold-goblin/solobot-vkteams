"""
Пример: отправка сообщения в канал.

В VK Teams канал — это чат с типом "channel".
Для отправки в канал бот должен быть добавлен в канал как администратор.

Chat ID канала можно:
  - получить из входящего события (event.chat.chat_id)
  - узнать через API /chats/getInfo
  - скопировать из настроек канала в VK Teams
"""

import asyncio
import logging

from solobot_vkteams import (
    Bot,
    Dispatcher,
    Router,
    Message,
    Command,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

logging.basicConfig(level=logging.INFO)

TOKEN = "YOUR_TOKEN_HERE"
API_URL = "https://myteam.mail.ru/bot/v1"

# ID канала (можно получить из настроек канала в VK Teams)
CHANNEL_ID = "YOUR_CHANNEL_ID_HERE"

bot = Bot(token=TOKEN, api_url_base=API_URL)
dp = Dispatcher()
router = Router()


# --- Отправка в канал по команде от пользователя ---
@router.message(Command("publish"))
async def cmd_publish(event: Message, bot: Bot):
    if not event.text:
        return

    # Текст после команды: "/publish Текст новости" -> "Текст новости"
    content = event.text.split(maxsplit=1)
    if len(content) < 2:
        await event.answer("Использование: /publish <текст для канала>")
        return

    text = content[1]

    # Отправляем в канал
    await bot.send_text(chat_id=CHANNEL_ID, text=text)
    await event.answer("Опубликовано в канал!")


# --- Отправка в канал с кнопками ---
@router.message(Command("announce"))
async def cmd_announce(event: Message, bot: Bot):
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton(text="Подробнее", url="https://example.com"),
    )

    await bot.send_text(
        chat_id=CHANNEL_ID,
        text="Важное объявление от бота!",
        inline_keyboard_markup=kb,
    )
    await event.answer("Объявление отправлено в канал!")


# --- Пересылка сообщения пользователя в канал ---
@router.message(Command("forward"))
async def cmd_forward(event: Message, bot: Bot):
    # Пересылаем сообщение из чата пользователя в канал
    await bot.send_text(
        chat_id=CHANNEL_ID,
        text=f"Сообщение от пользователя:\n\n{event.text or ''}",
    )
    await event.answer("Ваше сообщение переслано в канал!")


dp.include_router(router)
asyncio.run(dp.run_polling(bot))
