import hashlib
import hmac

from rest_framework import status
from rest_framework.response import Response

from backend.common.integrations.pandadoc.service import PandaDocService
from backend.common.views import PublicAPIView
from backend.core.document.service import DocumentService
from backend.settings import (
    PANDADOC_DOCUMENT_COMPLETED_KEY,
    PANDADOC_DOCUMENT_STATE_UPDATED_KEY,
)


# should move to events domain at some point
class UpdatePandaDocDocumentStatus(PublicAPIView):
    def post(self, request):
        try:
            signature = request.query_params["signature"]
            body = request.body
            svc = PandaDocService.factory()

            shared_key = PANDADOC_DOCUMENT_STATE_UPDATED_KEY
            actual_signature = hmac.new(
                bytes(shared_key, "utf-8"),
                body,
                digestmod=hashlib.sha256,
            ).hexdigest()

            validated = signature == actual_signature

            data = request.data[0]
            if validated and data["event"] == "document_state_changed":
                svc.update_document_status(
                    document_pd_id=data["data"]["id"],
                    pd_status=data["data"]["status"],
                )
        except Exception:
            # we need this webhook to be succesfully idempotent
            pass

        return Response(status=status.HTTP_200_OK)


class MarkPandaDocDocumentCompleted(PublicAPIView):
    def post(self, request):
        try:
            signature = request.query_params["signature"]
            body = request.body
            pd_svc = PandaDocService.factory()
            document_svc = DocumentService.factory()

            shared_key = PANDADOC_DOCUMENT_COMPLETED_KEY
            actual_signature = hmac.new(
                bytes(shared_key, "utf-8"), body, digestmod=hashlib.sha256
            ).hexdigest()

            validated = signature == actual_signature

            data = request.data[0]
            if validated and data["event"] == "recipient_completed":
                pd_svc.update_document_status(
                    document_pd_id=data["data"]["id"],
                    pd_status=data["data"]["status"],
                    completer=document_svc,
                )
        except Exception:
            # we need this webhook to be succesfully idempotent
            pass

        return Response(status=status.HTTP_200_OK)
