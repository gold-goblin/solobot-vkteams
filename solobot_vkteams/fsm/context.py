from __future__ import annotations

from typing import Any

from .state import State
from .storage import BaseStorage


class FSMContext:
    def __init__(self, storage: BaseStorage, key: str):
        self._storage = storage
        self._key = key

    async def get_state(self) -> str | None:
        return await self._storage.get_state(self._key)

    async def set_state(self, state: State | str | None) -> None:
        if isinstance(state, State):
            state = state.state
        await self._storage.set_state(self._key, state)

    async def get_data(self) -> dict[str, Any]:
        return await self._storage.get_data(self._key)

    async def set_data(self, data: dict[str, Any]) -> None:
        await self._storage.set_data(self._key, data)

    async def update_data(self, **kwargs: Any) -> dict[str, Any]:
        data = await self.get_data()
        data.update(kwargs)
        await self.set_data(data)
        return data

    async def clear(self) -> None:
        await self.set_state(None)
        await self.set_data({})
