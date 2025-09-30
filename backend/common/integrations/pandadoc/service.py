import pandadoc_client
import requests
from pandadoc_client.api import contacts_api, documents_api, templates_api
from pandadoc_client.model.document_create_link_request import DocumentCreateLinkRequest
from pandadoc_client.model.document_create_request import DocumentCreateRequest
from pandadoc_client.model.document_send_request import DocumentSendRequest
from pydantic import BaseModel, EmailStr

from backend.common.exceptions import InternalException
from backend.common.integrations.pandadoc.constants import (
    DOCUMENT_STATUS_MAP,
    PANDADOC_LINK_LIFETIME_SECONDS,
    PandaDocDocumentStatusType,
)
from backend.common.integrations.pandadoc.domains import (
    PandaDocDocumentDomain,
    PandaDocIdType,
    PandaDocRecipientDocumentLinkDomain,
    PandaDocRecipientDomain,
    PandaDocTemplateDomain,
)
from backend.common.integrations.pandadoc.models import (
    PandaDocDocument,
    PandaDocDocumentRecipient,
    PandaDocDocumentStatus,
    PandaDocRecipientDocumentAccessLink,
    PandaDocTemplate,
)
from backend.common.integrations.pandadoc.params import CreateNewDocumentRecipientParams
from backend.common.integrations.pandadoc.protocols import (
    IAddRecipientToDocumentParams,
    ICreateDocumentRecipientForm,
    IDocumentCompleter,
    IPandaDocCreateContactForm,
)
from backend.common.nanoid import NanoIdType
from backend.settings import PANDADOC_API_KEY

request_headers = {
    "accept": "application/json",
    "Content-Type": "application/json",
    "Authorization": f"API-Key {PANDADOC_API_KEY}",
}


class DoesNotExistOnPandaDoc(InternalException): ...


class InvalidResult(Exception):
    pass


class EmptyResult(InvalidResult):
    pass


class PandaDocService:
    def __init__(self):
        self.templates_client = self._templates_api()
        self.documents_client = self._documents_api()
        # self.recipients_client = self._recipients_api()
        self.contacts_client = self._contacts_api()

    @classmethod
    def _get_client(cls) -> pandadoc_client.ApiClient:
        cfg = pandadoc_client.Configuration(
            host="https://api.pandadoc.com",
            api_key={"apiKey": f"API-Key {PANDADOC_API_KEY}"},
        )

        # Enter a context with an instance of the API client
        return pandadoc_client.ApiClient(cfg)

    @classmethod
    def factory(cls) -> "PandaDocService":
        return cls()

    @classmethod
    def _templates_api(cls):
        return templates_api.TemplatesApi(cls._get_client())

    @classmethod
    def _documents_api(cls):
        return documents_api.DocumentsApi(cls._get_client())

    @classmethod
    def _contacts_api(cls):
        return contacts_api.ContactsApi(cls._get_client())

    # @classmethod
    # def _recipients_api(cls):
    #     return document_recipients_api.DocumentRecipientsApi(cls._get_client())

    def get_template_by_lookup_tags(
        self, lookup_tags: list[str]
    ) -> PandaDocTemplateDomain:
        try:
            local_template = PandaDocTemplate.objects.get(pd_lookup_tags=lookup_tags)
        except PandaDocTemplate.DoesNotExist:
            # fetch from pandadoc
            resp = self.templates_client.list_templates(tag=lookup_tags)

            if not resp.results:
                raise EmptyResult(
                    "No templates matched the lookup tags provided locally or on pandadoc"
                )

            # the first return value is gonna be assumed to be the right template
            pd_template = resp.results[0]

            created = PandaDocTemplate.objects.create(
                pd_id=PandaDocIdType(pd_template.id),
                pd_lookup_tags=lookup_tags,
                name=pd_template.name,
            )

            return PandaDocTemplateDomain.from_model(created)
        else:
            return PandaDocTemplateDomain.from_model(local_template)

    def _create_local_document_recipient(self, params: ICreateDocumentRecipientForm):
        PandaDocDocumentRecipient.objects.create(
            is_signer=params.is_signer,
            document_id=params.document_id,
            first_name=params.first_name,
            last_name=params.last_name,
            email=params.email,
        )

    def add_recipient_to_document(self, recipient: IAddRecipientToDocumentParams):
        # we are gonna do as many local processes as we can upfront so
        # that if it fails, we wouldn't make the call to pandadoc because
        # those changes won't be atomic, but the local ones are

        add_as_signer = recipient.is_signer

        # always start off as a non-signer
        recipient.is_signer = False

        local_doc = self.get_cached_document_by_id(id=recipient.document_id)

        self._create_local_document_recipient(params=recipient)

        pd_contact_id = self._get_or_create_contact_from_pandadoc(form=recipient)

        self.__pandadoc_add_recipient_to_document(
            pd_recipient_contact_id=pd_contact_id,
            pd_document_id=local_doc.pd_id,
        )

        if add_as_signer:
            self.assign_document_signer(
                document_id=local_doc.id, new_signer_email=recipient.email
            )

    def _expire_all_access_links_for_recipient(self, recipient_id: NanoIdType):
        PandaDocRecipientDocumentAccessLink.objects.filter(
            recipient_id=recipient_id
        ).update(is_manually_expired=True)

    def assign_document_signer(self, document_id: NanoIdType, new_signer_email: str):
        local_doc = self.get_cached_document_by_id(id=document_id)

        new_signer = PandaDocDocumentRecipient.objects.get(
            document_id=document_id, email=new_signer_email
        )

        current_signer = PandaDocDocumentRecipient.objects.filter(
            document_id=document_id, is_signer=True
        ).get()

        # if the current signer is the same as the new signer, then we don't need to do anything
        if current_signer.email == new_signer.email:
            return

        # turn off the current signer
        current_signer.is_signer = False
        current_signer.save()

        self._expire_all_access_links_for_recipient(
            recipient_id=NanoIdType(current_signer.id)
        )

        # new signer gets the privilege
        new_signer.is_signer = True
        new_signer.save()

        # panda doc ops:

        # grab all the contact and the recipient ids from pandadoc
        new_signer_pd_contact_id = self._get_or_create_contact_from_pandadoc(
            form=PandaDocRecipientDomain.from_model(new_signer)
        )
        current_signer_pd_contact_id = self._get_or_create_contact_from_pandadoc(
            form=PandaDocRecipientDomain.from_model(current_signer)
        )
        current_signer_recipient_pd_id = self._get_local_recipient_pandadoc_id(
            recipient_id=NanoIdType(current_signer.id)
        )

        # reassign signer on pandadoc
        self._reassign_document_signer(
            pd_document_id=local_doc.pd_id,
            new_signer_pd_contact_id=new_signer_pd_contact_id,
            current_signer_pd_contact_id=current_signer_pd_contact_id,
            current_signer_pd_recipient_id=current_signer_recipient_pd_id,
        )

    def _get_local_recipient_pandadoc_id(
        self, recipient_id: NanoIdType
    ) -> PandaDocIdType:
        # important note: This is here so that we don't cache the recipient id, its important
        # that we don't rely on the recipient id and continue to use email + document id
        # because the logic done on the recipient by pandadoc is pretty gnarly and we will
        # most definitely fall out of sync

        local_recipient = self._get_cached_document_recipient_by_id(
            recipient_id=recipient_id
        )
        local_doc = self.get_cached_document_by_id(id=local_recipient.document_id)
        pd_recipients = self.__pandadoc_get_document_recipients(
            pd_document_id=local_doc.pd_id
        )

        pd_recipient = [
            recipient
            for recipient in pd_recipients
            if recipient["email"] == local_recipient.email
        ][0]

        return PandaDocIdType(pd_recipient["id"])

    def _update_cached_document_status(
        self, document_id: NanoIdType, new_type: PandaDocDocumentStatusType
    ) -> None:
        PandaDocDocumentStatus.objects.create(document_id=document_id, type=new_type)

    def seal_document(self, document_id: NanoIdType) -> None:
        local_doc = self.get_cached_document_by_id(id=document_id)

        self.documents_client.send_document(
            local_doc.pd_id,
            document_send_request=DocumentSendRequest(
                silent=True,
            ),
        )

    def _create_recipient_document_link(self, recipient_id: NanoIdType) -> str:
        recipient = PandaDocDocumentRecipient.objects.get(id=recipient_id)
        document_id = recipient.document.pd_id
        document_link = self.documents_client.create_document_link(
            id=document_id,
            document_create_link_request=DocumentCreateLinkRequest(
                recipient=recipient.email,
                lifetime=PANDADOC_LINK_LIFETIME_SECONDS,
            ),
        )

        session_id = document_link.id

        created = PandaDocRecipientDocumentAccessLink.objects.create(
            pd_id=session_id,
            recipient_id=recipient_id,
            expires_at=document_link.expires_at,
        )

        return PandaDocRecipientDocumentLinkDomain.from_model(created).url

    def _get_active_recipient_document_link(self, recipient_id: NanoIdType) -> str:
        try:
            link_model = PandaDocRecipientDocumentAccessLink.objects.filter(
                recipient_id=recipient_id
            ).last()
            if not link_model:
                raise PandaDocRecipientDocumentAccessLink.DoesNotExist

            return PandaDocRecipientDocumentLinkDomain.from_model(model=link_model).url
        except (
            PandaDocRecipientDocumentAccessLink.DoesNotExist,
            PandaDocRecipientDocumentLinkDomain.Expired,
        ):
            return self._create_recipient_document_link(recipient_id=recipient_id)

    def get_active_document_link_for_email(self, email: str, document_id: NanoIdType):
        recipient = self.get_cached_document_recipient_by_email(
            document_id=document_id, email=email
        )
        return self._get_active_recipient_document_link(recipient_id=recipient.id)

    def get_or_create_document(
        self,
        template_lookup_tags: list[str],
        document_tags: list[str],
        recipient: CreateNewDocumentRecipientParams,
    ) -> PandaDocDocumentDomain:
        template = self.get_template_by_lookup_tags(lookup_tags=template_lookup_tags)

        try:
            local_doc = (
                PandaDocDocumentRecipient.objects.prefetch_related("document")
                .prefetch_related("document__blueprint")
                .filter(
                    email=recipient.email,
                    document__blueprint__id=template.id,
                )
                .get()
                .document
            )

            return PandaDocDocumentDomain.from_model(local_doc)

        except (PandaDocDocumentRecipient.DoesNotExist, PandaDocDocument.DoesNotExist):

            resp = self.documents_client.create_document(
                document_create_request=DocumentCreateRequest(
                    template_uuid=template.pd_id,
                    recipients=[recipient.to_pd_document_create_recipient()],
                    tags=template_lookup_tags + document_tags,
                ),
            )

            model = PandaDocDocument.objects.create(
                name=resp.name,
                pd_id=resp.id,
                blueprint_id=template.id,
            )

            created = PandaDocDocumentDomain.from_model(model)

            self._update_cached_document_status(
                document_id=created.id,
                new_type=DOCUMENT_STATUS_MAP[resp.status.value],
            )

            # create the document recipient locally
            class NewDocRecipient(BaseModel):
                email: EmailStr = recipient.email
                first_name: str = recipient.first_name
                last_name: str = recipient.last_name
                document_id: NanoIdType = created.id
                is_signer: bool = True

            self._create_local_document_recipient(NewDocRecipient())

            return created

    def get_cached_document_by_id(self, id: NanoIdType):
        return PandaDocDocumentDomain.from_model(PandaDocDocument.objects.get(id=id))

    def get_cached_document_by_pd_id(self, pd_id: PandaDocIdType):
        return PandaDocDocumentDomain.from_model(
            PandaDocDocument.objects.get(pd_id=pd_id)
        )

    # it is preferred to keep the recipient domain as an internal nomenclature
    # within the pandadoc domain but if external access is necessary then this
    # method is the method that should be used by external domains to deal with
    # recipients and should treat email + document_id as the recipient identifier
    def get_cached_document_recipient_by_email(
        self, email: str, document_id: NanoIdType
    ):
        return PandaDocRecipientDomain.from_model(
            PandaDocDocumentRecipient.objects.get(
                email=email,
                document_id=document_id,
            )
        )

    def _get_cached_document_recipient_by_id(self, recipient_id: NanoIdType):
        return PandaDocRecipientDomain.from_model(
            PandaDocDocumentRecipient.objects.get(
                id=recipient_id,
            )
        )

    def update_document_status(
        self,
        document_pd_id: PandaDocIdType,
        pd_status: str,
        completer: IDocumentCompleter | None = None,
    ):
        doc = self.get_cached_document_by_pd_id(pd_id=document_pd_id)

        new_type = DOCUMENT_STATUS_MAP[pd_status]

        try:
            # current status type
            current_status = PandaDocDocumentStatus.objects.filter(
                document_id=doc.id
            ).last()

            current_type = current_status.type

            if (
                current_type == PandaDocDocumentStatusType.Uploaded
                and new_type == PandaDocDocumentStatusType.Draft
            ):
                self._update_cached_document_status(
                    document_id=doc.id, new_type=PandaDocDocumentStatusType.Draft
                )
                self.seal_document(document_id=doc.id)
                self._update_cached_document_status(
                    document_id=doc.id, new_type=PandaDocDocumentStatusType.Sent
                )
            elif new_type == PandaDocDocumentStatusType.Completed:
                self._update_cached_document_status(
                    document_id=doc.id, new_type=PandaDocDocumentStatusType.Completed
                )

                if completer:
                    completer.on_document_complete(source_file_id=doc.id)

        except PandaDocDocumentStatus.DoesNotExist:
            pass

    def _get_or_create_contact_from_pandadoc(self, form: IPandaDocCreateContactForm):
        try:
            return self.__pandadoc_get_contact_id_of_recipient(
                recipient_email=form.email
            )
        except DoesNotExistOnPandaDoc:
            return self.__pandadoc_create_contact(form=form)

    def _reassign_document_signer(
        self,
        pd_document_id: PandaDocIdType,
        current_signer_pd_recipient_id: PandaDocIdType,
        current_signer_pd_contact_id: PandaDocIdType,
        new_signer_pd_contact_id: PandaDocIdType,
    ):
        self.__pandadoc_reassign_recipient(
            pd_document_id=pd_document_id,
            pd_recipient_id=current_signer_pd_recipient_id,
            overtaking_contact_id=new_signer_pd_contact_id,
        )

        # when you reassign a recipient in pandadoc and that
        # recipient is a signer, it completely deletes the original
        # signer!!! so you have to manually add them again as cc's
        self.__pandadoc_add_recipient_to_document(
            pd_recipient_contact_id=current_signer_pd_contact_id,
            pd_document_id=pd_document_id,
        )

    # the recipient and contact apis are not well maintained on
    # the pandadoc side so we are needing the following
    # methods TODO: contribute to their library fixes in
    # the future or triage them to fix their stuff

    def __pandadoc_add_recipient_to_document(
        self,
        pd_recipient_contact_id: PandaDocIdType,
        pd_document_id: PandaDocIdType,
    ) -> PandaDocIdType:
        url = (
            f"https://api.pandadoc.com/public/v1/documents/{pd_document_id}/recipients/"
        )

        payload = {
            "kind": "contact",
            "id": pd_recipient_contact_id,
        }

        response = requests.post(url, json=payload, headers=request_headers)

        return response.json()["recipient_id"]

    def __pandadoc_get_contact_id_of_recipient(
        self, recipient_email: str
    ) -> PandaDocIdType:
        url = f"https://api.pandadoc.com/public/v1/contacts?email={recipient_email}"

        # unhandled response on purpose, because
        # we want to blow up when its not successful
        response = requests.get(url, headers=request_headers)
        results = response.json()["results"]

        if not results:
            raise DoesNotExistOnPandaDoc(message="contact does not exist on PandaDoc")

        return PandaDocIdType(results[0]["id"])

    def __pandadoc_create_contact(
        self, form: IPandaDocCreateContactForm
    ) -> PandaDocIdType:
        url = "https://api.pandadoc.com/public/v1/contacts/"

        payload = {
            "email": form.email,
            "first_name": form.first_name,
            "last_name": form.last_name,
        }

        response = requests.post(url, json=payload, headers=request_headers)

        return PandaDocIdType(response.json()["id"])

    def __pandadoc_reassign_recipient(
        self,
        pd_recipient_id: PandaDocIdType,
        pd_document_id: PandaDocIdType,
        overtaking_contact_id: PandaDocIdType,
    ) -> PandaDocIdType:

        url = f"https://api.pandadoc.com/public/v1/documents/{pd_document_id}/recipients/{pd_recipient_id}/reassign/"

        payload = {"kind": "contact", "id": overtaking_contact_id}

        response = requests.post(url, json=payload, headers=request_headers)

        return response.json()["recipient_id"]

    def __pandadoc_get_document_recipients(
        self,
        pd_document_id: PandaDocIdType,
    ) -> list[dict]:

        url = f"https://api.pandadoc.com/public/v1/documents/{pd_document_id}/details"

        response = requests.get(url, headers=request_headers)

        return response.json()["recipients"]
