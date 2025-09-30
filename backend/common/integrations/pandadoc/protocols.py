from typing import Protocol

from backend.common.integrations.pandadoc.domains import PandaDocIdType
from backend.common.nanoid import NanoIdType
from backend.common.protocols import IEmailable, IPersonNameable


class IPandaDocCreateContactForm(
    IEmailable,
    IPersonNameable,
    Protocol,
):
    pass


class IPandaDocIDable(
    Protocol,
):
    pd_id: PandaDocIdType


class ILocalDocumentIDable(
    Protocol,
):
    document_id: NanoIdType


class IPandaDocDocumentIDable(
    Protocol,
):
    pd_document_id: PandaDocIdType


class ICreateDocumentRecipientForm(
    IEmailable,
    IPersonNameable,
    ILocalDocumentIDable,
    Protocol,
):
    is_signer: bool


class IAddRecipientToDocumentParams(
    ICreateDocumentRecipientForm,
    Protocol,
):
    pass


class IDocumentCompleter(
    Protocol,
):
    def on_document_complete(self, source_file_id: NanoIdType):
        pass
