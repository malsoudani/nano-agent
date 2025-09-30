from enum import IntEnum, StrEnum
from typing import Self

from backend.common.nanoid import NanoId
from pydantic import BaseModel, ConfigDict


class BaseDomain(BaseModel):
    def to_dict(self):
        return self.model_dump()

    @classmethod
    def from_dict(cls, data) -> Self:
        return cls(**data)

    @classmethod
    def new(cls, **kwargs):
        if "id" not in kwargs:
            kwargs["id"] = NanoId.gen()

        return cls(**kwargs)

    model_config = ConfigDict(from_attributes=True, extra="allow", use_enum_values=True)


class Choice(IntEnum):
    @classmethod
    def choices(cls):
        return [(item.value, item.name) for item in cls]

    @classmethod
    def values(cls):
        return [item.value for item in cls]


class StrChoice(StrEnum):
    @classmethod
    def choices(cls):
        return [(item.value, item.name) for item in cls]

    @classmethod
    def values(cls):
        return [item.value for item in cls]
