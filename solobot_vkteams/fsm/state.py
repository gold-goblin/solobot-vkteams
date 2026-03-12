from __future__ import annotations


class StatesGroupMeta(type):
    def __new__(mcs, name: str, bases: tuple, namespace: dict):
        cls = super().__new__(mcs, name, bases, namespace)
        for attr_name, attr_value in namespace.items():
            if isinstance(attr_value, State):
                attr_value._name = f"{name}:{attr_name}"
                attr_value._group = cls
        return cls


class State:
    def __init__(self) -> None:
        self._name: str | None = None
        self._group: type | None = None

    @property
    def state(self) -> str | None:
        return self._name

    def __eq__(self, other: object) -> bool:
        if isinstance(other, State):
            return self._name == other._name
        if isinstance(other, str):
            return self._name == other
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._name)

    def __repr__(self) -> str:
        return f"State('{self._name}')"


class StatesGroup(metaclass=StatesGroupMeta):
    pass
