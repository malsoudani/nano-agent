import datetime
from typing import NewType

from pydantic import EmailStr

from backend.common.base_domains import BaseDomain
from backend.common.exceptions import InternalException
from backend.common.integrations.pandadoc.constants import SESSION_URL
from backend.common.nanoid import NanoIdType

PandaDocIdType = NewType("PandaDocIdType", str)


class PandaDocDocumentBlueprintDomain(BaseDomain):
    pass


class PandaDocTemplateDomain(BaseDomain):
    id: NanoIdType
    pd_id: PandaDocIdType
    slugs: list[str]
    name: str
    pd_lookup_tags: list[str]

    @classmethod
    def from_model(cls, model):
        return cls(
            id=model.id,
            pd_id=model.pd_id,
            slugs=model.slugs,
            name=model.name,
            pd_lookup_tags=model.pd_lookup_tags,
        )


class PandaDocDocumentDomain(BaseDomain):
    id: NanoIdType
    name: str
    pd_id: PandaDocIdType
    blueprint_id: NanoIdType

    @classmethod
    def from_model(cls, model):
        return cls(
            id=model.id,
            pd_id=model.pd_id,
            name=model.name,
            blueprint_id=model.blueprint_id,
        )


class PandaDocRecipientDomain(BaseDomain):
    id: NanoIdType
    first_name: str
    last_name: str
    email: EmailStr
    document_id: NanoIdType
    is_signer: bool

    @classmethod
    def from_model(cls, model):
        return cls(
            first_name=model.first_name,
            last_name=model.last_name,
            email=model.email,
            id=model.id,
            document_id=model.document_id,
            is_signer=model.is_signer,
        )


class PandaDocRecipientDocumentLinkDomain(BaseDomain):
    id: NanoIdType
    recipient_id: NanoIdType
    pd_id: PandaDocIdType
    expires_at: datetime.datetime
    is_manually_expired: bool = False

    @property
    def is_expired(self) -> bool:
        if self.is_manually_expired:
            return True
        return self.expires_at.replace(tzinfo=None) < datetime.datetime.now().replace(
            tzinfo=None
        )

    class Expired(InternalException):
        pass

    @property
    def url(self) -> str:
        if self.is_expired:
            raise PandaDocRecipientDocumentLinkDomain.Expired(
                "the link is expired and does not work anymore, please generate a different link"
            )

        return SESSION_URL.format(session_id=self.pd_id)

    @classmethod
    def from_model(cls, model):
        return cls(
            id=model.id,
            is_manually_expired=model.is_manually_expired,
            pd_id=model.pd_id,
            recipient_id=model.recipient_id,
            expires_at=model.expires_at,
        )
