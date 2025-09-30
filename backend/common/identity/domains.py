from typing import Optional

from pydantic import EmailStr

from backend.common.base_domains import BaseDomain
from backend.common.identity.models import User
from backend.common.nanoid import NanoIdType


class IdentityDomain(BaseDomain):
    id: NanoIdType
    email: EmailStr
    phone: str | None = None
    is_active: bool | None = False
    is_staff: bool | None = False

    @classmethod
    def from_model(cls, model_instance: User) -> Optional["IdentityDomain"]:
        if not model_instance:
            return None

        return cls(
            id=NanoIdType(model_instance.id),
            email=model_instance.email,
            phone=model_instance.phone,
            is_active=model_instance.is_active,
            is_staff=model_instance.is_staff,
        )


class UsersDomain(BaseDomain):
    users: list[IdentityDomain]

    @classmethod
    def from_models(cls, model_instances: list[User]) -> "UsersDomain":
        return cls(users=[IdentityDomain.from_model(instance) for instance in model_instances])