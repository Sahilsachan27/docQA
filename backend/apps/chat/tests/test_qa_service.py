"""Tests for QA service."""

import pytest
from unittest.mock import patch, MagicMock
from apps.chat.services.qa_service import (
    ask_question,
    ask_question_stream,
    summarize_document,
    _find_relevant_timestamps,
)


class TestAskQuestion:
    @patch("apps.chat.services.qa_service.vector_search")
    @patch("apps.chat.services.qa_service._get_llm")
    @patch("apps.chat.services.qa_service._find_relevant_timestamps")
    def test_ask_success(self, mock_timestamps, mock_llm, mock_search):
        mock_search.return_value = [
            {"content": "Python is great for AI", "score": 0.95, "metadata": {}},
        ]
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = "Python is excellent for AI development."
        mock_llm.return_value.__or__ = MagicMock(return_value=MagicMock(__or__=MagicMock(return_value=mock_chain)))
        mock_timestamps.return_value = []

        # Patch the chain creation
        with patch("apps.chat.services.qa_service.QA_PROMPT") as mock_prompt:
            mock_prompt.__or__ = MagicMock()
            result_chain = MagicMock()
            result_chain.invoke.return_value = "Python is excellent for AI development."
            mock_prompt.__or__.return_value = MagicMock(__or__=MagicMock(return_value=result_chain))

            result = ask_question("doc1", "What is Python?")
            assert "answer" in result
            assert "sources" in result
            assert "timestamps" in result

    @patch("apps.chat.services.qa_service.vector_search")
    def test_ask_no_results(self, mock_search):
        mock_search.return_value = []
        result = ask_question("doc1", "Unknown topic")
        assert "couldn't find" in result["answer"].lower()
        assert result["sources"] == []


class TestAskQuestionStream:
    @patch("apps.chat.services.qa_service.vector_search")
    def test_stream_no_results(self, mock_search):
        mock_search.return_value = []
        chunks = list(ask_question_stream("doc1", "query"))
        assert len(chunks) == 1
        assert "couldn't find" in chunks[0].lower()

    @patch("apps.chat.services.qa_service.vector_search")
    @patch("apps.chat.services.qa_service._get_llm")
    def test_stream_success(self, mock_llm, mock_search):
        mock_search.return_value = [
            {"content": "Test content", "score": 0.9, "metadata": {}},
        ]
        mock_chain = MagicMock()
        mock_chain.stream.return_value = iter(["Hello ", "world"])

        with patch("apps.chat.services.qa_service.QA_PROMPT") as mock_prompt:
            mock_prompt.__or__ = MagicMock()
            mock_prompt.__or__.return_value = MagicMock(__or__=MagicMock(return_value=mock_chain))

            chunks = list(ask_question_stream("doc1", "query"))
            assert len(chunks) == 2


class TestSummarize:
    @patch("apps.chat.services.qa_service.db")
    def test_cached_summary(self, mock_db):
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "summary": "Existing summary",
        }
        result = summarize_document("doc1")
        assert result == "Existing summary"

    @patch("apps.chat.services.qa_service.db")
    def test_no_document(self, mock_db):
        mock_db.documents.find_one.return_value = None
        with pytest.raises(ValueError, match="not found"):
            summarize_document("nonexistent")

    @patch("apps.chat.services.qa_service.db")
    def test_no_text(self, mock_db):
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "summary": None,
            "full_text": "",
        }
        with pytest.raises(ValueError, match="no text"):
            summarize_document("doc1")

    @patch("apps.chat.services.qa_service.db")
    @patch("apps.chat.services.qa_service._get_llm")
    def test_generate_summary(self, mock_llm, mock_db):
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "summary": None,
            "full_text": "Test content for summarization.",
        }
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = "Summary of test content."

        with patch("apps.chat.services.qa_service.SUMMARY_PROMPT") as mock_prompt:
            mock_prompt.__or__ = MagicMock()
            mock_prompt.__or__.return_value = MagicMock(__or__=MagicMock(return_value=mock_chain))

            result = summarize_document("doc1")
            assert result == "Summary of test content."
            mock_db.documents.update_one.assert_called_once()


class TestFindTimestamps:
    @patch("apps.chat.services.qa_service.db")
    def test_find_timestamps_audio(self, mock_db):
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "file_type": "audio",
            "segments": [
                {"start": 0, "end": 5, "text": "Python programming language"},
                {"start": 5, "end": 10, "text": "Weather forecast today"},
                {"start": 10, "end": 15, "text": "Python machine learning AI"},
            ],
        }
        result = _find_relevant_timestamps("doc1", "Python AI", "Python is used for AI")
        assert len(result) > 0
        assert result[0]["start"] in [0, 10]

    @patch("apps.chat.services.qa_service.db")
    def test_find_timestamps_pdf(self, mock_db):
        mock_db.documents.find_one.return_value = {
            "_id": "doc1",
            "file_type": "pdf",
        }
        result = _find_relevant_timestamps("doc1", "query", "answer")
        assert result == []

    @patch("apps.chat.services.qa_service.db")
    def test_find_timestamps_not_found(self, mock_db):
        mock_db.documents.find_one.return_value = None
        result = _find_relevant_timestamps("doc1", "query", "answer")
        assert result == []
