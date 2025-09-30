from typing import Protocol

from backend.common.nanoid import NanoIdType


class IIDable(Protocol):
    id: NanoIdType


class IEmailable(Protocol):
    email: str


class IOptionallyIDable(Protocol):
    id: NanoIdType | None = None


class IPersonNameable(Protocol):
    first_name: str
    last_name: str


class IFullNameable(Protocol):
    @property
    def full_name(self) -> str:
        pass


class INameable(Protocol):
    name: str


class IJSONfiable(Protocol):
    def to_json(self) -> dict:
        pass


class IOrganizationIDable(Protocol):
    organization_id: NanoIdType
