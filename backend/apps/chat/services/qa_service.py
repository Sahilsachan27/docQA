
import logging
from typing import Dict, List, Optional

from django.conf import settings
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from apps.documents.services.vector_store import search as vector_search
from core.db import db

logger = logging.getLogger(__name__)


def _get_llm():
    """Get the Groq LLM instance."""
    return ChatGroq(
        model=getattr(settings, "GROQ_MODEL", "llama-3.3-70b-versatile"),
        api_key=getattr(settings, "GROQ_API_KEY", ""),
        temperature=0.3,
        max_tokens=2048,
    )


QA_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an intelligent document assistant. Answer questions based ONLY on the provided context.
If the context doesn't contain enough information, say so clearly.
For audio/video content, reference timestamps when relevant.
Be concise, accurate, and helpful.

Context:
{context}"""),
    ("human", "{question}"),
])

SUMMARY_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a document summarization expert. Create a comprehensive yet concise summary.
Include:
- Main topics and key points
- Important details and findings
- For audio/video: notable moments and their timestamps if available

Format with clear sections and bullet points."""),
    ("human", "Summarize the following content:\n\n{content}"),
])


def ask_question(doc_id: str, question: str) -> Dict:
    """
    Answer a question about a document using RAG.

    Returns:
        Dict with 'answer', 'sources', and optionally 'timestamps'.
    """
    # Retrieve relevant chunks
    results = vector_search(doc_id, question, k=5)

    if not results:
        return {
            "answer": "I couldn't find relevant information in this document to answer your question.",
            "sources": [],
            "timestamps": [],
        }

    # Build context
    context = "\n\n---\n\n".join([r["content"] for r in results])

    # Get answer from LLM
    llm = _get_llm()
    chain = QA_PROMPT | llm | StrOutputParser()
    answer = chain.invoke({"context": context, "question": question})

    # Find relevant timestamps for audio/video documents
    timestamps = _find_relevant_timestamps(doc_id, question, answer)

    return {
        "answer": answer,
        "sources": [{"content": r["content"][:200], "score": r["score"]} for r in results[:3]],
        "timestamps": timestamps,
    }


def ask_question_stream(doc_id: str, question: str):
    """
    Stream answer to a question about a document using RAG.

    Yields:
        Chunks of the answer text.
    """
    results = vector_search(doc_id, question, k=5)

    if not results:
        yield "I couldn't find relevant information in this document to answer your question."
        return

    context = "\n\n---\n\n".join([r["content"] for r in results])

    llm = _get_llm()
    chain = QA_PROMPT | llm | StrOutputParser()

    for chunk in chain.stream({"context": context, "question": question}):
        yield chunk


def summarize_document(doc_id: str) -> str:
    """Generate a summary for a document."""
    doc = db.documents.find_one({"_id": doc_id})
    if not doc:
        raise ValueError(f"Document {doc_id} not found")

    # Check cached summary
    if doc.get("summary"):
        return doc["summary"]

    full_text = doc.get("full_text", "")
    if not full_text:
        raise ValueError("Document has no text content")

    # Truncate if too long for context window
    max_chars = 15000
    content = full_text[:max_chars]
    if len(full_text) > max_chars:
        content += "\n\n[Content truncated for summarization]"

    llm = _get_llm()
    chain = SUMMARY_PROMPT | llm | StrOutputParser()
    summary = chain.invoke({"content": content})

    # Cache summary
    db.documents.update_one({"_id": doc_id}, {"$set": {"summary": summary}})

    return summary


def _find_relevant_timestamps(
    doc_id: str, question: str, answer: str
) -> List[Dict]:
    """Find relevant timestamps in audio/video documents."""
    doc = db.documents.find_one({"_id": doc_id})
    if not doc or doc.get("file_type") not in ("audio", "video"):
        return []

    segments = doc.get("segments", [])
    if not segments:
        return []

    # Simple keyword matching for timestamp relevance
    query_words = set(question.lower().split() + answer.lower().split())
    stop_words = {"the", "a", "an", "is", "are", "was", "were", "in", "on",
                  "at", "to", "for", "of", "and", "or", "but", "not", "with",
                  "this", "that", "it", "i", "you", "we", "they", "he", "she"}
    query_words -= stop_words

    relevant = []
    for seg in segments:
        seg_words = set(seg.get("text", "").lower().split())
        overlap = query_words & seg_words
        if len(overlap) >= 2:
            relevant.append({
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"],
                "relevance": len(overlap),
            })

    # Sort by relevance and return top 5
    relevant.sort(key=lambda x: x["relevance"], reverse=True)
    return relevant[:5]
