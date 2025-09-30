from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy

from backend.common.identity.managers import UserManager
from backend.common.impersonate.domains import UserFilterSpecs
from backend.common.models import BaseModel


class User(AbstractUser, BaseModel):
    objects = UserManager()
    username = None
    email = models.EmailField(gettext_lazy("email address"), unique=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    last_login = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.email

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    @classmethod
    def filter_based_on_spec(cls, filter_spec: UserFilterSpecs):
        queryset = cls.objects

        if filter_spec.search_term:
            queryset = queryset.filter(
                models.Q(email__icontains=filter_spec.search_term)
            )

        if filter_spec.is_active is not None:
            queryset = queryset.filter(is_active=filter_spec.is_active)

        if filter_spec.is_staff is not None:
            queryset = queryset.filter(is_staff=filter_spec.is_staff)

        if filter_spec.is_superuser is not None:
            queryset = queryset.filter(is_superuser=filter_spec.is_superuser)

        queryset = queryset.order_by(
            models.F("email").desc(nulls_last=True),
        )

        return queryset
