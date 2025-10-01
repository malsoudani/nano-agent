from django.urls import path

from sentinel_service.views import CheckView

urlpatterns = [
    path("check", CheckView.as_view(), name="check"),
]
