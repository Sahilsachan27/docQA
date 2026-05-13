"""Tests for document views."""

import json
import pytest
from unittest.mock import patch, MagicMock, PropertyMock
from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from io import BytesIO


@pytest.fixture
def api_client():
    client = APIClient()
    user = User.objects.create_user(username="testuser", password="testpass123")
    client.force_authenticate(user=user)
    return client, user


@pytest.fixture
def mock_db():
    with patch("apps.documents.views.db") as mock:
        yield mock


@pytest.mark.django_db
class TestFileUploadView:
    @patch("apps.documents.views.db")
    def test_upload_pdf(self, mock_db, api_client, tmp_path):
        client, user = api_client
        mock_db.documents.insert_one.return_value = MagicMock()
        mock_db.documents.find_one.return_value = {
            "_id": "test123",
            "filename": "test.pdf",
            "file_type": "pdf",
            "status": "ready",
        }

        pdf_content = b"%PDF-1.4 test content"
        file_data = BytesIO(pdf_content)
        file_data.name = "test.pdf"

        with patch("apps.documents.views.FileUploadView._process_file"):
            response = client.post(
                "/api/documents/upload/",
                {"file": file_data},
                format="multipart",
            )
            assert response.status_code == 201
            assert response.data["filename"] == "test.pdf"

    def test_upload_unsupported_type(self, api_client):
        client, user = api_client
        file_data = BytesIO(b"text content")
        file_data.name = "test.txt"

        response = client.post(
            "/api/documents/upload/",
            {"file": file_data},
            format="multipart",
        )
        assert response.status_code == 400

    def test_upload_no_file(self, api_client):
        client, user = api_client
        response = client.post("/api/documents/upload/", {}, format="multipart")
        assert response.status_code == 400


@pytest.mark.django_db
class TestFileListView:
    @patch("apps.documents.views.db")
    def test_list_documents(self, mock_db, api_client):
        client, user = api_client
        mock_cursor = MagicMock()
        mock_cursor.sort.return_value = [
            {"_id": "doc1", "filename": "test.pdf", "file_type": "pdf", "status": "ready"},
            {"_id": "doc2", "filename": "audio.mp3", "file_type": "audio", "status": "ready"},
        ]
        mock_db.documents.find.return_value = mock_cursor

        response = client.get("/api/documents/")
        assert response.status_code == 200
        assert len(response.data) == 2

    @patch("apps.documents.views.db")
    def test_list_empty(self, mock_db, api_client):
        client, user = api_client
        mock_cursor = MagicMock()
        mock_cursor.sort.return_value = []
        mock_db.documents.find.return_value = mock_cursor

        response = client.get("/api/documents/")
        assert response.status_code == 200
        assert response.data == []


@pytest.mark.django_db
class TestFileDetailView:
    @patch("apps.documents.views.db")
    def test_get_detail(self, mock_db, api_client):
        client, user = api_client
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "filename": "test.pdf",
            "file_type": "pdf",
            "status": "ready",
        }

        response = client.get("/api/documents/doc1/")
        assert response.status_code == 200
        assert response.data["id"] == "doc1"

    @patch("apps.documents.views.db")
    def test_get_not_found(self, mock_db, api_client):
        client, user = api_client
        mock_db.documents.find_one.return_value = None

        response = client.get("/api/documents/nonexistent/")
        assert response.status_code == 404

    @patch("apps.documents.views.db")
    def test_delete_document(self, mock_db, api_client):
        client, user = api_client
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "file_path": "/fake/path.pdf",
        }

        with patch("os.path.exists", return_value=False), \
             patch("apps.documents.services.vector_store.delete_index"):
            response = client.delete("/api/documents/doc1/")
            assert response.status_code == 204


@pytest.mark.django_db
class TestTimestampView:
    @patch("apps.documents.views.db")
    def test_get_timestamps(self, mock_db, api_client):
        client, user = api_client
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "file_type": "audio",
            "segments": [{"start": 0, "end": 5, "text": "Hello"}],
            "topics": [{"start": 0, "end": 5, "text": "Hello"}],
        }

        response = client.get("/api/documents/doc1/timestamps/")
        assert response.status_code == 200
        assert len(response.data["segments"]) == 1

    @patch("apps.documents.views.db")
    def test_timestamps_pdf_error(self, mock_db, api_client):
        client, user = api_client
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "file_type": "pdf",
        }

        response = client.get("/api/documents/doc1/timestamps/")
        assert response.status_code == 400
