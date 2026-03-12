"""
Пример: получение сообщений от пользователя.

Бот слушает все входящие сообщения и выводит их в консоль.
Дополнительно показаны фильтры: по тексту, по команде, по регулярке.
"""

import asyncio
import logging

from solobot_vkteams import Bot, Dispatcher, Router, F, Message, Command, Regexp

logging.basicConfig(level=logging.INFO)

TOKEN = "YOUR_TOKEN_HERE"
API_URL = "https://myteam.mail.ru/bot/v1"

bot = Bot(token=TOKEN, api_url_base=API_URL)
dp = Dispatcher()
router = Router()


# --- Обработка команды /start или .start ---
@router.message(Command("start"))
async def on_start(event: Message, bot: Bot):
    print(f"[КОМАНДА] /start от {event.from_user}")


# --- Обработка любого текстового сообщения ---
@router.message(F.text)
async def on_any_text(event: Message, bot: Bot):
    print(f"[СООБЩЕНИЕ] Чат: {event.chat.chat_id}")
    print(f"  От: {event.from_user}")
    print(f"  Текст: {event.text}")
    print(f"  ID сообщения: {event.msg_id}")
    print()


dp.include_router(router)
asyncio.run(dp.run_polling(bot))
