from django.contrib.postgres import fields
from django.db import models

from backend.common.integrations.pandadoc.constants import PandaDocDocumentStatusType
from backend.common.models import BaseModel


class PandaDocDocumentBlueprint(BaseModel):
    pass


class PandaDocTemplate(PandaDocDocumentBlueprint):
    pd_id = models.CharField(max_length=500)
    name = models.CharField(max_length=500)
    # a friendly way for cap markets to designate which
    # document is the document to pick up from pandadoc
    pd_lookup_tags = fields.ArrayField(
        models.CharField(),
        default=list,
    )

    # Just in case we need to decouple our internal lookup from pandadoc
    slugs = fields.ArrayField(
        models.CharField(),
        default=list,
    )


class PandaDocDocument(BaseModel):
    name = models.CharField(max_length=500, null=True)
    pd_id = models.CharField(max_length=500)
    link = models.CharField(max_length=500, null=True)
    pd_metadata = fields.HStoreField(null=True)
    blueprint = models.ForeignKey(
        PandaDocDocumentBlueprint, related_name="copies", on_delete=models.PROTECT
    )


class PandaDocDocumentStatus(BaseModel):
    document = models.ForeignKey(
        PandaDocDocument, related_name="statuses", on_delete=models.CASCADE
    )
    type = models.IntegerField(choices=PandaDocDocumentStatusType.choices())


class PandaDocDocumentRecipient(BaseModel):
    document = models.ForeignKey(
        PandaDocDocument, related_name="recipients", on_delete=models.CASCADE
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.CharField(max_length=500)
    is_signer = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["document", "email"], name="unique_document_for_email"
            ),
            models.UniqueConstraint(
                fields=["document"],
                condition=models.Q(is_signer=True),
                name="one_signer_per_document",
            ),
        ]


class PandaDocRecipientDocumentAccessLink(BaseModel):
    # this is the document session id from panda doc, treat this id as a temporary id
    # for a public copy of the document from the perspective of the specified recipient
    # this is useful when embedding the document in the UI iframe for the recipient
    pd_id = models.CharField(max_length=500)
    recipient = models.ForeignKey(
        PandaDocDocumentRecipient, related_name="access_links", on_delete=models.CASCADE
    )
    is_manually_expired = models.BooleanField(default=False)
    expires_at = models.DateTimeField()
