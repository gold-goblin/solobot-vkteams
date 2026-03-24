"""
Пример: работа с тредами (обсуждениями) в VK Teams.

Треды — это обсуждения, привязанные к конкретному сообщению в чате.
Они позволяют организовать структурированные диалоги внутри групповых чатов.
"""

import asyncio
import logging

from solobot_vkteams import (
    Bot, Dispatcher, Router, Message, Command,
    Thread, ThreadSubscribers,
)

logging.basicConfig(level=logging.INFO)

TOKEN = "YOUR_TOKEN_HERE"
API_URL = "https://myteam.mail.ru/bot/v1"

bot = Bot(token=TOKEN, api_url_base=API_URL)
dp = Dispatcher()
router = Router()


# --- 1. Создание треда к сообщению ---
@router.message(Command("createthread"))
async def cmd_create_thread(event: Message, bot: Bot):
    """Создаёт тред к сообщению с командой /createthread"""
    # Создаём тред к текущему сообщению
    thread = await event.add_thread()
    
    await event.answer(
        f"✅ Тред создан!\n"
        f"Thread ID: {thread.thread_id}\n\n"
        f"Теперь вы можете обсуждать это сообщение в треде."
    )


# --- 2. Создание треда к конкретному сообщению по ID ---
@router.message(Command("thread"))
async def cmd_thread_by_id(event: Message, bot: Bot):
    """Создаёт тред к сообщению по его ID: /thread <msg_id>"""
    if not event.text:
        return
    
    parts = event.text.split(maxsplit=1)
    if len(parts) < 2:
        await event.answer("Использование: /thread <msg_id>")
        return
    
    msg_id = parts[1].strip()
    
    try:
        thread = await bot.add_thread(event.chat.chat_id, msg_id)
        await event.answer(f"✅ Тред создан! Thread ID: {thread.thread_id}")
    except Exception as e:
        await event.answer(f"❌ Ошибка создания треда: {e}")


# --- 3. Включение автоподписки на треды ---
@router.message(Command("autosubscribe"))
async def cmd_autosubscribe(event: Message, bot: Bot):
    """Включает автоподписку бота на все новые треды в чате"""
    try:
        await bot.autosubscribe_to_threads(
            chat_id=event.chat.chat_id,
            enable=True,
            with_existing=True,  # Подписаться также на существующие треды
        )
        await event.answer(
            "✅ Автоподписка на треды включена!\n"
            "Бот будет автоматически подписываться на все новые треды в этом чате."
        )
    except Exception as e:
        await event.answer(f"❌ Ошибка: {e}")


# --- 4. Выключение автоподписки ---
@router.message(Command("unsubscribe_auto"))
async def cmd_unsubscribe_auto(event: Message, bot: Bot):
    """Выключает автоподписку на треды"""
    try:
        await bot.autosubscribe_to_threads(
            chat_id=event.chat.chat_id,
            enable=False,
        )
        await event.answer("✅ Автоподписка на треды выключена.")
    except Exception as e:
        await event.answer(f"❌ Ошибка: {e}")


# --- 5. Получение подписчиков треда ---
@router.message(Command("subscribers"))
async def cmd_get_subscribers(event: Message, bot: Bot):
    """Показывает подписчиков треда: /subscribers <thread_id>"""
    if not event.text:
        return
    
    parts = event.text.split(maxsplit=1)
    if len(parts) < 2:
        await event.answer("Использование: /subscribers <thread_id>")
        return
    
    thread_id = parts[1].strip()
    
    try:
        result: ThreadSubscribers = await bot.get_thread_subscribers(thread_id)
        
        subscriber_list = "\n".join(
            f"• {sub.user_id}" for sub in result.subscribers[:20]
        )
        if len(result.subscribers) > 20:
            subscriber_list += f"\n... и ещё {len(result.subscribers) - 20} подписчиков"
        
        cursor_info = f"\n📝 Курсор: {result.cursor}" if result.cursor else ""
        
        await event.answer(
            f"👥 Подписчики треда ({len(result.subscribers)} всего):\n"
            f"{subscriber_list}"
            f"{cursor_info}"
        )
    except Exception as e:
        await event.answer(f"❌ Ошибка получения подписчиков: {e}")


# --- 6. Пагинация подписчиков ---
@router.message(Command("subscribers_page"))
async def cmd_subscribers_page(event: Message, bot: Bot):
    """Получает страницу подписчиков: /subscribers_page <thread_id> [cursor]"""
    if not event.text:
        return
    
    parts = event.text.split(maxsplit=2)
    if len(parts) < 2:
        await event.answer("Использование: /subscribers_page <thread_id> [cursor]")
        return
    
    thread_id = parts[1].strip()
    cursor = parts[2].strip() if len(parts) > 2 else None
    
    try:
        result: ThreadSubscribers = await bot.get_thread_subscribers(
            thread_id=thread_id,
            cursor=cursor,
            page_size=10,  # Получаем по 10 подписчиков за раз
        )
        
        subscriber_list = "\n".join(f"• {sub.user_id}" for sub in result.subscribers)
        
        next_page_info = ""
        if result.cursor:
            next_page_info = f"\n\n📄 Для следующей страницы:\n/subscribers_page {thread_id} {result.cursor}"
        
        await event.answer(
            f"👥 Подписчики (страница):\n{subscriber_list}{next_page_info}"
        )
    except Exception as e:
        await event.answer(f"❌ Ошибка: {e}")


# --- 7. Отправка сообщения в тред ---
@router.message(Command("threadmsg"))
async def cmd_send_to_thread(event: Message, bot: Bot):
    """Отправляет сообщение в тред: /threadmsg <thread_id> <текст>"""
    if not event.text:
        return
    
    parts = event.text.split(maxsplit=2)
    if len(parts) < 3:
        await event.answer("Использование: /threadmsg <thread_id> <текст сообщения>")
        return
    
    thread_id = parts[1].strip()
    text = parts[2].strip()
    
    try:
        # Отправка через Bot API
        await bot.send_text(
            chat_id=event.chat.chat_id,
            text=text,
            thread_id=thread_id,
        )
        await event.answer(f"✅ Сообщение отправлено в тред {thread_id}")
    except Exception as e:
        await event.answer(f"❌ Ошибка отправки: {e}")


# --- 8. Отправка через объект Thread ---
@router.message(Command("createthread_and_send"))
async def cmd_create_and_send(event: Message, bot: Bot):
    """Создаёт тред и сразу отправляет в него сообщение"""
    try:
        # Создаём тред
        thread = await event.add_thread()
        
        # Отправляем сообщение в созданный тред
        await thread.send_text(
            f"👋 Привет! Это первое сообщение в треде.\n\n"
            f"Thread ID: {thread.thread_id}\n"
            f"Здесь можно обсуждать оригинальное сообщение."
        )
        
        await event.answer(
            f"✅ Тред создан и сообщение отправлено!\n"
            f"Thread ID: {thread.thread_id}"
        )
    except Exception as e:
        await event.answer(f"❌ Ошибка: {e}")


# --- Справка по командам ---
@router.message(Command("threadhelp"))
async def cmd_thread_help(event: Message, bot: Bot):
    """Показывает справку по работе с тредами"""
    help_text = """
🧵 Команды для работы с тредами:

/createthread — Создать тред к текущему сообщению
/createthread_and_send — Создать тред и отправить в него сообщение
/thread <msg_id> — Создать тред к сообщению по ID
/threadmsg <thread_id> <текст> — Отправить сообщение в тред
/autosubscribe — Включить автоподписку на треды
/unsubscribe_auto — Выключить автоподписку
/subscribers <thread_id> — Показать подписчиков треда
/subscribers_page <thread_id> [cursor] — Постраничный просмотр
/threadhelp — Показать эту справку

Треды позволяют организовать обсуждения внутри чата,
привязанные к конкретным сообщениям.
"""
    await event.answer(help_text)


dp.include_router(router)

if __name__ == "__main__":
    asyncio.run(dp.run_polling(bot))
