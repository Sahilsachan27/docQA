
import os
import logging
import shutil
from typing import List, Dict, Optional

from django.conf import settings
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

logger = logging.getLogger(__name__)

# Lazy-load embeddings model
_embeddings = None


def _get_embeddings():
    """Get or initialize the HuggingFace embeddings model."""
    global _embeddings
    if _embeddings is None:
        logger.info("Loading HuggingFace embeddings model...")
        _embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _embeddings


def _get_index_path(doc_id: str) -> str:
    """Get the FAISS index directory path for a document."""
    index_dir = getattr(settings, "FAISS_INDEX_DIR", os.path.join("media", "faiss_indexes"))
    return os.path.join(str(index_dir), doc_id)


def index_document(doc_id: str, chunks: List[Dict]) -> bool:
    """
    Create a FAISS index for a document's text chunks.

    Args:
        doc_id: Unique document identifier.
        chunks: List of dicts with 'content' and 'metadata' keys.

    Returns:
        True if indexing succeeded.
    """
    if not chunks:
        logger.warning(f"No chunks to index for document {doc_id}")
        return False

    try:
        # Convert to LangChain Documents
        documents = [
            Document(
                page_content=chunk["content"],
                metadata=chunk.get("metadata", {}),
            )
            for chunk in chunks
        ]

        # Create FAISS index
        embeddings = _get_embeddings()
        vectorstore = FAISS.from_documents(documents, embeddings)

        # Save to disk
        index_path = _get_index_path(doc_id)
        os.makedirs(index_path, exist_ok=True)
        vectorstore.save_local(index_path)

        logger.info(f"Indexed {len(chunks)} chunks for document {doc_id}")
        return True

    except Exception as e:
        logger.error(f"Failed to index document {doc_id}: {e}")
        raise


def search(doc_id: str, query: str, k: int = 5) -> List[Dict]:
    """
    Search for relevant chunks in a document's FAISS index.

    Args:
        doc_id: Document identifier.
        query: Search query.
        k: Number of results to return.

    Returns:
        List of dicts with 'content', 'metadata', and 'score' keys.
    """
    index_path = _get_index_path(doc_id)

    if not os.path.exists(index_path):
        logger.warning(f"No FAISS index found for document {doc_id}")
        return []

    try:
        embeddings = _get_embeddings()
        vectorstore = FAISS.load_local(
            index_path, embeddings,
            allow_dangerous_deserialization=True,
        )

        results = vectorstore.similarity_search_with_score(query, k=k)

        return [
            {
                "content": doc.page_content,
                "metadata": doc.metadata,
                "score": float(score),
            }
            for doc, score in results
        ]

    except Exception as e:
        logger.error(f"Search failed for document {doc_id}: {e}")
        raise


def delete_index(doc_id: str) -> bool:
    """
    Delete the FAISS index for a document.

    Args:
        doc_id: Document identifier.

    Returns:
        True if deletion succeeded.
    """
    index_path = _get_index_path(doc_id)
    if os.path.exists(index_path):
        shutil.rmtree(index_path)
        logger.info(f"Deleted FAISS index for document {doc_id}")
        return True
    return False


def get_retriever(doc_id: str, k: int = 5):
    """
    Get a LangChain retriever for a document's FAISS index.

    Args:
        doc_id: Document identifier.
        k: Number of results to return.

    Returns:
        LangChain Retriever instance or None.
    """
    index_path = _get_index_path(doc_id)

    if not os.path.exists(index_path):
        return None

    try:
        embeddings = _get_embeddings()
        vectorstore = FAISS.load_local(
            index_path, embeddings,
            allow_dangerous_deserialization=True,
        )
        return vectorstore.as_retriever(search_kwargs={"k": k})

    except Exception as e:
        logger.error(f"Failed to create retriever for document {doc_id}: {e}")
        return None
