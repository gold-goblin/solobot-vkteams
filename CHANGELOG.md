# Changelog

Все изменения проекта будут документироваться в этом файле.

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.0.0/),
и этот проект придерживается [Semantic Versioning](https://semver.org/lang/ru/).

## [0.2.1] - 2026-05-13

### Исправлено

- **Исправлена отправка сообщений в тред** — параметр `thread_id` убран из `send_text()`, `send_file()`, `send_voice()`. Для отправки сообщения в тред теперь нужно передавать `thread_id` как `chat_id`, что соответствует официальному API VK Teams.
- **Исправлены endpoints для работы с тредами**:
  - `Bot.add_thread()` — endpoint исправлен на `threads/add`
  - `Bot.autosubscribe_to_threads()` — endpoint исправлен на `threads/autosubscribe`
  - `Bot.get_thread_subscribers()` — endpoint исправлен на `threads/subscribers/get`
- **`Thread.send_text()`** теперь корректно отправляет сообщения в тред, используя `thread_id` как `chat_id`.
- Добавлены методы `Thread.send_file()` и `Thread.send_voice()` для консистентности.

## [0.2.0] - 2025-03-24

### Добавлено

- **Поддержка тредов (threads)** — реализация API тредов VK Teams:
  - `Bot.add_thread()` — создание треда к сообщению
  - `Bot.autosubscribe_to_threads()` — автоподписка на треды
  - `Bot.get_thread_subscribers()` — получение подписчиков треда с пагинацией
  - `Message.add_thread()` — удобный метод для создания треда к сообщению
  - `Thread.send_text()` — отправка сообщения в тред через объект Thread
  - Новые типы: `Thread`, `ThreadSubscribers`, `Subscriber`
  - Примеры использования в `examples/threads.py`

## [0.1.0] - 2025-03-XX

### Добавлено

- Первый релиз библиотеки
- Базовая архитектура: Bot → Dispatcher → Router → Handlers
- Поддержка long-polling для получения событий
- Фильтры: `Command`, `Regexp`, `ChatTypeFilter`, `CallbackData`, `CallbackDataPrefix`, `HasFile`, `HasImage`, `HasSticker`, `HasMention`, `IsReply`, `IsForward`, `StateFilter`
- Magic Filter (`F`) для цепочек атрибутов
- FSM (Finite State Machine) с `State`, `StatesGroup`, `FSMContext`, `MemoryStorage`
- Middleware (внешние и внутренние)
- Inline-клавиатуры (`InlineKeyboardMarkup`, `InlineKeyboardButton`)
- Методы API:
  - Сообщения: `send_text`, `send_file`, `send_voice`, `edit_text`, `delete_messages`, `answer_callback_query`
  - Чаты: `get_chat_info`, `get_chat_admins`, `get_chat_members`, `get_chat_blocked_users`, `get_chat_pending_users`, `chat_block_user`, `chat_unblock_user`, `chat_resolve_pending`, `set_chat_title`, `set_chat_about`, `set_chat_rules`, `pin_message`, `unpin_message`, `delete_chat_members`, `add_chat_members`, `create_chat`, `send_actions`
  - Файлы: `get_file_info`
  - Прочее: `self_get`
- Полная типизация с `py.typed`
- Примеры: `receive_message.py`, `send_message_to_user.py`, `send_to_channel.py`
