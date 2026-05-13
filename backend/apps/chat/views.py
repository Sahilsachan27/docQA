"""Chat views: ask questions, stream responses, chat history."""

import json
import logging
from datetime import datetime, timezone

from django.http import StreamingHttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from apps.chat.serializers import ChatQuestionSerializer
from apps.chat.services.qa_service import ask_question, ask_question_stream
from core.db import db

logger = logging.getLogger(__name__)


class ChatView(APIView):
    """Ask a question about a document."""

    def post(self, request):
        serializer = ChatQuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        doc_id = serializer.validated_data["document_id"]
        question = serializer.validated_data["question"]

        # Verify document belongs to user
        doc = db.documents.find_one(
            {"_id": doc_id, "user_id": request.user.id}
        )
        if not doc:
            return Response(
                {"error": "Document not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        if doc.get("status") != "ready":
            return Response(
                {"error": "Document is still being processed"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = ask_question(doc_id, question)

            # Save to chat history
            db.chat_history.insert_one({
                "document_id": doc_id,
                "user_id": request.user.id,
                "question": question,
                "answer": result["answer"],
                "timestamps": result.get("timestamps", []),
                "created_at": datetime.now(timezone.utc),
            })

            return Response(result)

        except Exception as e:
            logger.error(f"Chat error: {e}")
            return Response(
                {"error": "Failed to generate answer"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ChatStreamView(APIView):
    """SSE streaming endpoint for chat responses."""

    def get(self, request):
        doc_id = request.query_params.get("doc_id")
        question = request.query_params.get("q")

        if not doc_id or not question:
            return Response(
                {"error": "doc_id and q parameters required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        doc = db.documents.find_one(
            {"_id": doc_id, "user_id": request.user.id}
        )
        if not doc:
            return Response(status=status.HTTP_404_NOT_FOUND)

        def event_stream():
            full_answer = ""
            try:
                for chunk in ask_question_stream(doc_id, question):
                    full_answer += chunk
                    data = json.dumps({"chunk": chunk})
                    yield f"data: {data}\n\n"

                # Send done event
                yield f"data: {json.dumps({'done': True, 'full_answer': full_answer})}\n\n"

            except Exception as e:
                logger.error(f"Stream error: {e}")
                yield f"data: {json.dumps({'error': str(e)})}\n\n"

        response = StreamingHttpResponse(
            event_stream(), content_type="text/event-stream"
        )
        response["X-Accel-Buffering"] = "no"
        response["Cache-Control"] = "no-cache"
        return response


class ChatHistoryView(APIView):
    """Get chat history for a document."""

    def get(self, request, doc_id):
        history = list(
            db.chat_history.find(
                {"document_id": doc_id, "user_id": request.user.id}
            ).sort("created_at", 1)
        )
        for item in history:
            item["id"] = str(item.pop("_id"))
        return Response(history)

    def delete(self, request, doc_id):
        db.chat_history.delete_many(
            {"document_id": doc_id, "user_id": request.user.id}
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
