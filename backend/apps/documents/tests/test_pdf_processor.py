"""Tests for PDF processor service."""

import os
import tempfile
import pytest
from unittest.mock import patch, MagicMock
from apps.documents.services.pdf_processor import (
    extract_text_from_pdf,
    split_text_into_chunks,
    process_pdf,
)


class TestExtractTextFromPdf:
    def test_extract_text_success(self, tmp_path):
        """Test successful PDF text extraction."""
        # Create a mock PDF using PyPDF2
        from PyPDF2 import PdfWriter
        pdf_path = str(tmp_path / "test.pdf")
        writer = PdfWriter()
        writer.add_blank_page(width=612, height=792)
        with open(pdf_path, "wb") as f:
            writer.write(f)

        # Since blank pages have no text, we mock it
        with patch("apps.documents.services.pdf_processor.PdfReader") as mock_reader:
            mock_page = MagicMock()
            mock_page.extract_text.return_value = "Hello world. This is test content."
            mock_reader.return_value.pages = [mock_page]

            result = extract_text_from_pdf(pdf_path)
            assert "Hello world" in result
            assert len(result) > 0

    def test_extract_text_empty_pdf(self, tmp_path):
        """Test extraction from PDF with no text raises ValueError."""
        pdf_path = str(tmp_path / "empty.pdf")
        with patch("apps.documents.services.pdf_processor.PdfReader") as mock_reader:
            mock_page = MagicMock()
            mock_page.extract_text.return_value = ""
            mock_reader.return_value.pages = [mock_page]

            with pytest.raises(ValueError, match="no extractable text"):
                extract_text_from_pdf(pdf_path)

    def test_extract_text_invalid_file(self):
        """Test extraction from non-existent file raises ValueError."""
        with pytest.raises(ValueError):
            extract_text_from_pdf("/nonexistent/file.pdf")

    def test_extract_text_multiple_pages(self, tmp_path):
        """Test extraction from multi-page PDF."""
        pdf_path = str(tmp_path / "multi.pdf")
        with patch("apps.documents.services.pdf_processor.PdfReader") as mock_reader:
            pages = []
            for i in range(3):
                page = MagicMock()
                page.extract_text.return_value = f"Page {i+1} content."
                pages.append(page)
            mock_reader.return_value.pages = pages

            result = extract_text_from_pdf(pdf_path)
            assert "Page 1" in result
            assert "Page 2" in result
            assert "Page 3" in result


class TestSplitTextIntoChunks:
    def test_split_basic(self):
        """Test basic text splitting."""
        text = "Hello world. " * 200  # Create text long enough to split
        chunks = split_text_into_chunks(text)
        assert len(chunks) > 0
        assert all("content" in c and "metadata" in c for c in chunks)

    def test_split_with_metadata(self):
        """Test splitting preserves metadata."""
        text = "Test content. " * 200
        metadata = {"doc_id": "test123", "source": "pdf"}
        chunks = split_text_into_chunks(text, metadata=metadata)
        assert all(c["metadata"]["doc_id"] == "test123" for c in chunks)
        assert all("chunk_index" in c["metadata"] for c in chunks)

    def test_split_empty_text(self):
        """Test splitting empty text returns empty list."""
        assert split_text_into_chunks("") == []
        assert split_text_into_chunks("   ") == []
        assert split_text_into_chunks(None) == []

    def test_split_short_text(self):
        """Test short text produces single chunk."""
        chunks = split_text_into_chunks("Short text")
        assert len(chunks) == 1
        assert chunks[0]["content"] == "Short text"

    def test_chunk_index_tracking(self):
        """Test chunk indices are sequential."""
        text = "Content block. " * 500
        chunks = split_text_into_chunks(text)
        for i, chunk in enumerate(chunks):
            assert chunk["metadata"]["chunk_index"] == i
            assert chunk["metadata"]["total_chunks"] == len(chunks)


class TestProcessPdf:
    def test_process_pdf_success(self, tmp_path):
        """Test full PDF processing pipeline."""
        pdf_path = str(tmp_path / "test.pdf")

        with patch("apps.documents.services.pdf_processor.PdfReader") as mock_reader:
            mock_page = MagicMock()
            mock_page.extract_text.return_value = "Test document content. " * 100
            mock_reader.return_value.pages = [mock_page, mock_page]

            result = process_pdf(pdf_path, "doc123")
            assert "full_text" in result
            assert "chunks" in result
            assert result["page_count"] == 2
            assert result["char_count"] > 0
            assert len(result["chunks"]) > 0

    def test_process_pdf_metadata(self, tmp_path):
        """Test chunks contain correct doc_id metadata."""
        pdf_path = str(tmp_path / "test.pdf")

        with patch("apps.documents.services.pdf_processor.PdfReader") as mock_reader:
            mock_page = MagicMock()
            mock_page.extract_text.return_value = "Content. " * 100
            mock_reader.return_value.pages = [mock_page]

            result = process_pdf(pdf_path, "abc123")
            for chunk in result["chunks"]:
                assert chunk["metadata"]["doc_id"] == "abc123"
                assert chunk["metadata"]["source"] == "pdf"
