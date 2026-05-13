""

import logging
from typing import List, Dict
from PyPDF2 import PdfReader
from langchain.text_splitter import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

# Text splitter configuration
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    length_function=len,
    separators=["\n\n", "\n", ". ", " ", ""],
)


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract all text from a PDF file.

    Args:
        file_path: Path to the PDF file.

    Returns:
        Extracted text as a single string.

    Raises:
        ValueError: If the PDF cannot be read or has no text.
    """
    try:
        reader = PdfReader(file_path)
        text_parts = []

        for page_num, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text.strip())

        full_text = "\n\n".join(text_parts)

        if not full_text.strip():
            raise ValueError("PDF contains no extractable text (may be scanned/image-based).")

        logger.info(f"Extracted {len(full_text)} characters from {len(reader.pages)} pages")
        return full_text

    except ValueError:
        raise
    except Exception as e:
        logger.error(f"Failed to extract text from PDF: {e}")
        raise ValueError(f"Failed to read PDF file: {str(e)}")


def split_text_into_chunks(text: str, metadata: Dict = None) -> List[Dict]:
    """
    Split text into smaller chunks suitable for embedding.

    Args:
        text: The full text to split.
        metadata: Optional metadata to attach to each chunk.

    Returns:
        List of dicts with 'content' and 'metadata' keys.
    """
    if not text or not text.strip():
        return []

    chunks = text_splitter.split_text(text)
    base_metadata = metadata or {}

    result = []
    for i, chunk in enumerate(chunks):
        chunk_meta = {**base_metadata, "chunk_index": i, "total_chunks": len(chunks)}
        result.append({
            "content": chunk,
            "metadata": chunk_meta,
        })

    logger.info(f"Split text into {len(result)} chunks")
    return result


def process_pdf(file_path: str, doc_id: str) -> Dict:
    """
    Full PDF processing pipeline: extract text → split into chunks.

    Args:
        file_path: Path to the PDF file.
        doc_id: Document ID for metadata.

    Returns:
        Dict with 'full_text', 'chunks', and 'page_count'.
    """
    full_text = extract_text_from_pdf(file_path)
    reader = PdfReader(file_path)

    chunks = split_text_into_chunks(full_text, metadata={
        "doc_id": doc_id,
        "source": "pdf",
    })

    return {
        "full_text": full_text,
        "chunks": chunks,
        "page_count": len(reader.pages),
        "char_count": len(full_text),
    }
