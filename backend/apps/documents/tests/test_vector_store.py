"""Tests for FAISS vector store service."""

import os
import shutil
import pytest
from unittest.mock import patch, MagicMock
from apps.documents.services.vector_store import (
    index_document,
    search,
    delete_index,
    get_retriever,
    _get_index_path,
)


@pytest.fixture
def sample_chunks():
    return [
        {"content": "Python is a programming language used for AI.", "metadata": {"doc_id": "test1"}},
        {"content": "Machine learning models learn from data.", "metadata": {"doc_id": "test1"}},
        {"content": "Django is a web framework for Python.", "metadata": {"doc_id": "test1"}},
        {"content": "FAISS enables efficient similarity search.", "metadata": {"doc_id": "test1"}},
        {"content": "Natural language processing analyzes text.", "metadata": {"doc_id": "test1"}},
    ]


class TestIndexDocument:
    @patch("apps.documents.services.vector_store._get_embeddings")
    @patch("apps.documents.services.vector_store.FAISS")
    def test_index_success(self, mock_faiss, mock_embeddings, sample_chunks):
        mock_embeddings.return_value = MagicMock()
        mock_vs = MagicMock()
        mock_faiss.from_documents.return_value = mock_vs

        with patch("os.makedirs"):
            result = index_document("test1", sample_chunks)
            assert result is True
            mock_faiss.from_documents.assert_called_once()
            mock_vs.save_local.assert_called_once()

    def test_index_empty_chunks(self):
        result = index_document("test1", [])
        assert result is False

    @patch("apps.documents.services.vector_store._get_embeddings")
    @patch("apps.documents.services.vector_store.FAISS")
    def test_index_error(self, mock_faiss, mock_embeddings, sample_chunks):
        mock_embeddings.return_value = MagicMock()
        mock_faiss.from_documents.side_effect = Exception("Embedding error")

        with patch("os.makedirs"):
            with pytest.raises(Exception, match="Embedding error"):
                index_document("test1", sample_chunks)


class TestSearch:
    @patch("apps.documents.services.vector_store._get_embeddings")
    @patch("apps.documents.services.vector_store.FAISS")
    @patch("os.path.exists", return_value=True)
    def test_search_success(self, mock_exists, mock_faiss, mock_embeddings):
        mock_embeddings.return_value = MagicMock()
        mock_doc = MagicMock()
        mock_doc.page_content = "Python is great"
        mock_doc.metadata = {"doc_id": "test1"}
        mock_vs = MagicMock()
        mock_vs.similarity_search_with_score.return_value = [(mock_doc, 0.95)]
        mock_faiss.load_local.return_value = mock_vs

        results = search("test1", "What is Python?", k=3)
        assert len(results) == 1
        assert results[0]["content"] == "Python is great"
        assert results[0]["score"] == 0.95

    @patch("os.path.exists", return_value=False)
    def test_search_no_index(self, mock_exists):
        results = search("nonexistent", "query")
        assert results == []

    @patch("apps.documents.services.vector_store._get_embeddings")
    @patch("apps.documents.services.vector_store.FAISS")
    @patch("os.path.exists", return_value=True)
    def test_search_error(self, mock_exists, mock_faiss, mock_embeddings):
        mock_embeddings.return_value = MagicMock()
        mock_faiss.load_local.side_effect = Exception("Load error")
        with pytest.raises(Exception):
            search("test1", "query")


class TestDeleteIndex:
    @patch("shutil.rmtree")
    @patch("os.path.exists", return_value=True)
    def test_delete_success(self, mock_exists, mock_rmtree):
        result = delete_index("test1")
        assert result is True
        mock_rmtree.assert_called_once()

    @patch("os.path.exists", return_value=False)
    def test_delete_not_found(self, mock_exists):
        result = delete_index("nonexistent")
        assert result is False


class TestGetRetriever:
    @patch("apps.documents.services.vector_store._get_embeddings")
    @patch("apps.documents.services.vector_store.FAISS")
    @patch("os.path.exists", return_value=True)
    def test_get_retriever_success(self, mock_exists, mock_faiss, mock_embeddings):
        mock_embeddings.return_value = MagicMock()
        mock_vs = MagicMock()
        mock_retriever = MagicMock()
        mock_vs.as_retriever.return_value = mock_retriever
        mock_faiss.load_local.return_value = mock_vs

        retriever = get_retriever("test1", k=3)
        assert retriever is not None

    @patch("os.path.exists", return_value=False)
    def test_get_retriever_no_index(self, mock_exists):
        result = get_retriever("nonexistent")
        assert result is None
