import logging

from django.core.paginator import Paginator

from backend.common.exceptions import InternalException
from backend.common.identity.domains import IdentityDomain, UsersDomain
from backend.common.identity.models import User
from backend.common.impersonate.domains import UserFilterSpecs
from backend.common.nanoid import NanoId, NanoIdType
from backend.common.pagination.domains import ItemsPageDomain, PaginationSpecs

logger = logging.getLogger(__name__)


class IdentityAlreadyExists(InternalException): ...


class IdentityPhoneAlreadyExists(InternalException): ...


class IdentityEmailAlreadyExists(InternalException): ...


class IdentityService:
    @classmethod
    def factory(cls) -> "IdentityService":
        return cls()

    def bulk_create(self, users: list[IdentityDomain]):
        users = [
            User(
                id=user.id,
                phone=user.phone if user.phone else None,
                email=user.email,
                is_active=user.is_active,
            )
            for user in users
        ]

        User.objects.bulk_create(users, ignore_conflicts=True)

    def bulk_update(self, users: list[IdentityDomain]):
        users = [
            User(
                id=user.id,
                phone=user.phone if user.phone else None,
                email=user.email,
                is_active=user.is_active,
            )
            for user in users
        ]

        User.objects.bulk_update(
            users, fields=["first_name", "last_name", "email", "is_active"]
        )

    def create(self, user: IdentityDomain) -> IdentityDomain:
        # Validate integrity
        # phone_exists = User.objects.filter(phone=user.phone).exists()
        email_exists = User.objects.filter(email__iexact=user.email.strip()).exists()
        # if phone_exists and email_exists:
        #     raise IdentityAlreadyExists(f'Phone: {user.phone} Email: {user.email} already exist')

        # elif phone_exists:
        #     raise IdentityPhoneAlreadyExists(f'Phone: {user.email} already exists')

        if email_exists:
            raise IdentityEmailAlreadyExists(f"Email: {user.email} already exists")

        # Create user
        user_obj = User.objects.create(
            is_active=user.is_active,
            id=user.id if user.id else NanoId.gen(),
            phone=user.phone if user.phone else None,
            email=user.email.strip(),
        )

        # # Emit event
        # user_payload = UserEventPayload.from_model(user_obj)
        # UserRegistered.new(payload=user_payload).emit()

        return self.get_by_id(user_obj.id)

    def update(self, user: IdentityDomain) -> IdentityDomain:
        # Update user
        User.objects.filter(id=user.id).update(
            phone=user.phone if user.phone else None,
            email=user.email,
        )

        return self.get_by_id(user.id)

    def get_by_id(self, user_id: NanoIdType) -> IdentityDomain:
        user = User.objects.get(id=user_id)
        return IdentityDomain.from_model(user)

    def get_by_email(self, email: str) -> IdentityDomain:
        user = User.objects.get(email__iexact=email.strip())
        return IdentityDomain.from_model(user)

    def get_by_phone(self, phone: str) -> IdentityDomain:
        user = User.objects.get(phone=phone)
        return IdentityDomain.from_model(user)

    def make_user_active(self, user_id: NanoIdType) -> IdentityDomain:
        User.objects.filter(id=user_id).update(is_active=True)
        return self.get_by_id(user_id=user_id)

    def list_by_ids(self, user_ids: list[NanoIdType]) -> list[IdentityDomain]:
        users = User.objects.filter(id__in=user_ids)
        return [IdentityDomain.from_model(user) for user in users]

    def list_by_emails(self, emails: list[str]) -> list[IdentityDomain]:
        users = User.objects.filter(email__in=emails)
        return [IdentityDomain.from_model(user) for user in users]

    def list_users(
        self,
        page_specs: PaginationSpecs,
        filter_specs: UserFilterSpecs,
    ) -> ItemsPageDomain[UsersDomain]:
        filtered_queryset = User.filter_based_on_spec(filter_specs)
        paginated = Paginator(filtered_queryset, page_specs.per_page)
        return ItemsPageDomain[UsersDomain](
            items=[
                UsersDomain.from_model(obj)
                for obj in paginated.page(page_specs.curr_page).object_list
            ],
            total=paginated.count,
            page_count=paginated.num_pages,
            per_page=page_specs.per_page,
            page_index=page_specs.curr_page,
        )
