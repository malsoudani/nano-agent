from django.urls import path

from nano_agent_service.views import InvokeView

urlpatterns = [
    path("invoke", InvokeView.as_view(), name="invoke"),
]
