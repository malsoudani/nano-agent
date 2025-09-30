from pandadoc_client.model.document_create_request_recipients import (
    DocumentCreateRequestRecipients,
)
from pydantic import BaseModel, EmailStr


class CreateNewDocumentRecipientParams(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    is_signer: bool

    def to_pd_document_create_recipient(self) -> DocumentCreateRequestRecipients:
        recipient = DocumentCreateRequestRecipients(
            email=self.email,
            first_name=self.first_name,
            last_name=self.last_name,
            role="Signer" if self.is_signer else None,
        )
        return recipient
