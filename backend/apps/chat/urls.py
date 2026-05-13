"""Chat app URL configuration."""

from django.urls import path
from apps.chat.views import ChatView, ChatStreamView, ChatHistoryView

urlpatterns = [
    path("", ChatView.as_view(), name="chat"),
    path("stream/", ChatStreamView.as_view(), name="chat-stream"),
    path("history/<str:doc_id>/", ChatHistoryView.as_view(), name="chat-history"),
]
