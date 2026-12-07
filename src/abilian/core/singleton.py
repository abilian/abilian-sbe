# Copyright (c) 2012-2024, Abilian SAS

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy.types import String, TypeDecorator

if TYPE_CHECKING:
    from sqlalchemy.engine.interfaces import Dialect


class ValueSingletonMeta(type):
    __instances__: dict[str, Any]

    def __new__(
        mcs: type[ValueSingletonMeta],
        name: str,
        bases: tuple[type],
        dct: dict[str, Any],
    ) -> ValueSingletonMeta:
        dct["__instances__"] = {}
        dct.setdefault("__slots__", ())
        new_type = type.__new__(mcs, name, bases, dct)
        return new_type

    def __call__(cls, value: Any, *args, **kwargs) -> Any:
        if isinstance(value, cls):
            return value

        # Looked up by the name the instance will have: "Admin" is "admin".
        key = normalize_name(value)
        if key not in cls.__instances__:
            cls.__instances__[key] = super().__call__(value, *args, **kwargs)
        return cls.__instances__[key]


def normalize_name(value: Any) -> str:
    return str(value).strip().lower()


class UniqueName(metaclass=ValueSingletonMeta):
    """Base class to create singletons from strings.

    A subclass of :class:`UniqueName` defines a namespace.
    """

    __slots__ = ("__name", "_hash")

    def __init__(self, name: str) -> None:
        self.__name = normalize_name(name)
        self._hash = hash(self.__name)

    @property
    def name(self) -> str:
        return self.__name

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.name!r})"

    def __str__(self) -> str:
        return self.name

    def __eq__(self, other: object) -> bool:
        if isinstance(other, self.__class__):
            return self._hash == other._hash
        return self.__name == str(other)

    def __hash__(self) -> int:
        return self._hash


class UniqueNameType(TypeDecorator):
    """Sqlalchemy type that stores a subclass of :class:`UniqueName`

    Usage::
    class MySingleton(UniqueName):
        pass

    class MySingletonType(UniqueNameType):
        Type = MySingleton
    """

    impl = String
    cache_ok = True  # allow caching
    Type: type
    default_max_length = 100

    def __init__(self, *args, **kwargs) -> None:
        assert self.Type is not None
        kwargs.setdefault("length", self.default_max_length)
        super().__init__(*args, **kwargs)

    def process_bind_param(self, value: Any, dialect: Dialect) -> str | None:
        if value is not None:
            value = str(value)
        return value

    def process_result_value(self, value: str | None, dialect: Dialect) -> Any:
        if value is not None:
            value = self.Type(value)
        return value
