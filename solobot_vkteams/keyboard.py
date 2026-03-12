from __future__ import annotations

import json
from typing import Any


class InlineKeyboardButton:
    def __init__(
        self,
        text: str,
        callback_data: str | None = None,
        url: str | None = None,
        style: str = "primary",
    ):
        self.text = text
        self.callback_data = callback_data
        self.url = url
        self.style = style

    def to_dict(self) -> dict[str, str]:
        d: dict[str, str] = {"text": self.text}
        if self.callback_data is not None:
            d["callbackData"] = self.callback_data
        if self.url is not None:
            d["url"] = self.url
        if self.style:
            d["style"] = self.style
        return d


class InlineKeyboardMarkup:
    def __init__(self, buttons_in_row: int = 8):
        self.buttons_in_row = buttons_in_row
        self.keyboard: list[list[dict[str, str]]] = []

    def add(self, *buttons: InlineKeyboardButton) -> InlineKeyboardMarkup:
        row: list[dict[str, str]] = []
        for i, btn in enumerate(buttons, 1):
            row.append(btn.to_dict())
            if i % self.buttons_in_row == 0:
                self.keyboard.append(row)
                row = []
        if row:
            self.keyboard.append(row)
        return self

    def row(self, *buttons: InlineKeyboardButton) -> InlineKeyboardMarkup:
        self.keyboard.append([btn.to_dict() for btn in buttons])
        return self

    def to_json(self) -> str:
        return json.dumps(self.keyboard)
