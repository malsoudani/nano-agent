from django.contrib import admin

from backend.common.impersonate.models import Impersonation
from backend.common.impersonate.service import ImpersonateService


@admin.action(description="End impersonation session")
def end_impersonation(modeladmin, request, queryset):
    impersonation_service = ImpersonateService.factory()

    for impersonation in queryset.all():
        if not impersonation.session_ended_at:
            impersonation_service.end_user_impersonation(
                impersonator=impersonation.impersonator
            )


class ImpersonationAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    list_display = (
        "impersonator",
        "impersonating",
        "session_started_at",
        "session_ended_at",
        "duration",
        "reason",
    )

    def duration(self, obj):
        if obj.session_ended_at:
            return obj.session_ended_at - obj.session_started_at

    actions = [end_impersonation]
    ordering = ["-session_started_at"]
    search_fields = ["impersonator__email", "impersonating__email"]


admin.site.register(Impersonation, ImpersonationAdmin)
