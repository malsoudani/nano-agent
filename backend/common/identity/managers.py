from django.contrib.auth.models import BaseUserManager
from django.db import models

from backend.core.user.models import UserProfile


class UserQuerySet(models.QuerySet):
    def for_ids(self, ids):
        return self.filter(id__in=ids)


class UserManager(BaseUserManager):
    def create_superuser(self, first_name, last_name, email, password, **other_fields):
        other_fields.setdefault("is_staff", True)
        other_fields.setdefault("is_superuser", True)
        other_fields.setdefault("is_active", True)

        if other_fields.get("is_staff") is not True:
            raise ValueError("Superuser must be assigned to is_staff=True")

        if other_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must be assigned to is_superuser=True")

        user = self.create_user(email, password, **other_fields)
        user.set_password(password)
        user.save()

        UserProfile.objects.create(
            user_id=user.id,
            first_name=first_name,
            last_name=last_name,
            legal_first_name=first_name,
            legal_last_name=last_name,
        )

        return user

    def create_user(self, email, password, **other_fields):
        if not email:
            raise ValueError("Email address is required!")

        email = self.normalize_email(email)
        user = self.model(email=email, password=password, **other_fields)

        if password is None:
            user.set_unusable_password()

        user.save()

        return user
