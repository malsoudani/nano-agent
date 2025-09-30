from backend.common.base_domains import Choice, StrChoice


# beware these can only be so long as pandadoc
# won't allow long strings (its less long than you think)
class TemplateLookupTagType(StrChoice):
    PlatformNDA = "platform-nda"
    TenderLetter = "tender-letter"
    TransactionDocument = "transaction-document"


class PandaDocDocumentStatusType(Choice):
    # The document has just been created or uploaded. It is in
    # processing and will be in `document.draft` state momentarily.
    Uploaded = 1

    # The document is in a draft state. All aspects of the
    # document can be edited in this state. Our API does not
    # support edits after the document has been created, but
    # it can still be edited manually on https://app.pandadoc.com
    Draft = 2

    # The document has been "sealed" and optionally sent.
    # No further document edits can occur except for document
    # recipient(s) filling out or signing the document.
    Sent = 3

    # Document recipient(s) have viewed the sent document.
    Viewed = 4

    # The document has an automatic approval
    # workflow and has not yet been approved.
    WaitingApproval = 5

    # The document has an automatic approval workflow and was rejected.
    Rejected = 6

    # The document has an automatic approval workflow and was approved.
    Approved = 7

    # The document has a Stripe payment option and is awaiting payment.
    WaitingPay = 8

    # The document has a Stripe payment option and was paid.
    Paid = 9

    # The document has been completed by all recipients.
    Completed = 10

    # The document expired and is no longer available for completion or signature.
    Voided = 11

    # The document was manually marked as "Declined"
    Declined = 12

    ExternalReview = 13


DOCUMENT_STATUS_MAP = {
    "document.uploaded": PandaDocDocumentStatusType.Uploaded,
    "document.draft": PandaDocDocumentStatusType.Draft,
    "document.sent": PandaDocDocumentStatusType.Sent,
    "document.viewed": PandaDocDocumentStatusType.Viewed,
    "document.waiting_approval": PandaDocDocumentStatusType.WaitingApproval,
    "document.rejected": PandaDocDocumentStatusType.Rejected,
    "document.approved": PandaDocDocumentStatusType.Approved,
    "document.waiting_pay": PandaDocDocumentStatusType.WaitingPay,
    "document.paid": PandaDocDocumentStatusType.Paid,
    "document.completed": PandaDocDocumentStatusType.Completed,
    "document.voided": PandaDocDocumentStatusType.Voided,
    "document.declined": PandaDocDocumentStatusType.Declined,
    "document.external_review": PandaDocDocumentStatusType.ExternalReview,
}

SESSION_URL = "https://app.pandadoc.com/s/{session_id}"

PANDADOC_LINK_LIFETIME_SECONDS = 3600.00
