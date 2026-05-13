"""
Document views: upload, list, detail, summary, timestamps, media streaming.
"""

import os
import uuid
import logging
from datetime import datetime, timezone

from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from apps.documents.serializers import FileUploadSerializer
from apps.documents.services.media_processor import get_file_type
from core.db import db

logger = logging.getLogger(__name__)


class FileUploadView(APIView):
    """Upload PDF, audio, or video files."""

    def post(self, request):
        serializer = FileUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uploaded_file = serializer.validated_data["file"]
        file_type = get_file_type(uploaded_file.name)

        if not file_type:
            return Response(
                {"error": "Unsupported file type"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Generate unique ID and save file
        doc_id = uuid.uuid4().hex
        upload_dir = os.path.join(str(settings.MEDIA_ROOT), "uploads")
        os.makedirs(upload_dir, exist_ok=True)

        ext = os.path.splitext(uploaded_file.name)[1].lower()
        saved_filename = f"{doc_id}{ext}"
        file_path = os.path.join(upload_dir, saved_filename)

        with open(file_path, "wb+") as dest:
            for chunk in uploaded_file.chunks():
                dest.write(chunk)

        # Save metadata to MongoDB
        doc_data = {
            "_id": doc_id,
            "filename": uploaded_file.name,
            "saved_filename": saved_filename,
            "file_type": file_type,
            "file_size": uploaded_file.size,
            "file_path": file_path,
            "uploaded_at": datetime.now(timezone.utc),
            "status": "processing",
            "user_id": request.user.id,
            "summary": None,
        }

        db.documents.insert_one(doc_data)

        # Process file in background (synchronous for now)
        try:
            self._process_file(doc_id, file_path, file_type)
            db.documents.update_one(
                {"_id": doc_id}, {"$set": {"status": "ready"}}
            )
        except Exception as e:
            logger.error(f"Processing failed for {doc_id}: {e}")
            db.documents.update_one(
                {"_id": doc_id},
                {"$set": {"status": "error", "error": str(e)}},
            )

        doc = db.documents.find_one({"_id": doc_id})
        return Response(
            {
                "id": doc_id,
                "filename": doc["filename"],
                "file_type": doc["file_type"],
                "status": doc["status"],
                "message": "File uploaded and processed successfully",
            },
            status=status.HTTP_201_CREATED,
        )

    def _process_file(self, doc_id, file_path, file_type):
        from apps.documents.services import pdf_processor, media_processor
        from apps.documents.services import vector_store

        if file_type == "pdf":
            result = pdf_processor.process_pdf(file_path, doc_id)
            db.documents.update_one(
                {"_id": doc_id},
                {"$set": {
                    "full_text": result["full_text"],
                    "page_count": result["page_count"],
                    "char_count": result["char_count"],
                }},
            )
            vector_store.index_document(doc_id, result["chunks"])

        elif file_type in ("audio", "video"):
            result = media_processor.process_media(
                file_path, doc_id, is_video=(file_type == "video")
            )
            db.documents.update_one(
                {"_id": doc_id},
                {"$set": {
                    "full_text": result["full_text"],
                    "segments": result["segments"],
                    "topics": result["topics"],
                    "language": result["language"],
                    "duration": result["duration"],
                }},
            )
            vector_store.index_document(doc_id, result["chunks"])


class FileListView(APIView):
    """List all documents for the current user."""

    def get(self, request):
        docs = list(
            db.documents.find(
                {"user_id": request.user.id},
                {"full_text": 0, "segments": 0, "topics": 0},
            ).sort("uploaded_at", -1)
        )
        for doc in docs:
            doc["id"] = doc.pop("_id")
        return Response(docs)


class FileDetailView(APIView):
    """Get document details."""

    def get(self, request, doc_id):
        doc = db.documents.find_one(
            {"_id": doc_id, "user_id": request.user.id},
            {"file_path": 0},
        )
        if not doc:
            return Response(
                {"error": "Document not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        doc["id"] = doc.pop("_id")
        return Response(doc)

    def delete(self, request, doc_id):
        doc = db.documents.find_one(
            {"_id": doc_id, "user_id": request.user.id}
        )
        if not doc:
            return Response(status=status.HTTP_404_NOT_FOUND)

        # Delete file, FAISS index, and MongoDB record
        if os.path.exists(doc.get("file_path", "")):
            os.remove(doc["file_path"])

        from apps.documents.services.vector_store import delete_index
        delete_index(doc_id)

        db.documents.delete_one({"_id": doc_id})
        db.chat_history.delete_many({"document_id": doc_id})

        return Response(status=status.HTTP_204_NO_CONTENT)


class FileSummaryView(APIView):
    """Generate or retrieve document summary."""

    def get(self, request, doc_id):
        doc = db.documents.find_one(
            {"_id": doc_id, "user_id": request.user.id}
        )
        if not doc:
            return Response(status=status.HTTP_404_NOT_FOUND)

        if doc.get("summary"):
            return Response({"summary": doc["summary"]})

        # Generate summary
        from apps.chat.services.qa_service import summarize_document
        try:
            summary = summarize_document(doc_id)
            return Response({"summary": summary})
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class TimestampView(APIView):
    """Get timestamps for audio/video documents."""

    def get(self, request, doc_id):
        doc = db.documents.find_one(
            {"_id": doc_id, "user_id": request.user.id}
        )
        if not doc:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if doc["file_type"] not in ("audio", "video"):
            return Response(
                {"error": "Timestamps only available for audio/video"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({
            "segments": doc.get("segments", []),
            "topics": doc.get("topics", []),
        })


class MediaStreamView(APIView):
    """Stream media files for playback."""

    def get(self, request, filename):
        file_path = os.path.join(str(settings.MEDIA_ROOT), "uploads", filename)
        if not os.path.exists(file_path):
            raise Http404("File not found")

        doc = db.documents.find_one(
            {"saved_filename": filename, "user_id": request.user.id}
        )
        if not doc:
            raise Http404("Unauthorized")

        return FileResponse(
            open(file_path, "rb"),
            content_type="application/octet-stream",
        )
