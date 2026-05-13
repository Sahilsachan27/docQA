"""
Custom exceptions for the DocQA application.
"""

from rest_framework.exceptions import APIException


class FileProcessingError(APIException):
    """Raised when file processing (PDF extraction, transcription) fails."""
    status_code = 422
    default_detail = "Failed to process the uploaded file."
    default_code = "file_processing_error"


class VectorStoreError(APIException):
    """Raised when FAISS vector store operations fail."""
    status_code = 500
    default_detail = "Vector store operation failed."
    default_code = "vector_store_error"


class LLMError(APIException):
    """Raised when LLM API calls fail."""
    status_code = 502
    default_detail = "AI service is temporarily unavailable."
    default_code = "llm_error"


class TranscriptionError(APIException):
    """Raised when audio/video transcription fails."""
    status_code = 422
    default_detail = "Failed to transcribe the media file."
    default_code = "transcription_error"
