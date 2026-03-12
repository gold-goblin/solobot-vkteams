"""
Пример: отправка сообщения пользователю.

Показаны способы:
  1. Ответ через bot.send_text() с указанием chat_id
  2. Быстрый ответ через event.answer()
  3. Ответ с цитированием через event.reply()
  4. Отправка с inline-кнопками
"""

import asyncio
import logging

from solobot_vkteams import (
    Bot, Dispatcher, Router, F, Message, CallbackQuery, Command,
    InlineKeyboardMarkup, InlineKeyboardButton,
)

logging.basicConfig(level=logging.INFO)

TOKEN = "YOUR_TOKEN_HERE"
API_URL = "https://myteam.mail.ru/bot/v1"

bot = Bot(token=TOKEN, api_url_base=API_URL)
dp = Dispatcher()
router = Router()


# --- 1. Отправка через bot.send_text() ---
@router.message(Command("hello"))
async def cmd_hello(event: Message, bot: Bot):
    # Отправляем сообщение напрямую по chat_id пользователя
    await bot.send_text(
        chat_id=event.chat.chat_id,
        text="Привет! Это ответ через bot.send_text()",
    )


# --- 2. Быстрый ответ через event.answer() ---
@router.message(Command("ping"))
async def cmd_ping(event: Message, bot: Bot):
    # answer() автоматически отправляет в тот же чат
    await event.answer("Pong!")


# --- 3. Ответ с цитированием (reply) ---
@router.message(Command("quote"))
async def cmd_quote(event: Message, bot: Bot):
    # reply() отправляет с цитированием исходного сообщения
    await event.reply("Это ответ с цитатой на ваше сообщение")


# --- 4. Отправка с inline-кнопками ---
@router.message(Command("menu"))
async def cmd_menu(event: Message, bot: Bot):
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton(text="Да", callback_data="confirm_yes"),
        InlineKeyboardButton(text="Нет", callback_data="confirm_no"),
    )
    kb.row(
        InlineKeyboardButton(text="Открыть сайт", url="https://example.com"),
    )
    await bot.send_text(
        chat_id=event.chat.chat_id,
        text="Выберите действие:",
        inline_keyboard_markup=kb,
    )


# --- Обработка нажатий на кнопки ---
@router.callback_query(F.callback_data == "confirm_yes")
async def on_yes(event: CallbackQuery, bot: Bot):
    await event.answer("Вы выбрали: Да")


@router.callback_query(F.callback_data == "confirm_no")
async def on_no(event: CallbackQuery, bot: Bot):
    await event.answer("Вы выбрали: Нет")


dp.include_router(router)
asyncio.run(dp.run_polling(bot))
