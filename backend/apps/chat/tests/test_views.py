"""Tests for chat views."""

import json
import pytest
from unittest.mock import patch, MagicMock
from django.contrib.auth.models import User
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    client = APIClient()
    user = User.objects.create_user(username="testuser", password="testpass123")
    client.force_authenticate(user=user)
    return client, user


@pytest.mark.django_db
class TestChatView:
    @patch("apps.chat.views.db")
    @patch("apps.chat.views.ask_question")
    def test_chat_success(self, mock_ask, mock_db, api_client):
        client, user = api_client
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "user_id": user.id,
            "status": "ready",
        }
        mock_ask.return_value = {
            "answer": "Test answer",
            "sources": [],
            "timestamps": [],
        }

        response = client.post(
            "/api/chat/",
            {"document_id": "doc1", "question": "What is this?"},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["answer"] == "Test answer"

    @patch("apps.chat.views.db")
    def test_chat_doc_not_found(self, mock_db, api_client):
        client, user = api_client
        mock_db.documents.find_one.return_value = None

        response = client.post(
            "/api/chat/",
            {"document_id": "nonexistent", "question": "query"},
            format="json",
        )
        assert response.status_code == 404

    @patch("apps.chat.views.db")
    def test_chat_doc_processing(self, mock_db, api_client):
        client, user = api_client
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "user_id": user.id,
            "status": "processing",
        }

        response = client.post(
            "/api/chat/",
            {"document_id": "doc1", "question": "query"},
            format="json",
        )
        assert response.status_code == 400

    def test_chat_missing_fields(self, api_client):
        client, user = api_client
        response = client.post("/api/chat/", {}, format="json")
        assert response.status_code == 400


@pytest.mark.django_db
class TestChatHistoryView:
    @patch("apps.chat.views.db")
    def test_get_history(self, mock_db, api_client):
        client, user = api_client
        mock_cursor = MagicMock()
        mock_cursor.sort.return_value = [
            {"_id": "h1", "question": "Q1", "answer": "A1", "document_id": "doc1"},
        ]
        mock_db.chat_history.find.return_value = mock_cursor

        response = client.get("/api/chat/history/doc1/")
        assert response.status_code == 200
        assert len(response.data) == 1

    @patch("apps.chat.views.db")
    def test_delete_history(self, mock_db, api_client):
        client, user = api_client
        response = client.delete("/api/chat/history/doc1/")
        assert response.status_code == 204
        mock_db.chat_history.delete_many.assert_called_once()


@pytest.mark.django_db
class TestChatStreamView:
    @patch("apps.chat.views.db")
    def test_stream_missing_params(self, mock_db, api_client):
        client, user = api_client
        response = client.get("/api/chat/stream/")
        assert response.status_code == 400

    @patch("apps.chat.views.db")
    def test_stream_doc_not_found(self, mock_db, api_client):
        client, user = api_client
        mock_db.documents.find_one.return_value = None
        response = client.get("/api/chat/stream/?doc_id=x&q=test")
        assert response.status_code == 404
