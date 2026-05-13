"""Document app URL configuration."""

from django.urls import path
from apps.documents.views import (
    FileUploadView,
    FileListView,
    FileDetailView,
    FileSummaryView,
    TimestampView,
    MediaStreamView,
)

urlpatterns = [
    path("upload/", FileUploadView.as_view(), name="file-upload"),
    path("", FileListView.as_view(), name="file-list"),
    path("<str:doc_id>/", FileDetailView.as_view(), name="file-detail"),
    path("<str:doc_id>/summary/", FileSummaryView.as_view(), name="file-summary"),
    path("<str:doc_id>/timestamps/", TimestampView.as_view(), name="file-timestamps"),
    path("media/<str:filename>", MediaStreamView.as_view(), name="media-stream"),
]
