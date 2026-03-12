from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseStorage(ABC):
    @abstractmethod
    async def get_state(self, key: str) -> str | None:
        ...

    @abstractmethod
    async def set_state(self, key: str, state: str | None) -> None:
        ...

    @abstractmethod
    async def get_data(self, key: str) -> dict[str, Any]:
        ...

    @abstractmethod
    async def set_data(self, key: str, data: dict[str, Any]) -> None:
        ...

    @abstractmethod
    async def close(self) -> None:
        ...


class MemoryStorage(BaseStorage):
    def __init__(self) -> None:
        self._states: dict[str, str | None] = {}
        self._data: dict[str, dict[str, Any]] = {}

    async def get_state(self, key: str) -> str | None:
        return self._states.get(key)

    async def set_state(self, key: str, state: str | None) -> None:
        if state is None:
            self._states.pop(key, None)
        else:
            self._states[key] = state

    async def get_data(self, key: str) -> dict[str, Any]:
        return self._data.get(key, {}).copy()

    async def set_data(self, key: str, data: dict[str, Any]) -> None:
        self._data[key] = data

    async def close(self) -> None:
        self._states.clear()
        self._data.clear()
