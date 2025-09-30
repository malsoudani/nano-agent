from django.contrib import admin
from import_export.admin import ImportExportActionModelAdmin

from backend.common.authentication.service import AuthenticationService
from backend.common.identity.models import User


@admin.action(description="activate the selected users in Fenix")
def activate_user(modeladmin, request, queryset):
    auth_service = AuthenticationService.factory()
    for user in queryset.all():
        auth_service.activate_user(user_id=user.id)


class UserAdmin(ImportExportActionModelAdmin):
    list_display = ["email", "phone", "is_active"]
    ordering = ["email"]
    actions = [
        activate_user,
    ]

    search_fields = ["email", "phone"]


admin.site.register(User, UserAdmin)
